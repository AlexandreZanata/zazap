# Zazap — Benchmark baseline: WhatSie 6.1.1 (installed)

**Purpose:** the installed **WhatSie 6.1.1** Flatpak on this machine is the comparison baseline for Zazap's case study: loading speed, peak/steady memory, CPU, process count and disk footprint. Every Zazap release candidate is measured against this protocol and these numbers.

**Status:** Phase 0 baseline measurement (not counted in telemetry). Targets below are goals to validate, not claims.

## 1. Environment

| Item | Value |
|---|---|
| Machine | Linux x86_64 (`7.3.9-76070309-generic`), Pop!_OS 24.04 LTS |
| CPU / RAM | 16 logical cores / 31.05 GiB |
| Session | Wayland (`wayland-1`), desktop COSMIC |
| WhatSie | `com.ktechpit.whatsie` **6.1.1** (Flathub, MIT), upstream `keshavbhatt/whatsie` |
| Runtime | `org.kde.Platform/x86_64/6.11` |
| Flatpak | 1.18.1 |
| Date | 2026-12-30 (UTC log `2026-12-31T00:01:13Z`) |
| Measurement script | `bench/whatsie_baseline.py` |
| Raw results | `bench/results/whatsie_6.1.1_installed.json` |

## 2. Method

- Launch: `flatpak run com.ktechpit.whatsie` (installed app and existing profile, not a fresh profile).
- Sample interval: 0.25 s; each run observed for **30 s**; **3 sequential runs** (no simultaneous instances).
- Process tree tracked recursively from the Flatpak process (`whatsie`, `bwrap`, `QtWebEngineProcess` *browser/renderer/gpu/utility/zygote*).
- **RSS** = sum of resident set size across the process tree; **PSS** = sum of `Pss` from `/proc/<pid>/smaps_rollup` (proportional shared memory, less double-counting).
- **CPU** = cumulative user+system CPU time of all tracked processes across the run (`cpu_total_s`).
- **Peak** = max sample; **steady** = last sample at 30 s; **settle** = first time ≥3 s with 1 s average CPU ≤2% of one core and RSS drift ≤16 MiB.
- Disk: Flatpak installed app size, required runtime size, and existing user profile directory size. No chat content, contacts, keys or media were read; only process/memory/CPU metrics and package metadata.
- Raw app version from `flatpak info`; timeline downsampled to 1 s in the JSON.

Reproduce:

```sh
python3 bench/whatsie_baseline.py --duration 30 --runs 3 --out bench/results/whatsie_6.1.1_installed.json
```

## 3. Results (WhatSie 6.1.1, installed profile)

| Metric | Run 1 | Run 2 | Run 3 | Median | Range |
|---|---|---|---|---|---|
| First `whatsie`/`bwrap` process (s) | 0.258 | 0.258 | 0.259 | 0.258 | 0.258–0.259 |
| First `QtWebEngineProcess` spawn (s) | 0.258 | 0.258 | 0.259 | 0.258 | 0.258–0.259 |
| Peak RSS (MiB) | 1830.6 | 1483.5 | 1812.7 | **1812.7** | 1483.5–1830.6 |
| Peak PSS (MiB) | 1463.7 | 1111.0 | 1445.8 | **1445.8** | 1111.0–1463.7 |
| Time of peak (`peak_at_s`) | 7.38 | 8.22 | 7.15 | **7.38** | 7.15–8.22 |
| Steady RSS at 30 s (MiB) | 1660.0 | 1331.8 | 1646.6 | **1646.6** | 1331.8–1660.0 |
| Steady PSS at 30 s (MiB) | 1410.9 | 1081.2 | 1396.3 | **1396.3** | 1081.2–1410.9 |
| Peak process count | 9 | 9 | 9 | **9** | 9 |
| CPU total over 30 s (CPU-seconds) | 15.10 | 20.84 | 16.51 | **16.51** | 15.10–20.84 |
| Settle time (s) | not reached | 27.19 | not reached | **not reached** | — |

Startup memory/CPU progression (run 1, 1 s samples):

| t (s) | RSS (MiB) | PSS (MiB) | CPU (%) | Processes |
|---|---|---|---|---|
| 0.0 | 17.4 | 6.2 | 0 | 1 |
| 1.05 | 779.8 | 557.7 | 52.8 | 8 |
| 2.95 | 1050.9 | 823.5 | 84.3 | 8 |
| 4.88 | 1321.8 | 1094.6 | 110.2 | 8 |
| 5.99 | 1605.7 | 1328.8 | 279.0 | 8 |
| 7.10 | 1822.3 | 1455.4 | 143.3 | 9 |
| 10.0 | ~1700 | ~1430 | ~7–14 | 8 |
| 30.0 | 1660.0 | 1410.9 | — | 8–9 |

Peak memory composition (run 1, at peak): 3 `QtWebEngineProcess` renderers RSS 1340.2 MiB / PSS 1133.5 MiB; main `whatsie` RSS 370.7 MiB / PSS 290.3 MiB; zygotes RSS 115.9 MiB / PSS 39.4 MiB; `bwrap` RSS 3.9 MiB / PSS 0.4 MiB.

### Disk footprint

| Item | Size |
|---|---|
| WhatSie Flatpak app (`flatpak info --show-size`) | 313.7 MiB (328.9 MB decimal) |
| KDE runtime `org.kde.Platform/6.11` | 1031.6 MiB |
| App + runtime | **1345.3 MiB** |
| Existing user profile dir `~/.var/app/com.ktechpit.whatsie` | 2191.6 MiB |

## 4. Observations

- Memory is dominated by multi-process QtWebEngine (three renderer processes + main process + zygotes), not by the WhatsApp protocol.
- The app allocates **~780 MiB RSS within ~1 s**, reaches **~1.8 GiB peak around 7–8 s**, and remains **~1.3–1.7 GiB** at 30 s. In 2 of 3 runs it never reaches the CPU/RSS settle criterion within 30 s (continuous background activity).
- Run-to-run variance (1.48–1.83 GiB peak) comes from the existing logged-in profile (2.19 GiB of cache/history) and live background sync; a fresh-profile baseline is a later addition, not a replacement for the installed baseline.
- Process count is 8–9 (1 main + 3 renderers + 3 zygotes + 2 `bwrap` at peak).
- Desktop-shell features (tray, notifications, calls, spellcheck, etc.) come from WhatSie/Chrome; Zazap reimplements the protocol natively and must build the shell features listed in `docs/RECON.md` §2.

## 5. Zazap comparison protocol and targets (to validate)

When Zazap binaries exist, measure them with the same script/metric definitions (plus an instrumented first-interactive-frame marker; Windows-ready detection on Wayland is not available for WhatSie, so compare startup using: first process, first renderer/window-ready marker, peak/steady RSS/PSS, CPU, process count, disk).

**Targets for the native MVP (aspirational, to be validated with 3+ runs, same machine):**

| Metric | WhatSie 6.1.1 baseline (median) | Zazap target (native Blood) |
|---|---|---|
| Startup to interactive (first frame/CLI ready) | renderer spawn 0.26 s; peak at ~7.4 s; settle often >30 s | **< 100 ms** CLI ready; GUI first frame **< 250 ms** |
| Peak RSS during login/messaging | 1812.7 MiB | **< 128 MiB** (hard budget); stretch goal < 100 MiB |
| Steady idle RSS | 1646.6 MiB | **< 64 MiB** |
| Processes | 9 | **1** (plus optional isolated helper if justified) |
| CPU total during 30 s startup | 16.51 CPU-s | **< 0.5 CPU-s** |
| Install footprint | 1345.3 MiB app+runtime | **< 20 MiB single binary** (plus optional dictionaries) |

Rules: always report the environment, sample count, median and range; separate cold vs warm start and first-run vs existing-profile; never compare a Zazap warm run against WhatSie cold or vice versa; include the raw JSON under `bench/results/`. Any regression or missed target is reported honestly, not hidden.

## 6. Windows validation (applied after the Linux gate)

- Linux is always measured and validated first; Windows measurements follow only after the Linux gate passes.
- Windows uses the same metric definitions and script adapted to the native `zazap.exe` (single process, instrumented startup marker). The Windows baseline is the WhatSie Windows build measured on the same Windows machine with the same protocol; results are stored separately in `bench/results/` (e.g. `whatsie_<version>_windows.json`, `zazap_<version>_windows.json`).
- Windows numbers are never mixed with Linux numbers; each platform has its own medians, ranges, environment record and pass/fail against the targets in §5. No Windows performance claim is valid without a recorded run.

## 7. Zazap UI demo measurement (Linux, 2026-12-31)

**Scope:** local deterministic demo (`zazap_ui_app`) over `pkg/zazap_ui` + `pkg/ui`/`wgpu-native`, not the integrated protocol client. **Environment:** same reference Linux machine as §1 (16 logical CPUs, 31.05 GiB RAM, Pop!_OS, Wayland; `blood 0.0.28 (#de7e0ab5, store vintage #b6a0044a)`; `wgpu-native 29.0.1.1`; Clang 19 wrapper `UI_LINUX_HAS_WGPU=1`). Release binary: 1.900 MiB (SHA-256 `6a880e614349d94f…`). **Runs:** 3 comparable runs (`--runs 3 --duration 30 --probes 3`), raw JSON in [`bench/results/zazap_ui_linux.json`](../bench/results/zazap_ui_linux.json), script [`bench/zazap_ui_bench.py`](../bench/zazap_ui_bench.py).

Two cost layers are reported separately:

1. **Synthetic core** (`--bench`, headless `pkg/ui` Scene, 793×496 pt at 2×, no GPU present): 10,000 chats / 100,000 messages built on demand; 120 wheel-scroll frames (40 pt each); search `Conversa 9999`; 400 theme+conversation switch cycles; 60 idle ticks (no invalidation). This isolates layout/state/virtualization cost from the renderer.

2. **Real window** (`--startup-probe` and 30 s idle sampling via `/proc`): live window with the native wgpu renderer. Startup is reported warm (page cache warm) and with binary pages evicted (`posix_fadvise DONTNEED`); a full cold-cache run requires privileged `drop_caches` and was not performed.

### Results (median and range of 3 runs; 9 startup probes each mode)

| Metric | Median | Range | Notes |
|---|---|---|---|
| Synthetic: build 10k chats / 100k messages (ms) | 15.412 | 14.623–16.141 | on-demand state construction |
| Synthetic: first headless frame (ms) | 2.012 | 1.845–2.016 | Scene layout + display list |
| Synthetic: scroll frame p50 (ms) | 0.478 | 0.464–0.496 | 120 frames |
| Synthetic: scroll frame p95 (ms) | 0.51 | 0.485–0.518 | target ≤16.7 ms |
| Synthetic: scroll frame p99 (ms) | 0.547 | 0.509–0.605 |  |
| Synthetic: search apply (ms) | 15.325 | 15.219–15.559 | full 100k-message scan for query `Conversa 9999`, 1 match |
| Synthetic: search frame (ms) | 15.809 | 15.692–15.878 | apply + redraw |
| Synthetic: materialized contacts / messages | 13 / 9 | — | virtual window at 793×496 pt |
| Synthetic: scene nodes | 290 | — | bounded independent of dataset size |
| Synthetic: RSS after build / idle (MiB) | 42.3164 / 49.918 | 42.2461–42.3398 / 49.9023–49.9336 | idle after 400 churn cycles |
| Synthetic: peak RSS (MiB) | 49.918 | 49.9023–49.9336 |  |
| Synthetic: churn RSS growth first/second half (MiB) | 2.6914 / 0.0 | 2.6914–2.6914 / 0.0–0.0 | 200+200 theme/chat switch cycles |
| Synthetic: idle non-idle frames / 60 ticks | 0 | 0 | no redraw without events |
| Real window: first frame warm (ms) | 135.877 | 129.374–146.907 | 9 warm probes |
| Real window: first frame binary-evicted (ms) | 147.733 | 139.692–153.104 | 9 probes |
| Real window: idle RSS at 30 s (MiB) | 192.441 | 192.363–192.555 | includes wgpu/EGL/software fallback mappings |
| Real window: peak RSS (MiB) | 192.441 | 192.363–192.555 |  |
| Real window: CPU over 30 s (CPU-s) | 0.13 | 0.13–0.14 | user+sys, 1 process |
| Real window: processes | 1 | 1 | no helper processes |
| Binary size (MiB) | 1.900 | — | single release binary |

### Targets vs results (UI demo, Linux)

| Target (from §5) | Measured median | Status |
|---|---|---|
| First interactive frame < 250 ms | 135.877 ms warm / 147.733 ms binary-evicted | **Pass** |
| Idle RSS < 64 MiB | 192.441 MiB real window (49.918 MiB headless idle; 42.3164 MiB after build) | **Fail** real window; headless core passes |
| Peak RSS < 128 MiB | 192.441 MiB real window (49.918 MiB headless synthetic) | **Fail** real window; headless core passes |
| CPU over 30 s < 0.5 CPU-s | 0.13 CPU-s | **Pass** |
| One process | 1 | **Pass** |
| Binary < 20 MiB | 1.900 MiB | **Pass** |
| Synthetic frame p95 ≤ 16.7 ms (60 Hz) | 0.51 ms | **Pass** |

**Findings:** the pure UI/virtualization layer is well inside the frame, search, memory and idle budgets (headless idle RSS ≈49.9 MiB, p95 <1 ms, search ≈15 ms dominated by the deliberate 100k-message scan, zero idle redraws). The **real window exceeds the 64/128 MiB memory targets** on this Linux software-fallback environment (~192 MiB steady RSS, dominated by wgpu-native/EGL/LLVM graphics libraries and swapchain/texture allocations, not by the UI dataset or state — the dataset holds 10k chats/100k messages in ~50 MiB in the same binary). This is reported honestly as a renderer feasibility/optimization risk, not hidden; GPU-driver/memory mapping behavior may differ on other machines. Windows benchmark numbers are pending the Windows validation/measurement pass and are never mixed with Linux numbers.

### After desktop services, sound and languages (2027-01-01)

`bench/results/zazap_ui_desktop_linux.json` compares `537a571` with the version that added `pkg/platform`,
`pkg/waaudio` and 7 languages, run alternately on one private X server while other programs kept the
machine busy. First frame 485 against 476 ms, memory 222.4 against 224.9 MiB, frame p95 2.4 against 4.6 ms,
binary 2.80 against 3.88 MB (3.90 MB after the review
fixes, which changed no frame time in 9 alternating synthetic runs). The absolute values are not comparable with the table above. A run on a quiet machine is pending, and so is
any measurement of the protocol client with a real account.
