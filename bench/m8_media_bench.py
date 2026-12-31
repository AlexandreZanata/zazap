#!/usr/bin/env python3
"""M8 deterministic mock media benchmark (3 comparable runs, raw JSON)."""
import argparse, hashlib, json, os, pathlib, platform, statistics, subprocess, sys, tempfile, time


def rng(vals):
    return [min(vals), max(vals)] if vals else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", required=True)
    ap.add_argument("--out", default="bench/results/zazap_m8_linux.json")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--iterations", type=int, default=100)
    args = ap.parse_args()
    binary = pathlib.Path(args.binary).resolve()
    runs = []
    for run in range(1, args.runs + 1):
        td = tempfile.mkdtemp(prefix="zazap_m6_bench_", dir="/tmp/opencode")
        try:
            out = subprocess.check_output(
                [str(binary), "bench-media", "--dir", td, "--iterations", str(args.iterations)],
                text=True, timeout=300, stderr=subprocess.DEVNULL,
            ).strip().splitlines()[-1]
            data = json.loads(out)
            data["run"] = run
            runs.append(data)
            print(f"run {run}: {data['iterations']} mock media roundtrips in {data['elapsed_ms']:.1f} ms "
                  f"(avg {data['avg_ms']:.3f} ms, rss {data['rss_mib']:.2f} MiB)")
        finally:
            subprocess.run(["rm", "-rf", td])
    keys = ["elapsed_ms", "avg_ms", "rss_mib"]
    summary = {}
    for k in keys:
        vals = [r[k] for r in runs]
        summary[k] = {"median": round(statistics.median(vals), 4), "range": [round(min(vals), 4), round(max(vals), 4)]}
    result = {
        "schema": 1,
        "kind": "zazap_m8_media_roundtrip",
        "captured_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "environment": {
            "platform": platform.platform(), "machine": platform.machine(),
            "python": platform.python_version(), "binary_sha256": hashlib.sha256(binary.read_bytes()).hexdigest(),
            "binary_bytes": binary.stat().st_size,
        },
        "protocol": {
            "iterations_per_run": args.iterations,
            "workload": "prepare_media_upload (validate+AES-CBC/HMAC media encrypt) + mock CDN upload + descriptor wire + chunked download/decrypt over real SQLite/cache dirs in temp dir; no network",
            "runs": args.runs,
        },
        "runs": runs,
        "summary": summary,
    }
    dest = pathlib.Path(args.out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
