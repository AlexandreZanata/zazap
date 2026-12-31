#!/usr/bin/env python3
"""Reproducible benchmark for the Zazap UI demo (Linux first; same contract on Windows).

Runs the built `zazap-ui` demo binary and records:
  * synthetic dataset (10,000 chats / 100,000 messages) frame/search/memory/idle metrics;
  * real window startup probe (first frame ms) on warm cache and with binary pages evicted;
  * real window 30 s idle RSS/peak RSS/CPU/process-count samples;
  * binary size and environment metadata.
Raw JSON is written under bench/results/; expected duration: runs * (startup + duration).
"""
import argparse
import hashlib
import json
import os
import pathlib
import platform
import statistics
import subprocess
import sys
import tempfile
import time


def read_mem_total_mib():
    try:
        for line in pathlib.Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1]) / 1024.0
    except OSError:
        pass
    return None


def cpu_model():
    try:
        for line in pathlib.Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or None


def proc_ticks(pid, clk_tck):
    stat = pathlib.Path(f"/proc/{pid}/stat").read_text()
    close = stat.rfind(")")
    fields = stat[close + 2:].split()
    utime = int(fields[11])
    stime = int(fields[12])
    return (utime + stime) / clk_tck


def proc_rss_kib(pid):
    for line in pathlib.Path(f"/proc/{pid}/status").read_text().splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1])
    return 0


def child_pids(pid):
    children = []
    for entry in pathlib.Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            stat = (entry / "stat").read_text()
            close = stat.rfind(")")
            ppid = int(stat[close + 2:].split()[1])
            if ppid == pid:
                children.append(int(entry.name))
        except OSError:
            continue
    return children


def run_synthetic(binary, timeout=120):
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
        path = tmp.name
    try:
        subprocess.run([str(binary), "--bench", path], check=True, timeout=timeout,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return json.loads(pathlib.Path(path).read_text())
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


def run_startup_probe(binary, evict=False, timeout=30):
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
        path = tmp.name
    try:
        if evict:
            try:
                fd = os.open(binary, os.O_RDONLY)
                os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
                os.close(fd)
            except (OSError, AttributeError):
                pass
        subprocess.run([str(binary), "--theme", "classic-dark", "--ephemeral",
                        "--startup-probe", path], check=True, timeout=timeout,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return json.loads(pathlib.Path(path).read_text())
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


def run_idle_window(binary, duration, sample_hz=20.0):
    clk_tck = os.sysconf(os.sysconf_names["SC_CLK_TCK"])
    proc = subprocess.Popen([str(binary), "--theme", "classic-dark", "--ephemeral"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    samples = []
    try:
        started = time.monotonic()
        first_ticks = None
        max_children = 0
        while True:
            elapsed = time.monotonic() - started
            try:
                rss = proc_rss_kib(proc.pid)
                ticks = proc_ticks(proc.pid, clk_tck)
                if first_ticks is None:
                    first_ticks = ticks
                kids = child_pids(proc.pid)
                max_children = max(max_children, len(kids))
                samples.append({"t_s": round(elapsed, 3), "rss_mib": round(rss / 1024.0, 3),
                                "cpu_s": round(ticks - first_ticks, 4),
                                "process_count": 1 + len(kids)})
            except (OSError, IndexError, ValueError):
                if proc.poll() is not None:
                    break
            if elapsed >= duration:
                break
            time.sleep(1.0 / sample_hz)
        ended = time.monotonic() - started
        if not samples:
            raise RuntimeError(f"window process exited before sampling (rc={proc.poll()})")
        final_cpu = proc_ticks(proc.pid, clk_tck) - first_ticks
        peak_rss = max(s["rss_mib"] for s in samples)
        steady_rss = samples[-1]["rss_mib"]
        return {
            "duration_s": round(ended, 3),
            "samples": len(samples),
            "peak_rss_mib": round(peak_rss, 3),
            "steady_rss_mib": round(steady_rss, 3),
            "cpu_total_s": round(final_cpu, 4),
            "process_count": max(s["process_count"] for s in samples),
            "max_child_processes": max_children,
            "timeline": samples[::max(1, int(sample_hz))],
        }
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass


def med(vals):
    vals = [v for v in vals if isinstance(v, (int, float))]
    return round(statistics.median(vals), 4) if vals else None


def rng(vals):
    vals = [v for v in vals if isinstance(v, (int, float))]
    return [round(min(vals), 4), round(max(vals), 4)] if vals else None


def summarize(runs, probes, evicted_probes):
    def med_range(key):
        vals = [r["synthetic"][key] for r in runs]
        return {"median": med(vals), "range": rng(vals)}

    syn_keys = ["build_state_ms", "first_frame_ms", "frame_p50_ms", "frame_p95_ms",
                "frame_p99_ms", "frame_max_ms", "search_apply_ms", "search_frame_ms",
                "rss_after_build_mib", "rss_before_churn_mib", "rss_after_churn_mid_mib",
                "rss_after_churn_mib", "rss_growth_first_half_mib", "rss_growth_second_half_mib",
                "rss_growth_mib", "idle_rss_mib", "peak_rss_mib", "materialized_contacts",
                "materialized_messages", "scene_nodes"]
    summary = {"synthetic": {k: med_range(k) for k in syn_keys}}
    summary["startup_warm_first_frame_ms"] = {
        "median": med([p["first_frame_ms"] for p in probes]),
        "range": rng([p["first_frame_ms"] for p in probes]),
    }
    summary["startup_binary_evicted_first_frame_ms"] = {
        "median": med([p["first_frame_ms"] for p in evicted_probes]),
        "range": rng([p["first_frame_ms"] for p in evicted_probes]),
    }
    for key in ["peak_rss_mib", "steady_rss_mib", "cpu_total_s", "process_count"]:
        vals = [r["idle"]["real_window"][key] for r in runs]
        summary[f"real_idle_{key}"] = {"median": med(vals), "range": rng(vals)}
    return summary


def targets(*, startup_median, peak_rss, steady_rss, cpu_s, processes, binary_mib, frame_p95):
    return {
        "first_frame_lt_250ms": {"target": 250.0, "value": startup_median,
                                  "pass": startup_median is not None and startup_median < 250.0},
        "idle_rss_lt_64mib": {"target": 64.0, "value": steady_rss,
                              "pass": steady_rss is not None and steady_rss < 64.0},
        "peak_rss_lt_128mib": {"target": 128.0, "value": peak_rss,
                               "pass": peak_rss is not None and peak_rss < 128.0},
        "cpu_30s_lt_0_5s": {"target": 0.5, "value": cpu_s,
                            "pass": cpu_s is not None and cpu_s < 0.5},
        "single_process": {"target": 1, "value": processes, "pass": processes == 1},
        "binary_lt_20mib": {"target": 20.0, "value": binary_mib,
                            "pass": binary_mib < 20.0},
        "synthetic_frame_p95_le_16_7ms": {"target": 16.7, "value": frame_p95,
                                          "pass": frame_p95 is not None and frame_p95 <= 16.7},
    }


def tool_version():
    try:
        return subprocess.check_output(["blood", "--version"], text=True, timeout=10).strip()
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", required=True)
    ap.add_argument("--out", default="bench/results/zazap_ui_linux.json")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--duration", type=float, default=30.0)
    ap.add_argument("--probes", type=int, default=3, help="startup probes per cache mode per run")
    ap.add_argument("--skip-window", action="store_true", help="only synthetic+startup (no 30 s idle sampling)")
    args = ap.parse_args()
    binary = pathlib.Path(args.binary).resolve()
    binary_bytes = binary.stat().st_size
    sha = hashlib.sha256(binary.read_bytes()).hexdigest()
    env = {
        "platform": platform.platform(),
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "cpu_model": cpu_model(),
        "logical_cpus": os.cpu_count(),
        "mem_total_mib": read_mem_total_mib(),
        "python": platform.python_version(),
        "blood_version": tool_version(),
        "binary": str(binary),
        "binary_sha256": sha,
        "binary_bytes": binary_bytes,
        "binary_mib": round(binary_bytes / (1024.0 * 1024.0), 3),
        "captured_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    protocol = {
        "kind": "zazap_ui_bench",
        "schema": 1,
        "runs": args.runs,
        "idle_seconds": args.duration,
        "scene_pt": [793, 496],
        "backing_scale": 2.0,
        "synthetic": {"chats": 10000, "messages": 100000},
        "startup": "warm page cache and binary-pages-evicted samples; cold OS cache not measured (requires privileged drop_caches)",
        "note": "Synthetic frames are headless pkg/ui Scene layout+display-list timing; real-window samples are process RSS/CPU via /proc including wgpu-native GPU/swapchain overhead. Values are measurements, not estimates.",
    }
    runs = []
    all_probes = []
    all_evicted = []
    for i in range(args.runs):
        syn = run_synthetic(binary)
        probes = [run_startup_probe(binary, evict=False) for _ in range(args.probes)]
        evicted = [run_startup_probe(binary, evict=True) for _ in range(args.probes)]
        for p in probes:
            p["cache"] = "warm"
        for p in evicted:
            p["cache"] = "binary_evicted"
        idle = None
        if not args.skip_window:
            idle = {"real_window": run_idle_window(binary, args.duration)}
        runs.append({"run": i + 1, "synthetic": syn, "startup_probes": probes,
                     "startup_probes_evicted": evicted, "idle": idle})
        all_probes.extend(probes)
        all_evicted.extend(evicted)
        print(f"run {i + 1}/{args.runs}: synthetic p95={syn['frame_p95_ms']} ms, "
              f"startup={probes[0]['first_frame_ms']} ms, "
              f"idle={'skipped' if idle is None else str(idle['real_window']['steady_rss_mib']) + ' MiB / ' + str(idle['real_window']['cpu_total_s']) + ' s CPU'}")
    summ = summarize(runs, all_probes, all_evicted)
    if not args.skip_window:
        startup_median = summ["startup_warm_first_frame_ms"]["median"]
        peak_rss = summ["real_idle_peak_rss_mib"]["median"]
        steady_rss = summ["real_idle_steady_rss_mib"]["median"]
        cpu_s = summ["real_idle_cpu_total_s"]["median"]
        processes = summ["real_idle_process_count"]["median"]
        if isinstance(processes, float) and processes.is_integer():
            processes = int(processes)
    else:
        startup_median = summ["startup_warm_first_frame_ms"]["median"]
        peak_rss = steady_rss = cpu_s = processes = None
    frame_p95 = summ["synthetic"]["frame_p95_ms"]["median"]
    tgt = targets(startup_median=startup_median, peak_rss=peak_rss, steady_rss=steady_rss,
                  cpu_s=cpu_s, processes=processes, binary_mib=env["binary_mib"],
                  frame_p95=frame_p95)
    out = {"environment": env, "protocol": protocol, "runs": runs,
           "summary": summ, "targets": tgt}
    dest = pathlib.Path(args.out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"summary": summ, "targets": tgt}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
