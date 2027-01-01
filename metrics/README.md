# Zazap metrics

Resource accounting for building and validating Zazap with **Blood + `blood-mcp` + OpenCode model**.

## Policy

- **M0 (repo setup, architecture, rules, MCP attach) is baseline and is NOT counted.**
- Counting starts at **M1** (first implementation task after the architecture commit).
- Every implementation/validation session appends one JSON object to `metrics/telemetry.jsonl` (one line, UTF-8, no trailing commas). Never invent numbers; use `null` + `notes` when unavailable.
- No secrets, keys, QR payloads or message contents in telemetry.

## Schema (`metrics/schema.json`)

| Field | Type | Description |
|---|---|---|
| `session_id` | string | UTC timestamp/ID, e.g. `2026-12-30T20:10:00Z-m1-wabinary` |
| `phase` | string | Milestone: `M1`..`M13`, `F1-F5`, `UI` (native UI library slice) or `post-MVP` |
| `task` | string | Short task name |
| `model` | string | OpenCode model id, e.g. `opencode-go/deepseek-v4.1-flash` |
| `started_at` / `ended_at` | string/null | ISO-8601 UTC |
| `wall_seconds` | number/null | Wall-clock seconds for the work session/task |
| `tokens` | object/null | `input`, `output`, `reasoning`, `cache_read`, `cache_write`, `total` (integers or null) |
| `cost_usd` | number/null | Cost reported by OpenCode/provider |
| `mcp_calls` | object | `total` + `by_tool` counts (`blood_verify`, `blood_search_symbols`, ...) |
| `shell_calls` | integer/null | Non-MCP shell commands executed by the agent |
| `blood_commands` | integer/null | Direct `blood` CLI invocations (check/test/lint/etc.) |
| `check_ok` | boolean/null | `blood check` outcome |
| `tests_passed` / `tests_total` | integer/null | From `blood_verify`/`blood test` |
| `lint_findings` | integer/null | Total lint findings (errors + warnings + advice) |
| `loc_added` / `loc_removed` | integer/null | `git diff --numstat` totals for the session commit(s) |
| `commit` | string/null | Commit hash(es) produced |
| `notes` | string | Measurement caveats, sources, anything missing |

## Collection sources

- Wall time / tokens / cost: OpenCode JSON event stream (same fields as `blood-mcp/case-studies/*/run_case_study.py`).
- MCP calls: session trace, grouped by tool name.
- Check/test/lint: `blood_verify` structured JSON.
- LOC: `git diff --numstat` / `git show --stat`.
- If a source is unavailable, record `null` and explain in `notes` — do not estimate silently.

## Milestone summary (from telemetry.jsonl)

| Phase | Task | Model | Wall (s) | Tests | Lint | Tokens total | Cost USD (reported) |
|---|---|---|---|---|---|---|---|
| M1 | workspace split + WABinary codec + contracts | opencode-go/deepseek-v4.1-flash | 457 | 17/17 | 0 | 36943413 | 0.00 |
| M2 | waproto wire subset + typed MVP schemas + contracts | opencode-go/deepseek-v4.1-flash | 268 | 28/28 | 0 | 50339668 | 0.00 |
| UI | native UI library + four themes + deterministic demo + captures/benchmark | opencode-go/deepseek-v4.1-flash | — | 49/49 | 0 | — | — |
| M3 | wacrypto AES-256-CBC/HMAC/XEdDSA + wanoise Noise XX + vectors | opencode-go/deepseek-v4.1-flash | — | 58/58 | 0 | — | — |
| M4 | wasignal X3DH/Double Ratchet + wastore SQLite migrations/CRUD | opencode-go/deepseek-v4.1-flash | — | 64/64 | 0 | — | — |
| M5 | watransport + pairing/login + CLI + beta 0.1 policy/dependabol/perf audit | opencode-go/deepseek-v4.1-flash | — | 72/72 | 0 | — | — |
| M6 | 1:1 messaging/receipts/outbox retry + Noise-framed mock transport + CLI send/watch/bench | opencode-go/deepseek-v4.1-flash | — | 77/77 | 0 | — | — |
| M7 | groups & sync core (sender keys, group messaging, app-state/history sync) + CI efficiency | opencode-go/deepseek-v4.1-flash | — | 92/92 | 0 | — | — |
| M8 | media core (validation/crypto/progressive/proto) + upload/download manager + cache bounds + bench-media | opencode-go/deepseek-v4.1-flash | — | 100/100 | 0 | — | — |
| M9 | status/channels/communities/view events core + contracts + schema v6 + bench-social | opencode-go/deepseek-v4.1-flash | — | 107/107 | 0 | — | — |
| M10 | calls lifecycle/signaling/SDP/SRTP keys/media controls/permissions + contracts + schema v7 + bench-call | opencode-go/deepseek-v4.1-flash | — | 113/113 | 0 | — | — |
| M11 | business profile/catalog/quick replies/labels/cart-orders + contracts + schema v8 + bench-business | opencode-go/deepseek-v4.1-flash | — | 119/119 | 0 | — | — |
| M12 | desktop UX core (settings/prefs, lock/notifications contracts, passcode, proxy, i18n, deep links) + platform seams/diagnostics | opencode-go/deepseek-v4.1-flash | — | 124/124 | 0 | — | — |
| M13 | hardening/fuzz/secret hygiene + security audit + asset verifier/release cache + final benchmark summary | opencode-go/deepseek-v4.1-flash | — | 127/127 | 0 | — | — |
| F1-F5 | contacts/blocklist + chat management/search + encrypted secret vault + crash/update/bug report + CLI settings/profiles | opencode-go/deepseek-v4.1-flash | — | 132/132 | 0 | — | — |

## Files

- `bench/results/` — benchmark raw JSON (WhatSie baseline + future Zazap runs; see `docs/BENCHMARK.md`); separate from per-session telemetry.
- `metrics/schema.json` — machine-readable schema.
- `metrics/telemetry.jsonl` — official entries (starts empty at M0; first entry in M1).
- `metrics/README.md` — this document + per-milestone summary table (updated from JSONL).
| post-MVP | desktop services, 7 languages, voice, lock, proxy, linking path, call transport core, two reviews and their fixes | claude-opus-5-6 | — | 349/349 | 0 | — | — |
