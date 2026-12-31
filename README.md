# Zazap

**Zazap** is an open-source WhatsApp Web (Multi-Device) client written in [Blood](https://blood-lang.org) — built as a fast, measurable proving ground for the language and for [`blood-mcp`](https://github.com/AlexandreZanata/blood-mcp).

> Status: **M2 — WABinary + waproto wire/schema subset implemented** (v0.3.0).
> Resource accounting started at **M1** (see [metrics/README.md](metrics/README.md)).

- Architecture (incl. Rust-grade practices & fast deployment): [ARCHITECTURE.md](ARCHITECTURE.md)
- Engineering and safety rules: [RULES.md](RULES.md)
- Full WhatsApp Web feature reconnaissance: [docs/RECON.md](docs/RECON.md)
- Logical contracts & state coverage: [docs/CONTRACTS.md](docs/CONTRACTS.md)
- WhatSie 6.1.1 benchmark baseline: [docs/BENCHMARK.md](docs/BENCHMARK.md)
- Agent/contributor workflow: [AGENTS.md](AGENTS.md)
- Metrics and telemetry: [metrics/README.md](metrics/README.md)
- License: [MIT](LICENSE)

## Why

Blood is a pre-alpha language (currently `0.0.25`/`0.0.26`). Building a real protocol client exposes compiler gaps, ownership/effects ergonomics, crypto/stdlib coverage, and validation speed. Zazap is deliberately layered so every protocol primitive is testable offline, with live WhatsApp traffic isolated behind a flag.

This is an unofficial interoperability client, **not affiliated with or endorsed by WhatsApp or Meta**. Use it only with your own account and at your own risk. See [RULES.md](RULES.md).

## Target architecture (summary)

```
apps/zazap          CLI (login, status, send, watch, logout)
  └─ pkg/waclient   pairing/login state machine, sessions, send/receive, receipts, reconnect
                     └─ pkg/wastore      bsqlite persistence (auth, identities, prekeys, sessions, messages)
  └─ pkg/watransport  WebSocket + TLS transport (wss://web.whatsapp.com/ws/chat)
  └─ pkg/wanoise      Noise_XX_25519_AESGCM_SHA256 handshake + encrypted transport
  └─ pkg/wabinary     WhatsApp binary node codec
  └─ pkg/waproto      protobuf wire subset + WhatsApp message schemas
  └─ pkg/wasignal     Signal sessions, Double Ratchet, sender keys
  └─ pkg/wacrypto     pure-Blood crypto gaps (XEdDSA, AES-CBC + HMAC-SHA256)
```

Core protocol packages have `caps: []` and are fully offline-testable. Only transport/store/app packages receive capabilities. Blood's stdlib already provides X25519, HKDF, SHA-256/512, HMAC, AES-GCM, ChaCha20-Poly1305 and Ed25519; `http` provides WebSocket + TLS and `bsqlite` provides SQLite.

## Milestones

| Phase | Scope | Exit criteria |
|---|---|---|
| **M0** | Repo, architecture, rules, MCP attach, compilable scaffold | Docs committed; `blood_verify` green; Zazap MCP validation passing (this phase is not counted) |
| **M1** | Workspace split + `wabinary` node codec | **Done (v0.2.0):** workspace `apps/zazap` + `pkg/wabinary` + `pkg/waclient`; codec with token tables, packed nibbles/hex, JID tags, strict limits; golden vectors + round-trip/malformed contract tests (17/17, 0 lint) |
| **M2** | `waproto` wire subset + schemas | **Done (v0.3.0):** varint/zigzag/fixed32/64/length-delimited wire, strict errors (8 `WireErrorKind`), unknown-field skipping; typed subset for `ClientPayload`/`UserAgent`/`MessageKey`/`Message`/`ExtendedTextMessage`/`PreKeySignalMessage`/prekey records; golden + round-trip + contract tests (workspace 28/28, 0 lint) |
| **M3** | `wacrypto` gaps + `wanoise` | AES-CBC/HMAC + XEdDSA vectors; Noise XX handshake vectors |
| **M4** | `wasignal` + `wastore` | Double Ratchet vectors; SQLite schema/migration tests; no key leaks |
| **M5** | `watransport` + pairing/login + CLI `login`/`status` | Mock-transport state-machine tests; live smoke gated by `ZA_LIVE=1` with own number |
| **M6** | 1:1 text send/receive, receipts, `watch`, reconnect | Offline tests + minimal live smoke; performance/telemetry report |
| **M7–M13** | Groups, media, status/channels/communities, calls, business, desktop UX (WhatSie parity), hardening/packaging | Feature-by-feature against the master catalog in [docs/RECON.md](docs/RECON.md) |

The full feature catalog (WhatsApp Web + WhatSie desktop shell) is tracked in [docs/RECON.md](docs/RECON.md); nothing is dropped, features are implemented incrementally with `todo → verify → done` status.

## Linux and Windows (Linux validates first)

Zazap ships native binaries for **Linux and Windows**, optimized for each OS with no shared WebEngine/Electron runtime. **Linux is always the primary validation and usage baseline** (benchmarks, feature acceptance, telemetry); Windows follows the same contracts after the Linux gate passes (CI `windows` job, same test/contract suite, native `pkg/platform` Windows implementation, Windows benchmark separate). Release artifacts: `zazap-linux-x86_64` and `zazap-windows-x86_64.exe` with `SHA256SUMS`.

## Logical contracts covering all states

Every state machine/enum with transitions (and codec error taxonomy) has a contract module and exhaustive tests. See [docs/CONTRACTS.md](docs/CONTRACTS.md). Implemented so far:
- `pkg/waclient/client_state.blood`: `ClientState` 7 states × 8 events = 56 pairs, 15 valid / 41 invalid.
- `pkg/wabinary/codec.blood`: WABinary codec covering every token/tag class (tokens, dictionaries, nibble/hex, JID pair/AD/FB/INTEROP, BINARY_8/20/32, LIST_EMPTY/8/16) and all **13 `CodecErrorKind` variants** triggered by malformed/crafted inputs.
- `pkg/waproto/wire.blood` + `schema.blood`: protobuf wire subset (varint, zigzag, fixed32/64, length-delimited, unknown-field skip) and typed MVP schema subset; all **8 `WireErrorKind` variants** triggered, all enum variants round-tripped.
- Workspace total: **28/28 tests, 0 lint findings** (Linux primary; Windows CI runs the same suite).

## Baseline: WhatSie 6.1.1 (case-study comparison)

The installed **WhatSie 6.1.1** Flatpak is the comparison baseline (loading speed, peak/steady RSS·PSS, CPU, process count, disk). Measured baseline on this machine: **peak RSS 1812.7 MiB median (range 1483.5–1830.6)**, **peak PSS 1445.8 MiB**, **9 processes**, **16.51 CPU-s over 30 s**, **1345.3 MiB app+runtime** — see [docs/BENCHMARK.md](docs/BENCHMARK.md), script `bench/whatsie_baseline.py`, raw JSON `bench/results/whatsie_6.1.1_installed.json`.

## Quick start (Blood)

Requirements: Blood `0.0.25+` and Clang 16+ (or `BLOOD_CC`).

```sh
blood check
blood test
blood lint
```

Workspace layout (M2): `workspace.blood` members `apps/zazap`, `pkg/wabinary`, `pkg/waproto`, `pkg/waclient`. Build: `blood build --release zazap.main -o ./zazap` (binary prints `zazap 0.3.0 (M2: waproto)`). WABinary token tables and WAProto field numbers/schema subset derive from MIT-licensed protococktail/Baileys data; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Validation with `blood-mcp`

This repository is a live test case for [`blood-mcp`](https://github.com/AlexandreZanata/blood-mcp). `opencode.json` registers the `blood-mcp` MCP server (`blood-mcp` on `PATH`), and `AGENTS.md` instructs agents to use it for API lookup, checks, tests, lint, maps, and symbol/caller inspection.

Cross-repo validation lives in `blood-mcp`:

```sh
python3 /path/to/blood-mcp/scripts/validate_zazap.py /path/to/blood-mcp/blood-mcp /path/to/zazap
```

## Resource accounting

After M0, every implementation session logs wall time, model tokens, reported cost, MCP tool calls, shell/Blood commands, check/test/lint outcomes and LOC delta to [`metrics/telemetry.jsonl`](metrics/telemetry.jsonl). Schema and rules: [metrics/README.md](metrics/README.md).

## Contributing (PR-only, protected `main`)

Read [RULES.md](RULES.md), [ARCHITECTURE.md](ARCHITECTURE.md) and [docs/CONTRACTS.md](docs/CONTRACTS.md) first.

- `main` is protected: **no direct pushes** (including admins), no force-pushes/deletions.
- Create a branch, open a **Pull Request**, and merge only after required CI checks pass: Linux `verify` and Windows `windows` (strict/up-to-date branch).
- Every stage/PR must post a report: changes + feature IDs, verification results, contract coverage, benchmark/telemetry (when applicable), Linux-first/Windows-after status, risks/pending.
- Keep `blood check`, `blood test`, `blood lint` clean (zero lint findings), add deterministic tests + contract tests covering all states, never commit secrets, and use `blood-mcp` while developing. Contributions are licensed under MIT.
