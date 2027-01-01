# Zazap

**Zazap** is an open-source WhatsApp Web (Multi-Device) client written in [Blood](https://blood-lang.org) — built as a fast, measurable proving ground for the language and for [`blood-mcp`](https://github.com/AlexandreZanata/blood-mcp).

> Status: **Follow-up phases F1–F5 complete (contacts/blocklist, chat management/search, encrypted secret vault, crash log/update manifest/bug report, CLI settings/profiles); beta 0.1 (`0.1.013-12-31-2026`); real linking by QR code, desktop services, voice messages, screen lock and proxies implemented on Linux; validation with a real account (#9) and the external audit remain pending**. Sticky-0.1 policy: [`docs/VERSIONING.md`](docs/VERSIONING.md); release notes: [`docs/BETA.md`](docs/BETA.md).
> Resource accounting started at **M1** (see [metrics/README.md](metrics/README.md)).

- Architecture (incl. Rust-grade practices & fast deployment): [ARCHITECTURE.md](ARCHITECTURE.md)
- Engineering and safety rules: [RULES.md](RULES.md)
- Full WhatsApp Web feature reconnaissance: [docs/RECON.md](docs/RECON.md)
- Logical contracts & state coverage: [docs/CONTRACTS.md](docs/CONTRACTS.md)
- WhatSie 6.1.1 benchmark baseline: [docs/BENCHMARK.md](docs/BENCHMARK.md)
- Agent/contributor workflow: [AGENTS.md](AGENTS.md)
- Metrics and telemetry: [metrics/README.md](metrics/README.md)
- Beta version policy: [docs/VERSIONING.md](docs/VERSIONING.md) · [docs/BETA.md](docs/BETA.md)
- Performance gaps/optimizations: [docs/PERFORMANCE.md](docs/PERFORMANCE.md)
- Delivery queue / beta exit criteria: [docs/ROADMAP.md](docs/ROADMAP.md) · [docs/RELEASE_CHECKLIST.md](docs/RELEASE_CHECKLIST.md)
- Dependabol (Blood official resource watcher): [docs/DEPENDABOL.md](docs/DEPENDABOL.md)
- Zazap UI design references, tokens and captures: [docs/design/zazap/README.md](docs/design/zazap/README.md)
- For an independent auditor: [docs/EXTERNAL_AUDIT.md](docs/EXTERNAL_AUDIT.md) · Decisions waiting for the owner: [docs/OWNER_REVIEW.md](docs/OWNER_REVIEW.md)
- License: [MIT](LICENSE)

## Why

Blood is a pre-alpha language (currently `0.0.25`–`0.0.28`; CI tracks the latest toolchain, lockfile pinned to `v0.0.28`). Building a real protocol client exposes compiler gaps, ownership/effects ergonomics, crypto/stdlib coverage, and validation speed. Zazap is deliberately layered so every protocol primitive is testable offline, with live WhatsApp traffic isolated behind a flag.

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
  └─ pkg/wamedia      media validation, AES-CBC/HMAC media keys, progressive chunks, descriptors
  └─ pkg/wacall       call lifecycle/permissions contracts, SDP profile, call SRTP keys
  └─ pkg/wartc        call transport, offline: RTP, SRTP, STUN, jitter buffer
  └─ pkg/waaudio      voice messages: Opus and Ogg, speed, recorder
  └─ pkg/waqr         QR codes for the terminal
  └─ pkg/platform     Linux desktop services over local sockets
  └─ pkg/wabiz        business validation, commerce contracts, order arithmetic
  └─ pkg/wadesk       desktop settings/prefs, lock/notification contracts, i18n, proxy, deep links
  └─ pkg/wacrypto     pure-Blood crypto gaps (XEdDSA, AES-CBC + HMAC-SHA256)
```

Core protocol packages have `caps: []` and are fully offline-testable. Only transport/store/app packages receive capabilities. Blood's stdlib already provides X25519, HKDF, SHA-256/512, HMAC, AES-GCM, ChaCha20-Poly1305 and Ed25519; `http` provides WebSocket + TLS and `bsqlite` provides SQLite.

## Milestones

| Phase | Scope | Exit criteria |
|---|---|---|
| **M0** | Repo, architecture, rules, MCP attach, compilable scaffold | Docs committed; `blood_verify` green; Zazap MCP validation passing (this phase is not counted) |
| **M1** | Workspace split + `wabinary` node codec | **Done (v0.2.0):** workspace `apps/zazap` + `pkg/wabinary` + `pkg/waclient`; codec with token tables, packed nibbles/hex, JID tags, strict limits; golden vectors + round-trip/malformed contract tests (17/17, 0 lint) |
| **M2** | `waproto` wire subset + schemas | **Done (v0.3.0):** varint/zigzag/fixed32/64/length-delimited wire, strict errors (8 `WireErrorKind`), unknown-field skipping; typed subset for `ClientPayload`/`UserAgent`/`MessageKey`/`Message`/`ExtendedTextMessage`/`PreKeySignalMessage`/prekey records; golden + round-trip + contract tests (workspace 28/28, 0 lint) |
| **M3** | `wacrypto` gaps + `wanoise` | **Done:** pure-Blood AES-256-CBC/PKCS#7 + encrypt-then-MAC/HKDF + XEdDSA (spec + deployed vectors) and Noise_XX_25519_AESGCM_SHA256 handshake/transport/framing with cacophony + WA-header vectors; 5-phase/9-event contract 45/45 pairs; tests 58/58, 0 lint |
| **M4** | `wasignal` + `wastore` | **Done:** pure-Blood classic X3DH/Double Ratchet (libsignal chain vectors, independent X3DH vector, out-of-order/skipped keys/tamper atomicity, session serialization) + bsqlite store (v0->v2 migrations, 0600 file, atomic auth+prekeys, CRUD, newer/corrupt refusal); 5x9 session contract (45 pairs); tests 64/64, 0 lint |
| **M5** | `watransport` + pairing/login + CLI `login`/`status` | **Done:** mock transport 9×12 contract (108 pairs), bounded reconnect backoff, live WebSocket/TLS transport smoke gated by `ZA_LIVE=1`; deterministic QR/pair-code credentials + Noise+WABinary mock pairing + atomic SQLite persistence; CLI `login --mock [--pair-code]`, `status`, `logout`; live owner-phone approval pending; tests 72/72, 0 lint |
| **M6** | 1:1 text send/receive, receipts, `watch`, reconnect | **Done:** public waproto message/SignalMessage/PreKeySignalMessage wire mapping; waclient `establish_session`/`send_text`/`receive_wire` over WABinary/Noise-ready envelopes + Signal sessions with XEdDSA bundle verification; prekey bootstrap, normal messages, delivery/read receipts and outbox ack; bounded retry contract (5×6 = 30 pairs, 14 valid/16 invalid); schema v3 wire_ids/indexes; tamper atomicity; CLI `send`/`watch`/`bench`; benchmark in `bench/results/zazap_m6_linux.json`; tests 77/77, 0 lint |
| **M7** | Groups & sync | **Done (local protocol/store core):** public waproto sender-key distribution, `HistorySyncNotification`, `SyncActionData`/`SyncActionValue` subset; wasignal sender keys (AES-256-CBC/HMAC + XEdDSA, skipped-key window, serialization); wastore schema v4 (groups/members/sender_keys/app_state/chats/history_sync); waclient group metadata wire/CRUD, role enforcement, leave/delete, sender-key distribution/group text, app-state LWW/duplicate/conflict/history-sync idempotence; group 5×9 contract (45 pairs, 15 valid/30 invalid), app-state sync 7×8 contract (56 pairs, 17/39), history sync 5×7 contract (35 pairs, 11/24); CLI `bench-group`; benchmark in `bench/results/zazap_m7_linux.json`; tests 92/92, 0 lint |
| **M8** | Media | **Done (local core):** new pure `pkg/wamedia` (limits, MIME/signature/filename/thumbnail validation, media-key HKDF + AES-256-CBC/HMAC encryption, progressive chunk assembler, MediaDescriptor ↔ waproto Image/Video/Audio/Document messages, transfer contract); waproto media message subset; wastore schema v5 `media` records/status/history; waclient media manager (`prepare_media_upload` for file/drop/paste/camera sources, mock CDN `upload_media` failure/retry, `enqueue_media_download`, chunked `download_media` pause/retry/cache, `load_downloaded_media`, LRU `enforce_media_cache_bounds`, `media_wire_message`); transfer 7×10 contract (70 pairs, 16 valid/54 invalid); CLI `bench-media`; benchmark in `bench/results/zazap_m8_linux.json`; tests 100/100, 0 lint |
| **M9** | Status / Channels / Communities | **Done (local core):** status posts (text/image/video metadata) with TTL/audience/mute/kept/delete, feed/viewers/views/reactions/replies, WABinary status node; channels/newsletters metadata/follow/unfollow/mute, updates feed/delete, reactions/views, WABinary channel node; communities metadata/roles/subgroups/announcement group/edit/leave/delete, WABinary community node; unified deduplicated view-event log; schema v6 tables/CRUD/wipe; contracts status 6×7 (42 pairs, 15/27), channel 5×7 (35 pairs, 13/22), community 4×8 (32 pairs, 11/21); CLI `bench-social`; benchmark `bench/results/zazap_m9_linux.json`; tests 107/107, 0 lint |
| **M10** | Calls | **Done (local core):** new pure `pkg/wacall` (call lifecycle 8×9 contract 72 pairs 18/54, permission 4×4 contract 16 pairs 6/10, call kind/media validation, canonical SDP profile, X25519+HKDF call SRTP key derivation, permission gating); wastore schema v7 calls/call_events/call_participants; waclient calls manager (start outgoing/incoming, lifecycle advance with duration/ended timestamps, media controls mute/video/noise/screen share gated by kind+video+screen permission, group participants host-only max 32, missed calls/favorites/history/events, WABinary call signaling node with SDP/pubkey/type); CLI `bench-call`; benchmark `bench/results/zazap_m10_linux.json`; tests 113/113, 0 lint |
| **M11** | Business | **Done (local core):** new pure `pkg/wabiz` (order 6×6 contract 36 pairs 10/26, product 5×7 contract 35 pairs 10/25, profile/product/quick reply/label validation, safe cart arithmetic/overflow checks, price formatting, product share text); wastore schema v8 business_profiles/products/quick_replies/labels/chat_labels/orders/order_items; waclient business manager (profile/away/verified + WABinary node, catalog draft→published/out-of-stock/hidden/archived lifecycle + share/product node, quick reply CRUD/caps/expand, label CRUD/caps/chat assignment, cart order creation from published same-currency products, order lifecycle placed/confirmed/completed/cancelled); CLI `bench-business`; benchmark `bench/results/zazap_m11_linux.json`; tests 119/119, 0 lint |
| **M12** | Desktop UX / WhatSie parity | **Done (local core/platform seams):** new pure `pkg/wadesk` (lock 4×6 contract 24 pairs 6/18, notification 7×7 contract 49 pairs 10/39, validated desktop settings/prefs codec, follow-system theme, 7 locales + auto, zoom/memory clamp, notification/DND/preview decisions, PBKDF2-SHA256 passcode hash/verify, proxy validation/redaction, deep-link routing, spellcheck language validation); waclient desktop seams (profile path validation, OS single-instance file lock, settings atomic persistence, autostart `.desktop` entry write/remove, privacy-safe diagnostics JSON); CLI `diagnose`; tests 124/124, 0 lint; native tray/OS notification portal/UI panel wiring remains documented platform gap |
| **M13** | Hardening, packaging and release | **Done (local hardening/release prep):** deterministic PRNG fuzz/truncation smoke for wabinary/proto/signal/media/call/desktop decoders, secret-hygiene tests, `SECURITY.md` + `docs/SECURITY_AUDIT.md`, `docs/RELEASE_CHECKLIST.md` (packaging <20 MiB, updater/rollback, beta exit criteria), `scripts/verify_release_assets.py`, release workflow toolchain cache + asset/size verification, `bench/final_summary.py` + `bench/results/zazap_final_linux.json`; tests 127/127, 0 lint; beta 0.1 exit NOT met (live #9 + external audit pending) |
| **F1–F5** | Follow-up phases | **Done (local):** F1 contacts/blocklist CRUD+search; F2 chat pin/archive/mute/favorite, unread, clear/delete, message search across chats; F3 `pkg/wasecure` PBKDF2-HMAC-SHA256+AES-256-GCM encrypted secret vault + file helpers; F4 sanitized crash ring buffer, bug-report JSON, offline update-manifest/version compare; F5 CLI `--profile`, `settings --file [--set]`, `report-bug`, `update-check`; schema v9; tests 132/132, 0 lint |

The full feature catalog (WhatsApp Web + WhatSie desktop shell) is tracked in [docs/RECON.md](docs/RECON.md); nothing is dropped, features are implemented incrementally with `todo → verify → done` status.

## Native UI library and demo (implemented, local demo)

`pkg/zazap_ui` is a pure (`caps: []`) presentation/state library; `apps/zazap-ui` is its native window adapter over Blood's first-party `pkg/ui` (`ui`, `ui.app`, `ui.tokens`). It does not touch protocol, authentication or internet code, and all content is deterministic local demo data. The only sockets it opens are local: the desktop's buses and the sound server.

- Four themes by color role: `classic-dark` (default), `classic-light`, `minimal-light`, `minimal-dark`; switch in **Configurações → Aparência** (persisted via filesystem; `--ephemeral` disables persistence for captures/tests).
- Reference fidelity: 793×496 logical pt at 2× = 1586×992 px; rail 40, sidebar 206, header 44 pt, contact rows 42 pt, avatars 32 pt, composer 35 pt with 10/12 pt insets. Minimal themes are neutral except person avatars, sender name in bubbles and code syntax/TS badge; no wallpaper is allocated.
- Behavior: Ctrl+K search, filters Todas/Não lidas/Favoritas/Grupos, conversation switching, Up/Down keyboard selection while searching, per-conversation drafts, code-block insertion button, copy of exact code without metadata (label “Copiado” only after clipboard success, “Falha ao copiar” on failure), Enter local send, Shift+Enter newline, Esc closes active layer, narrow window list/chat adaptation, wheel-scrolled virtualized history, long code horizontal wheel scroll, no-results state.
- Deterministic demo “Abastevo Dev” with 9 contacts, 5 messages/timestamps and the exact `autonomia` TypeScript block; see `pkg/zazap_ui/data.blood`.
- Screens: linking (QR, phone code, expired, failed), media and file messages with transfer states, **document preview** (PDF, PNG, JPEG and text, with pages, zoom and save a copy), calls and call history, status, channels, communities, archived, starred, business catalogue and order, and six settings pages (appearance and follow-system, language and zoom, notifications, privacy, network, devices). All of it is local demonstration data.
- Desktop on Linux: screen readers, notifications that open the conversation, tray, unread counter, system file dialogs, links, lock with a passcode (also when the computer locks or sleeps), voice messages with 1x, 1.5x and 2x, recording, colour emoji and right-to-left text. Dragging a file into the window is not offered by the toolkit; paste a copied file instead.
- Icons: 94 SVG sources in [`docs/design/zazap/icons/`](docs/design/zazap/icons/README.md), compiled to native canvas paths by `scripts/gen_zazap_icons.py`; nothing is parsed at run time.
- Visual audit, before/after measurements and open differences: [docs/design/zazap/AUDIT.md](docs/design/zazap/AUDIT.md). Screen readers work on Linux (checked with Orca), and every screen exists in 7 languages.
- Design references preserved byte-for-byte under `docs/design/zazap/references/`; app-produced captures under `docs/design/zazap/captures/` (never used as assets).

### Commands

```sh
# Linux real window (needs wgpu-native v29 headers/lib, Clang 19+; local build wrapper sets UI_LINUX_HAS_WGPU=1)
BLOOD_CC=/tmp/opencode/wgpu-cc blood build --release zazap_ui_app.main -o /tmp/opencode/zazap-ui-demo
/tmp/opencode/zazap-ui-demo --theme classic-dark --ephemeral
# Themes: classic-dark | classic-light | minimal-light | minimal-dark

# Open any screen directly, or a local file in the preview
/tmp/opencode/zazap-ui-demo --ephemeral --state section:calls
/tmp/opencode/zazap-ui-demo --ephemeral --open-document /path/to/file.pdf

# Reproducible captures (themes, responsive sizes and every screen), then measure them against the references
python3 bench/capture_zazap_ui.py --binary /tmp/opencode/zazap-ui-demo --out docs/design/zazap/captures
python3 bench/compare_zazap_ui.py   # needs Pillow and NumPy; developer tool only

# Synthetic 10k-chat / 100k-message benchmark (3 runs, 30 s idle, raw JSON in bench/results/)
python3 bench/zazap_ui_bench.py --binary /tmp/opencode/zazap-ui-demo --out bench/results/zazap_ui_linux.json --runs 3 --duration 30 --probes 3

# Real desktop checks, each in a private session: nothing appears or sounds on the desktop in use
scripts/check_desktop.sh /tmp/opencode/zazap-ui-demo
scripts/check_sound.sh /tmp/opencode/zazap-ui-demo
scripts/private_session.sh /tmp/opencode/zazap-ui-demo --ephemeral -- /usr/bin/python3 scripts/check_screen_reader.py
scripts/private_session.sh /tmp/opencode/zazap-ui-demo --ephemeral -- /usr/bin/python3 scripts/check_orca.py

# Linking and proxies against local servers; no contact with WhatsApp
python3 scripts/check_link.py
python3 scripts/check_proxy.py

# Deterministic checks
blood check && blood test && blood lint
```

`/tmp/opencode/wgpu-cc` is a local Clang wrapper (`clang-19 -DUI_LINUX_HAS_WGPU=1`); on a machine where `pkg/ui` finds wgpu-native headers by default, plain `blood build --release zazap_ui_app.main` works. Headless `--screenshot PATH` uses `Runner.open_headless(Retina2x)`; `--startup-probe PATH` writes first-frame timing JSON; `--bench PATH` writes the synthetic benchmark JSON. CI runs check/test/lint on Linux and Windows; real-window measurements below were taken on Linux only.

### Feature progress mapping (local demo vs integrated)

| Feature ID | Local UI demo status | Integrated protocol/client status |
|---|---|---|
| CHAT-01 | Chat list, ordering, previews, times, unread, pin — implemented with demo data | Pending M6 mailbox |
| CHAT-02 | Open/switch 1:1/group conversations — implemented with demo data | Pending M6/M7 |
| CHAT-13 | Filters Todas/Não lidas/Favoritas/Grupos — implemented | Communities/pending M7 |
| MSG-05 | Code block render, copy, composer insert; long text wraps/scrolls — implemented | Real message payloads pending M6 |
| SEARCH-01 | Ctrl+K search over chats/contacts/messages, no-results, stale generation cancellation — implemented | Live search indexing pending M6 |
| SEARCH-05 | Ctrl+K, next/prev chat arrows, Esc — implemented subset | Full shortcut matrix pending M12 |
| UX-05 | Four themes, follow-system (COSMIC, GTK and KDE files, checked every 5 s) and persistence — implemented | Toolkit has no theme-change signal on Linux |
| UX-06 | Responsive wide/narrow, interface zoom 50–200% with redrawn text, 100/125/150% scale validation, HiDPI 2× render — implemented | Windows not tested |
| UX-10 | Document and image preview with pages, zoom and save a copy — implemented for cached files | Live downloads pending #9 |
| UX-13 | Keyboard navigation, focus, names and contrast audited in 50 states per theme; screen readers on Linux, checked with Orca — implemented | Windows not tested |
| UX-14 | Every screen in 7 languages, right-to-left text with joined letters — implemented | Translations not reviewed by native speakers |
| UX-02/03/04 | Notifications, tray and unread counter — implemented on Linux | Live messages pending #9 |
| MEDIA-06/07 | Voice messages: record, play, speed — implemented on Linux | Sending to a real contact pending #9 |
| AUTH-12 | Screen lock with a passcode — implemented on Linux | Protects the screen; the database is not encrypted |

### Tests and contracts

- Workspace tests: **349/349** (87 pure UI + 49 native adapter + 213 others), 0 lint findings. Per package: [docs/CONTRACTS.md](docs/CONTRACTS.md) section 20.
- UI contract: [docs/CONTRACTS.md](docs/CONTRACTS.md) §5 (shell 36 pairs, document preview 42 pairs and linking 63 pairs, each against an independent oracle; theme contrast/neutrality; syntax cache; virtual index; data; copy/persistence; responsive scales).
- Visual validation: 64 captures in `docs/design/zazap/captures/` (four at reference size, 11 responsive, 49 screens), measured against the references; long text, no results, copy failure and theme change while typing covered by adapter tests.
- Benchmark details/targets vs results: [docs/BENCHMARK.md](docs/BENCHMARK.md) §7 and raw JSON [`bench/results/zazap_ui_linux.json`](bench/results/zazap_ui_linux.json). Headless synthetic core costs are separated from the real-window renderer (`wgpu-native`) cost.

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

Workspace layout: `workspace.blood` members `apps/zazap`, `apps/zazap-ui`, `pkg/wabinary`, `pkg/waproto`, `pkg/waclient`, `pkg/wacrypto`, `pkg/wanoise`, `pkg/wasignal`, `pkg/wastore`, `pkg/watransport`, `pkg/wamedia`, `pkg/wacall`, `pkg/wabiz`, `pkg/wadesk`, `pkg/wasecure`, `pkg/waaudio`, `pkg/waqr`, `pkg/wartc`, `pkg/platform`, `pkg/zazap_ui`. CLI: `blood build --release zazap.main -o ./zazap`; `./zazap version`, `./zazap login --mock`, `./zazap status`, `./zazap send --to JID --text TEXT`, `./zazap watch --wire-file PATH`, `./zazap bench-group --dir PATH`, `./zazap bench-media --dir PATH`, `./zazap bench-social --dir PATH`, `./zazap bench-call --dir PATH`, `./zazap bench-business --dir PATH`, `./zazap diagnose`, `./zazap report-bug [--crash-log PATH]`, `./zazap update-check --manifest PATH`, `./zazap settings --file PATH [--set KEY=VALUE]`, `./zazap --profile NAME ...`, `./zazap logout`. UI demo build: see the UI section above. WABinary token tables and WAProto field numbers/schema subset derive from MIT-licensed protococktail/Baileys data; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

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
