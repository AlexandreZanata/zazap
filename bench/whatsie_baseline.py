#!/usr/bin/env python3
"""Measure WhatSie (Flatpak) baseline: startup phases, peak/steady memory, CPU, processes, disk.

Usage:
    python3 bench/whatsie_baseline.py --duration 30 --runs 1 [--out bench/results/whatsie_6.1.1_installed.json]

The app is launched via `flatpak run com.ktechpit.whatsie`, monitored as a process tree
(RSS and PSS from /proc/<pid>/smaps_rollup), then terminated cleanly by the script.
Security: no app data, chat content, or keys are read.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import psutil

APP_ID = "com.ktechpit.whatsie"
CMD = ["flatpak", "run", APP_ID]
REPO_ROOT = Path(__file__).resolve().parent.parent


def run_cmd(cmd: list[str]) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        return (r.stdout or r.stderr).strip()
    except Exception as e:  # noqa: BLE001
        return f"error: {e}"


def disk_info() -> dict:
    app_size = run_cmd(["flatpak", "info", "--show-size", APP_ID])
    runtime = run_cmd(["flatpak", "info", "--show-runtime", APP_ID])
    runtime_size = run_cmd(["flatpak", "info", "--show-size", runtime]) if runtime and not runtime.startswith("error") else ""
    profile_dir = Path.home() / ".var" / "app" / APP_ID
    profile_bytes = 0
    if profile_dir.exists():
        for root, _dirs, files in os.walk(profile_dir):
            for f in files:
                try:
                    profile_bytes += os.path.getsize(os.path.join(root, f))
                except OSError:
                    pass
    def to_mb(s: str):
        try:
            return round(int(s) / 1_048_576, 1)
        except (ValueError, TypeError):
            return None
    return {
        "app_installed_mb": to_mb(app_size),
        "runtime": runtime,
        "runtime_installed_mb": to_mb(runtime_size),
        "profile_dir_mb": round(profile_bytes / 1_048_576, 1),
    }


def app_version() -> str:
    info = run_cmd(["flatpak", "info", APP_ID])
    for line in info.splitlines():
        s = line.strip()
        if s.startswith("Version:"):
            return s.split(":", 1)[1].strip()
    return "unknown"


def proc_pss_bytes(pid: int) -> int:
    try:
        with open(f"/proc/{pid}/smaps_rollup", "r", encoding="ascii") as f:
            for line in f:
                if line.startswith("Pss:"):
                    return int(line.split()[1]) * 1024
    except OSError:
        pass
    return 0


def snapshot(root: psutil.Process, prev_cpu: dict[int, float], dt: float):
    procs: list[psutil.Process] = []
    try:
        procs = [root] + root.children(recursive=True)
    except psutil.Error:
        pass
    rss = 0
    pss = 0
    cpu_now: dict[int, float] = {}
    roles: dict[str, dict] = {}
    alive_names = []
    for p in procs:
        try:
            with p.oneshot():
                name = p.name()
                cmdline = " ".join(p.cmdline())
                rss_p = p.memory_info().rss
                try:
                    ct = p.cpu_times()
                    cpu = ct.user + ct.system
                except psutil.Error:
                    cpu = 0.0
                cpu_now[p.pid] = cpu
                pss_p = proc_pss_bytes(p.pid)
        except (psutil.Error, OSError):
            continue
        alive_names.append(name)
        rss += rss_p
        pss += pss_p
        role = "whatsie"
        if "QtWebEngineProcess" in name or "QtWebEngineProcess" in cmdline:
            if "--type=renderer" in cmdline:
                role = "webengine-renderer"
            elif "--type=gpu" in cmdline or "--type=gpu-process" in cmdline:
                role = "webengine-gpu"
            elif "--type=utility" in cmdline:
                role = "webengine-utility"
            elif "--type=zygote" in cmdline:
                role = "webengine-zygote"
            else:
                role = "webengine-browser"
        elif "bwrap" in name:
            role = "bwrap"
        elif "flatpak" in name:
            role = "flatpak"
        r = roles.setdefault(role, {"rss_mb": 0.0, "pss_mb": 0.0, "count": 0})
        r["rss_mb"] += rss_p
        r["pss_mb"] += pss_p
        r["count"] += 1
    delta_cpu = 0.0
    for pid, c in cpu_now.items():
        if pid in prev_cpu:
            delta_cpu += max(0.0, c - prev_cpu[pid])
    cpu_pct = (delta_cpu / dt * 100.0) if dt > 0 else 0.0
    for r in roles.values():
        r["rss_mb"] = round(r["rss_mb"] / 1_048_576, 1)
        r["pss_mb"] = round(r["pss_mb"] / 1_048_576, 1)
    return {
        "rss_mb": round(rss / 1_048_576, 1),
        "pss_mb": round(pss / 1_048_576, 1),
        "cpu_pct": round(cpu_pct, 2),
        "process_count": len(alive_names),
        "names": sorted(set(alive_names)),
        "roles": roles,
        "cpu_now": cpu_now,
    }


def kill_tree(root: psutil.Process, tracked_pids: set[int]) -> None:
    targets = set(tracked_pids)
    try:
        targets.update(p.pid for p in root.children(recursive=True))
        targets.add(root.pid)
    except psutil.Error:
        pass
    for pid in targets:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        except PermissionError:
            pass
    deadline = time.monotonic() + 4
    while time.monotonic() < deadline:
        alive = []
        for pid in targets:
            try:
                os.kill(pid, 0)
                alive.append(pid)
            except ProcessLookupError:
                pass
            except PermissionError:
                pass
        if not alive:
            break
        time.sleep(0.2)
    for pid in targets:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except PermissionError:
            pass


def launch_once(duration: float, interval: float, warmup_label: str) -> dict:
    proc = subprocess.Popen(
        CMD,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    t0 = time.monotonic()
    root = psutil.Process(proc.pid)
    prev_cpu: dict[int, float] = {}
    prev_t = t0
    tracked: set[int] = {proc.pid}
    timeline = []
    seen_roles: dict[str, float] = {}
    peak_rss = 0.0
    peak_pss = 0.0
    peak_at_s = None
    peak_procs = 0
    peak_roles: dict = {}
    first_exit = None
    cpu_total_acc = 0.0

    while True:
        now = time.monotonic()
        elapsed = now - t0
        if elapsed >= duration or proc.poll() is not None:
            if proc.poll() is not None and first_exit is None:
                first_exit = round(elapsed, 2)
            break
        snap = snapshot(root, prev_cpu, max(now - prev_t, 0.001))
        tracked.update(snap["cpu_now"].keys())
        for pid, c in snap["cpu_now"].items():
            if pid in prev_cpu:
                cpu_total_acc += max(0.0, c - prev_cpu[pid])
        prev_cpu = snap["cpu_now"]
        prev_t = now
        for n in snap["names"]:
            role = "whatsie" if n == "whatsie" else n
            if role not in seen_roles:
                seen_roles[role] = round(elapsed, 3)
        if snap["rss_mb"] > peak_rss:
            peak_rss = snap["rss_mb"]
        if snap["pss_mb"] > peak_pss:
            peak_pss = snap["pss_mb"]
            peak_at_s = round(elapsed, 2)
            peak_roles = snap["roles"]
        peak_procs = max(peak_procs, snap["process_count"])
        timeline.append(
            {
                "t_s": round(elapsed, 2),
                "rss_mb": snap["rss_mb"],
                "pss_mb": snap["pss_mb"],
                "cpu_pct": snap["cpu_pct"],
                "procs": snap["process_count"],
            }
        )
        time.sleep(interval)

    cleanup(proc, root, tracked)
    # Downsample to ~1 row per second (closest sample to each integer second).
    timeline_1s = []
    for sec in range(0, int(duration) + 1):
        cand = min(timeline, key=lambda r: abs(r["t_s"] - sec)) if timeline else None
        if cand is not None and cand not in timeline_1s:
            timeline_1s.append(cand)
    final_snap = timeline[-1] if timeline else {}
    settle_s = None
    for row in timeline:
        if row["t_s"] < 3.0:
            continue
        win = [r for r in timeline if row["t_s"] - 1.0 <= r["t_s"] <= row["t_s"]]
        if len(win) < 2:
            continue
        avg_cpu = sum(r["cpu_pct"] for r in win) / len(win)
        delta_rss = abs(row["rss_mb"] - win[0]["rss_mb"])
        if avg_cpu <= 2.0 and delta_rss <= 16.0:
            settle_s = row["t_s"]
            break
    return {
        "label": warmup_label,
        "duration_s": duration,
        "first_spawn_s": seen_roles,
        "first_exit_s": first_exit,
        "settle_s": settle_s,
        "peak_rss_mb": peak_rss,
        "peak_pss_mb": peak_pss,
        "peak_at_s": peak_at_s,
        "peak_processes": peak_procs,
        "peak_roles": peak_roles,
        "steady_rss_mb": final_snap.get("rss_mb"),
        "steady_pss_mb": final_snap.get("pss_mb"),
        "cpu_total_s": round(cpu_total_acc, 2),
        "timeline_1s": timeline_1s,
    }


def cleanup(proc: subprocess.Popen, root: psutil.Process, tracked: set[int]) -> None:
    kill_tree(root, tracked)
    try:
        if proc.poll() is None:
            proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        pass
    # Belt-and-suspenders: kill any leftover processes from this app started during this run
    for p in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            cmd = " ".join(p.info.get("cmdline") or [])
            if p.info["pid"] in tracked or ("QtWebEngineProcess" in cmd and APP_ID in cmd) or (p.info.get("name") == "whatsie"):
                if p.info["pid"] != os.getpid():
                    p.kill()
        except (psutil.Error, ProcessLookupError):
            pass


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--duration", type=float, default=30.0)
    ap.add_argument("--interval", type=float, default=0.25)
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    if not shutil.which("flatpak"):
        print("flatpak not found", file=sys.stderr)
        return 1

    info = {
        "app_id": APP_ID,
        "version": app_version(),
        "flatpak_version": run_cmd(["flatpak", "--version"]),
        "os": platform.platform(),
        "kernel": platform.release(),
        "cpu_count": os.cpu_count(),
        "ram_gb": round(psutil.virtual_memory().total / 1_073_741_824, 2),
        "date_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "session": os.environ.get("XDG_SESSION_TYPE"),
        "desktop": os.environ.get("XDG_CURRENT_DESKTOP"),
        "display_server": os.environ.get("WAYLAND_DISPLAY") or os.environ.get("DISPLAY"),
        "disk": disk_info(),
    }
    print(json.dumps({"env": info}, indent=2), flush=True)
    runs = []
    for i in range(args.runs):
        print(f"run {i+1}/{args.runs} ...", flush=True)
        r = launch_once(args.duration, args.interval, f"run_{i+1}")
        runs.append(r)
        print(json.dumps({k: v for k, v in r.items() if k != "timeline_1s"}, indent=2), flush=True)
    result = {"env": info, "runs": runs}
    if len(runs) > 1:
        def med(key: str):
            vals = sorted(r[key] for r in runs if isinstance(r.get(key), (int, float)))
            return round(vals[len(vals)//2], 2) if vals else None
        result["summary_median"] = {
            "peak_rss_mb": med("peak_rss_mb"),
            "peak_pss_mb": med("peak_pss_mb"),
            "steady_rss_mb": med("steady_rss_mb"),
            "peak_processes": med("peak_processes"),
        }
    if args.out:
        out_path = Path(args.out)
        if not out_path.is_absolute():
            out_path = REPO_ROOT / out_path
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {out_path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
