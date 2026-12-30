# Zazap agent instructions

Read `README.md`, `ARCHITECTURE.md` and `RULES.md` before coding. Architecture and rules are closed for the MVP.

## Tooling

- `blood-mcp` is registered in `opencode.json` (binary `blood-mcp` on `PATH`). Prefer its MCP tools:
  - `blood_search_symbols` / `blood_get_symbol` / `blood_show` before guessing APIs.
  - `blood_guide` for language/ownership/effects/style/traps.
  - `blood_examples` / `blood_diagnostics_ref` when needed.
  - `blood_check`, `blood_test`, `blood_lint`, `blood_verify` after edits (use `blood_verify` as the gate).
- Use the VM test engine when Clang is unavailable (`engine: "vm"`).

## Workflow

1. Pick the next milestone slice from `ARCHITECTURE.md`.
2. Check APIs via `blood-mcp`; implement small; run `blood_verify` until check ok, tests pass, lint 0.
3. Add deterministic tests (golden vectors for codecs/crypto; mock transport for client logic).
4. Update docs if behavior/flow changes.
5. Starting at M1, append a telemetry entry to `metrics/telemetry.jsonl` (schema in `metrics/README.md`) using measured values only; M0 is baseline and not counted.
6. Commit with conventional commits. Never commit secrets, DBs, `.env`, keys or QR payloads.

## Non-negotiables

- Core protocol packages (`wabinary`, `waproto`, `wacrypto`, `wanoise`, `wasignal`): `caps: []`, offline, no `.Net`, no `std.Unsafe`.
- Live WhatsApp tests only with `ZA_LIVE=1` and the owner's own account; default suite offline.
- Zero lint findings; no fake success; report actual command results.
- Phase 0 is a single root package; M1 moves to the `workspace.blood` layout (`apps/zazap`, `pkg/*`).
- Cross-repo MCP validation: `python3 /home/iiii/PESSOAL-PROJETOS-ALEXANDRE/blood-mcp/scripts/validate_zazap.py /home/iiii/PESSOAL-PROJETOS-ALEXANDRE/blood-mcp/blood-mcp .` (when available).
