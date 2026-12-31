#!/usr/bin/env python3
"""Summarize Zazap M6-M11 Linux mock benchmark raw JSON files."""
import json
import pathlib
import time

ROOT = pathlib.Path(__file__).resolve().parent / "results"
OUT = ROOT / "zazap_final_linux.json"


def main() -> None:
    entries = []
    for path in sorted(ROOT.glob("zazap_m*_linux.json")):
        data = json.loads(path.read_text())
        entries.append({
            "source": path.name,
            "kind": data.get("kind"),
            "iterations_per_run": data.get("protocol", {}).get("iterations_per_run"),
            "runs": len(data.get("runs", [])),
            "summary": data.get("summary", {}),
            "environment": data.get("environment", {}),
        })
    out = {
        "schema": 1,
        "kind": "zazap_final_benchmark_summary",
        "captured_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "note": "Linux local deterministic mock workloads; separate raw files remain authoritative; no live network.",
        "benchmarks": entries,
    }
    OUT.write_text(json.dumps(out, indent=2) + "\n")
    print(f"wrote {OUT} ({len(entries)} benchmark files)")


if __name__ == "__main__":
    main()
