# Zazap agent instructions

Read `README.md`, `ARCHITECTURE.md`, `RULES.md` and `docs/RECON.md` before coding. Architecture and rules are closed for the MVP; `docs/RECON.md` is the master feature catalog (`todo → verify → done`), and `docs/BENCHMARK.md` defines the WhatSie 6.1.1 baseline protocol/targets.

## Tooling

- `blood-mcp` is registered in `opencode.json` (binary `blood-mcp` on `PATH`). Prefer its MCP tools:
  - `blood_search_symbols` / `blood_get_symbol` / `blood_show` before guessing APIs.
  - `blood_guide` for language/ownership/effects/style/traps.
  - `blood_examples` / `blood_diagnostics_ref` when needed.
  - `blood_check`, `blood_test`, `blood_lint`, `blood_verify` after edits (use `blood_verify` as the gate).
- Use the VM test engine when Clang is unavailable (`engine: "vm"`).

## Workflow

1. Never commit or push directly to `main` (protected). Create a branch (`feat/...`, `fix/...`, `docs/...`, `test/...`, `chore/...`), open a PR, and merge only after required CI is green: Linux `verify` + Windows `windows`, branch up to date. No admin bypass.
2. Pick the next milestone slice from `ARCHITECTURE.md` / feature IDs in `docs/RECON.md`.
3. Check APIs via `blood-mcp`; implement small; run `blood_verify` until check ok, tests pass, lint 0.
4. Add deterministic tests (golden vectors for codecs/crypto; mock transport for client logic). Every state machine/enum with transitions needs a logical contract + exhaustive `state × event` tests per `docs/CONTRACTS.md`: complete state/event universes, 100% pairs vs independent oracle, reachability, terminal/forbidden-edge invariants, persistence round-trip; update docs/CONTRACTS.md transition table in the same PR.
5. Update docs if behavior/flow changes.
6. Linux validates first; Windows applies after (`windows` CI job, same contracts, native `pkg/platform` Windows implementation). Never claim Windows validation that did not run.
7. Starting at M1, append a telemetry entry to `metrics/telemetry.jsonl` (schema in `metrics/README.md`) using measured values only; M0/Phase 0 governance is baseline and not counted.
7b. **Beta 0.1 version policy (mandatory):** stay on the `0.1` line until the owner explicitly exits it after validation with real users. Every correction/adjustment published in 0.1 increments the three-digit revision (`0.1.001`, `0.1.002`, `0.1.003`, ...) and always carries the date in `MM-DD-YYYY`: `0.1.<NNN>-<MM>-<DD>-<YYYY>` (example `0.1.001-10-30-2026`). Use the same string in `VERSION`, `package.blood`, Git tag `v0.1.<NNN>-<MM>-<DD>-<YYYY>`, release notes and docs. Full spec: `docs/VERSIONING.md`. Never bump away from 0.1 automatically.
8. Commit with conventional commits. Never commit secrets, DBs, `.env`, keys or QR payloads.
9. Map each implemented feature to its ID in `docs/RECON.md` and update its status. Measure performance against `docs/BENCHMARK.md` (3+ runs, raw JSON in `bench/results/`); never claim performance without measurements.
10. Each stage/PR reports (RULES.md R15): changes, feature IDs, commands/results, contract coverage, benchmark/telemetry, Linux-first/Windows-after status, risks/pending. Fast deployment rules: RULES.md R12–R13, ARCHITECTURE.md §9–§10.

## Non-negotiables

- Core protocol packages (`wabinary`, `waproto`, `wacrypto`, `wanoise`, `wasignal`): `caps: []`, offline, no `.Net`, no `std.Unsafe`.
- Live WhatsApp tests only with `ZA_LIVE=1` and the owner's own account; default suite offline.
- Zero lint findings; no fake success; report actual command results.
- Layout is `workspace.blood` (`apps/zazap`, `apps/zazap-ui`, `pkg/wabinary`, `pkg/waproto`, `pkg/waclient`, `pkg/zazap_ui`, `pkg/platform`, `pkg/waaudio`, `pkg/waqr`, `pkg/wartc` and others). The UI demo (`apps/zazap-ui`) is a platform adapter over pure `pkg/zazap_ui`; keep presentation/state in the pure library and protocol untouched. WABinary token tables and WAProto field numbers/schema subset are MIT-attributed in `THIRD_PARTY_NOTICES.md`.
- Cross-repo MCP validation: `python3 /home/iiii/PESSOAL-PROJETOS-ALEXANDRE/blood-mcp/scripts/validate_zazap.py /home/iiii/PESSOAL-PROJETOS-ALEXANDRE/blood-mcp/blood-mcp .` (when available).
