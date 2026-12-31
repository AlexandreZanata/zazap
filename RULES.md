# Zazap Rules

These rules are binding for humans and agents working on Zazap. Architecture decisions are in [ARCHITECTURE.md](ARCHITECTURE.md).

## R1 — Safety, ethics and legal

- Zazap is an unofficial open-source interoperability client; it is not affiliated with or endorsed by WhatsApp/Meta.
- Use only **your own** WhatsApp account for live tests. Never access, target, automate or message third parties without their consent.
- No spam, bulk messaging, scraping, account takeover, credential theft, or bypass of other users' authentication.
- Live network tests are opt-in: `ZA_LIVE=1`. The default test suite must be fully offline. Keep live traffic minimal (login + one message to your own second device/contact).
- If a live test risks account restriction, stop and ask the owner. Prefer mock/vector tests.

## R2 — Secrets

- Never commit or log: keys, seeds, QR payloads, session/auth databases, tokens, passwords, `.env` files, `*.db*`, `*.key`, `*.pem`.
- `.gitignore` must keep `*.db`, `*.db-*`, `.zazap/`, `.env` and key material out of Git. Database files are created with `0600` permissions.
- Error messages and telemetry must redact key material; never print auth blobs in CLI output, tests or metrics.
- Test fixtures use throwaway keys generated solely for tests.

## R3 — Capabilities and dependencies

- Core protocol packages (`wabinary`, `waproto`, `wacrypto`, `wanoise`, `wasignal`) declare `caps: []` — no Fs/Net/Process/Env/Clock/Random. Inject time, randomness, keys and nonces explicitly.
- Only leaf packages get capabilities: `wastore` (`[.Clock, .Fs, .Stdio]`), `watransport` (`[.Clock, .Net, .Random]`), `waclient` (needed subset) and `apps/zazap`.
- No `.Net` capability in core protocol packages. No new dependency or FFI without a documented justification and owner decision (see ARCHITECTURE.md crypto fallback rule).
- No `std.Unsafe` in protocol packages.

## R4 — Blood code style

- Follow `blood guide language`, `style`, `ownership`, `effects`, `naming` and `traps`.
- Use explicit `needs`/`fails`; prefer typed error enums and `?`/`??`; use `defer`/`errdefer` for cleanup.
- `let` is mutable by default (no `let mut`); use `mut x`/`move x` at call sites and `.clone()` intentionally (avoid clone ladder).
- No panics in protocol paths (`assert` for invariants only in tests/preconditions with proof); return typed errors for malformed input.
- Prefer small functions and small modules; avoid speculative abstractions.
- Docs/comments in English; keep public API names consistent with `blood guide naming`.

## R5 — Definition of Done (verification gate)

A change is done only when:

1. `blood_verify` (or `blood check`, `blood test`, `blood lint`) is green: check ok, all tests pass, **0 lint findings**.
2. New behavior has deterministic tests; codecs/crypto changes include golden vectors with provenance; malformed input is tested.
3. No skipped/disabled tests without a documented reason; never claim a test ran if it did not run.
4. Docs (`README.md`, `ARCHITECTURE.md`, `RULES.md`, `metrics/README.md`) are updated when behavior or flow changes.
5. Cross-repo `blood-mcp` validation passes when the script is available.
6. No secrets or generated artifacts are staged (`git status` review).

## R6 — MCP-first workflow

- Before writing Blood code, use `blood-mcp`: `blood_search_symbols` / `blood_get_symbol` for exact signatures, `blood_guide` for language/ownership/effects/style rules, `blood_examples` for working patterns, `blood_diagnostics_ref` for error codes.
- After edits, use `blood_verify` / `blood_check` / `blood_test` / `blood_lint` instead of guessing raw CLI behavior. Use `blood_show` (experimental) for signatures/docs/callers when needed.
- Prefer `blood-mcp` MCP tools over shell `blood` calls where a tool exists; do not hallucinate APIs.

## R7 — Fast iteration

- Work in small vertical slices: edit -> `blood_verify` -> next. Keep the offline verification loop fast (target: under 30 s for the full suite during M1–M4).
- Do not batch unrelated refactors; no speculative abstractions or new dependencies.
- Measure before optimizing; benchmark codecs/crypto only when a real target exists.

## R8 — Git workflow (PR-only, protected `main`)

- **`main` is protected.** Direct pushes, force-pushes, branch deletion and merges without CI are forbidden for everyone, including maintainers/admins.
- Every change goes through a **feature branch → Pull Request → required CI green → merge**. Branch names: `feat/...`, `fix/...`, `docs/...`, `test/...`, `chore/...`.
- Required CI checks on every PR: Linux `verify` (check/test/lint/verify) **and** Windows `windows` (check/test/lint) jobs in `.github/workflows/ci.yml`. A PR is merged only after both are success and the branch is up to date with `main` (strict status checks).
- Conventional commits: `feat:`, `fix:`, `test:`, `docs:`, `chore:`, `refactor:`; one logical change per commit. Rebase/merge only through the PR; delete the branch after merge.
- PR body must contain the stage report required by R15 (what changed, validations, contract coverage, benchmark/telemetry, risks, feature IDs). No self-merge before CI is green; no admin bypass.
- Never rewrite published history or force-push main. No secrets in history. Contributions are MIT-licensed. Reference implementations may be consulted for behavior only if their license permits; record provenance and do not copy code without compatible license and attribution.

## R9 — Resource accounting (starts after M0 commit)

- M0 (repo creation, architecture and rules) is the **baseline and is not counted** in the official telemetry.
- Starting at M1, **every** implementation/validation session appends one JSON object to `metrics/telemetry.jsonl` following `metrics/schema.json`.
- Required fields: session id/timestamps, phase, task, model, wall seconds, token counts (input/output/reasoning/cache read/cache write/total), reported cost USD, MCP calls total and by tool, shell and Blood CLI command counts, check/test/lint outcome (tests passed/total, lint findings), LOC delta, commit hash, notes.
- Use `null` plus a note when a value is unavailable; never invent numbers. No secrets or message contents in telemetry.
- Prefer measured sources: OpenCode JSON event stream for tokens/cost/time, `blood_verify` JSON for checks/tests/lint, `git diff --numstat` for LOC, MCP call counts from the session trace. One entry per work session/task; avoid double counting.
- Keep a short per-milestone summary in `metrics/README.md` (or `METRICS.md`) generated from the JSONL.

## R10 — Language

- Repository code, docs, commit messages and issues are in English. Conversation with the owner may be in Portuguese.

## R11 — Rust-grade engineering and baseline measurements

- Apply the practices in ARCHITECTURE.md §8: make illegal states unrepresentable, parse-don't-validate, borrowed views over copies, explicit typed errors, no panics in protocol/library paths, no speculative abstractions, minimal `pub`, constant-time secret comparisons, deterministic tests.
- **WhatSie 6.1.1 (installed Flatpak on Linux) is the official case-study baseline** for loading speed, peak/steady memory, CPU, process count and install footprint. Protocol and results: `docs/BENCHMARK.md`; script: `bench/whatsie_baseline.py`. For Windows, apply the same protocol against the WhatSie Windows build after the Linux validation gate; Windows numbers are reported separately and never mixed with Linux numbers.
- Performance claims require measurement: at least 3 runs, same machine/session recorded (OS, kernel, CPU, RAM, Wayland/X11), median and range reported, raw JSON saved under `bench/results/`. Never compare cold vs warm or fresh-profile vs existing-profile asymmetrically. Report missed targets honestly.

## R12 — Fast deployment

- Ship a single native binary per platform with no runtime dependencies (no Flatpak/Electron/Qt/WebEngine/Node). Linux x86_64 first.
- Release gate (all required): `blood_verify` green (0 lint), benchmark run recorded, release build succeeds, smoke test passes, SHA-256 generated, version/changelog updated, no secrets in artifacts, MCP validation passes.
- CI (`ci.yml`) must stay green on every push/PR; release (`release.yml`) is tag-driven, reproducible, and `package.lock` pins dependencies (exact Blood toolchain pin lands in M1). Keep build/test/release inside the budgets in ARCHITECTURE.md §9; if a budget is exceeded, measure and report it instead of hiding it.
- No telemetry upload, no background services, no network calls other than WhatsApp endpoints or the user's configured proxy; update checks are explicit, never an auto-update daemon in the MVP.

## R13 — Linux and Windows: both supported, Linux validates first

- Zazap ships and is optimized for **Linux and Windows**. Neither platform is a throwaway port: both have native implementations, release artifacts and CI validation.
- **Linux is always the primary validation and usage baseline:** architecture decisions, protocol correctness, performance/benchmarks, feature acceptance and telemetry start on Linux first.
- **Windows is applied after the Linux gate:** a change is Linux-validated first, then the same contracts/tests are run on Windows (`windows` CI job) before merge; OS integration features need the Windows implementation passing the shared platform contract before being marked done on both. Any temporary Linux-only exception requires explicit owner approval and a note in `docs/CONTRACTS.md`/`docs/RECON.md`.
- **Platform boundary:** core protocol packages stay OS-independent (`caps: []`). OS-specific work lives behind the `pkg/platform` contract (paths, atomic writes, file permissions/ACLs, single-instance lock, autostart, tray/notifications, clipboard/drag-drop, file dialogs, URL handling, permissions, proxy, secure storage, lifecycle/sleep). No OS `if` branches scattered in protocol/app logic.
- Both OS builds are optimized natively (no Electron/WebEngine/Qt/Node runtime; native filesystem/notification/tray/process APIs where appropriate). Release artifacts: `zazap-linux-x86_64` and `zazap-windows-x86_64.exe`, each with SHA-256 in `SHA256SUMS`.
- Windows performance is measured with the same benchmark protocol against the Windows baseline after Linux validation; targets in `docs/BENCHMARK.md` apply per platform and results are reported separately.

## R14 — Logical contracts covering all states

- Every state machine, persisted enum and protocol state transition must have a contract module plus exhaustive contract tests, following `docs/CONTRACTS.md`.
- Mandatory coverage for each contract: complete state universe (count + distinctness), complete event/input universe, total `step(state, event) -> Result<...>`, **100% of `state × event` pairs** checked against an independent oracle table in tests, reachability of every state from initial, terminal-state/reset invariants, forbidden-edge invariants, and persistence/wire round-trip when the state is persisted/encoded.
- No panics or silent default success in contract functions; illegal transitions return typed errors; contract modules are deterministic (`caps: []`, no ambient time/randomness/IO).
- Adding/removing a state or event requires updating the contract module, oracle test table, `docs/CONTRACTS.md` transition table and PR report in the same PR. No module/milestone is done without its contract tests green on Linux and Windows.
- The first implemented contract is `client_state.blood` (`ClientState`: 7 states × 8 events = 56 pairs; 15 valid / 41 invalid) with `client_state_tests.blood`.

## R15 — Stage reporting and validation

- Every stage/PR must report, with real command output and no invented results:
  1. What changed and why; feature IDs from `docs/RECON.md` (if applicable); risks/outstanding work.
  2. Verification commands and results: `blood_verify` (check/test/lint), Linux CI `verify`, Windows CI `windows`, MCP validation (`scripts/validate_zazap.py` when available).
  3. Contract coverage summary (states × events, valid/invalid counts, tests added) when contracts/state machines change.
  4. Benchmark/performance delta vs `docs/BENCHMARK.md` when startup/memory/CPU/disk behavior or hot paths change (3+ runs, raw JSON linked).
  5. Telemetry entry in `metrics/telemetry.jsonl` (official entries start at M1; M0/Phase 0 governance is baseline and not counted).
  6. Explicit OS order: Linux validated first, Windows applied/validated after; never claim Windows validation that did not run.
- A stage is not complete until its PR is merged with required CI green. Report failures honestly; do not hide or skip checks.
