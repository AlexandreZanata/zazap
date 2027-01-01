# Zazap Architecture

Status: **closed for MVP** (Phase 0). Changes require an ADR-style note in the commit message and a rules review.

## 1. Goals and non-goals

**Goals**

1. A real WhatsApp Web Multi-Device client in Blood: pairing/login, session persistence, and 1:1 text messages send/receive with receipts.
2. Offline-first validation: every codec, crypto primitive, handshake and state transition is testable deterministically without network or a real phone.
3. Fast, measurable iteration with Blood and `blood-mcp` (check/test/lint/verify loop, exact API lookup, telemetry).
4. Open source (MIT), minimal host capabilities, no secrets in the repository, no code copied from non-license-compatible sources.
5. Beat the installed **WhatSie 6.1.1** (Flatpak/QtWebEngine) baseline in loading speed, peak/steady memory, CPU, process count and install footprint — measured with the same reproducible protocol (`docs/BENCHMARK.md`). Rust-grade engineering and fast deployment are binding architectural concerns (§8–§9).

**Post-MVP (full catalog, built incrementally)**

The complete WhatsApp Web feature inventory (chats, groups, media, status, channels/newsletters, communities, calls, business tools, desktop UX, protocol sync, settings) is catalogued in [`docs/RECON.md`](docs/RECON.md) and scheduled as phases **M7–M13** after the MVP. Nothing from the catalog is silently dropped; items that WhatsApp itself does not support on linked devices are marked `N/A` with the reason. WhatsApp Business Cloud API (different protocol) remains out of scope. Live sending is limited to the owner's own test account and must be opt-in (`ZA_LIVE=1`).

## 2. Layered architecture

```
                  +-------------------------------------+
                  |            apps/zazap               |  CLI: login, status, send, watch, logout
                  +------------------+------------------+
                                     |
                  +------------------v------------------+
                  |            pkg/waclient             |  state machine, pairing/login, send/receive,
                  |                                     |  receipts, retries, event loop
                  +----+----------------+----------+----+
                       |                |          |
          +------------v----+  +--------v------+   |
          |   pkg/wastore   |  | pkg/wasignal  |   |
          |  (bsqlite auth, |  |  sessions,    |   |
          |  keys, msgs)    |  |  ratchet,     |   |
          +-----------------+  |  sender keys  |   |
                               +-------+-------+   |
                                       |           |
                  +--------------------v-----------v----+
                  |            pkg/watransport          |  http.WsConn (TLS + WebSocket), framing,
                  |                                     |  ping/pong, deadlines, reconnect
                  +------------------+------------------+
                                     |
                  +------------------v------------------+
                  |             pkg/wanoise             |  Noise_XX_25519_AESGCM_SHA256 handshake
                  |                                     |  + encrypted transport (3-byte framing)
                  +------------------+------------------+
                                     |
                  +------------------v------------------+
                  |        pkg/wabinary + pkg/waproto   |  node codec + protobuf wire subset
                  +------------------+------------------+
                                     |
                  +------------------v------------------+
                  |             pkg/wacrypto            |  XEdDSA, AES-256-CBC + HMAC-SHA256,
                  |                                     |  HKDF helpers (pure Blood gaps)
                  +------------------+------------------+
                                     |
                  +------------------v------------------+
                  |  std.crypto / std.* / bsqlite / http|  Blood 0.0.25+ stdlib and first-party pkgs
                  +-------------------------------------+
```

Wire order on the socket: WebSocket binary frame -> Noise transport frame (length-prefixed, encrypted) -> WABinary node(s) -> protobuf payload bytes in node content/attrs.

### 2.1 Packages, capabilities and contracts

Every package is a Blood workspace member under `pkg/` (except `apps/zazap`). Protocol core packages (`wabinary`, `waproto`, `wacrypto`, `wanoise`, `wasignal`) declare `caps: []`: no filesystem, network, environment, process, clock or randomness. Randomness and time are injected as explicit values (seeds/keys/nonces) so tests are deterministic.

| Package | Caps | Responsibility | Public surface (planned) | Primary failures |
|---|---|---|---|---|
| `pkg/wabinary` | `[]` | WhatsApp binary node framing: token dictionaries, nibble packing, tags (list/binary/string/int/float/bool), byte/utf8/hex payloads | `Node`, `decode_many(bytes)`, `encode(node)`, `encode_many(nodes)` | `CodecError` |
| `pkg/waproto` | `[]` | Protobuf wire subset (varint, zigzag, fixed32/64, length-delimited) + typed structs for the MVP schema subset (client payload, pairing, prekeys, message envelope, E2E message) | `decode_*` / `encode_*` for MVP types, `WireError` | `ProtoError` |
| `pkg/wacrypto` | `[]` | Pure-Blood implementations of missing primitives: AES-256-CBC + PKCS#7, HMAC-SHA256 encrypt-then-MAC, XEdDSA sign/verify; HKDF wrappers over `std.crypto` | `aes_cbc_encrypt/decrypt`, `hmac_sha256`, `xeddsa_sign/verify`, `hkdf_split` | `CryptoError` |
| `pkg/wanoise` | `[]` | Noise_XX_25519_AESGCM_SHA256 handshake (prologue/WA header as in WhatsApp Web), transport cipher state, 3-byte length framing | `Handshake.new(role, local_static, rng)`, `read_message`, `write_message`, `into_transport()` | `NoiseError` |
| `pkg/wasignal` | `[]` | Signal session setup (identity, signed prekey, prekey bundle), Double Ratchet, skipped-key bounds, sender keys; store interface | `Session`, `encrypt`, `decrypt`, `PreKeyBundle`, `SessionStore` trait, `SenderKey` | `SignalError` |
| `pkg/wastore` | `[.Clock, .Fs, .Stdio]` | SQLite persistence via `bsqlite`: schema migrations, transactions, 0600 file permissions, redacted errors | `Store.open(path)`, auth/prekey/session/message/outbox CRUD, `close` | `StoreError` |
| `pkg/watransport` | `[.Clock, .Net, .Random]` | `http.WsConn` connection to `wss://web.whatsapp.com/ws/chat` (subprotocol `binary`), binary send/recv, ping/pong, deadlines, backoff reconnect; mock transport for tests | `Transport` trait, `WsTransport.connect(url, cfg)`, `MockTransport` | `TransportError` |
| `pkg/waclient` | `[.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]` (what `http` asks for) | Pairing/login state machine, real linking with a QR code (`linking.blood` pure, `live.blood` network), prekey upload, session creation, 1:1 text send/receive, receipts, reconnect, event dispatch | `Client.new(store, transport, cfg)`, `pair_qr()`, `pair_code(phone)`, `send_text(jid, text)`, `next_event()` | `ClientError` |
| `pkg/platform` | `[.Env, .Fs, .Net]` (local sockets of the same user only) | Linux desktop services without a library: D-Bus, screen reader tree (AT-SPI), tray, notifications, file dialogs, links, lock and sleep signals, sound server (PulseAudio protocol). Windows still has no implementation | `Desk`, `desk_*`, `open_bus`, `open_sound`, `atspi_*`, `tray_*` | `BusError` |
| `pkg/waaudio` | `[]` | Opus and Ogg for voice messages, 1x/1.5x/2x speed without changing the pitch, recorder, playing and recording contracts | `new_opus_encoder/decoder`, `play_step`, `record_step` | `.None`/`bool` for damaged data |
| `pkg/waqr` | `[]` | QR codes, level L, versions 1 to 40, drawn for a terminal | `encode`, `QrCode.terminal_text` | `.None` when too long |
| `pkg/wartc` | `[]` | Call transport: RTP, SRTP, STUN checks, path contract, jitter buffer over `waaudio` | `SrtpStream`, `PathCheck`, `VoiceOut`, `VoiceIn` | `RtcFault` |
| `pkg/zazap_ui` | `[]` | Pure Zazap UI library: role-based theme tokens (4 themes), layout metrics, TypeScript syntax spans/cache, deterministic demo data, virtual list/history index, shell/preview/linking transitions, sections, settings, interface strings, PDF/PNG/JPEG/text document reader, preference codec, synthetic dataset | `color`, `layout_for`, `highlight`, `demo_contacts/chats`, `VirtualIndex`, `shell_step`, `apply`, `prefs_encode/decode`, `synthetic_state` | n/a (pure transitions; errors as `ShellError`) |
| `apps/zazap-ui` | `[.Env, .Fs, .Net, .Random, .Stdio]` (FFI via `pkg/ui`; see ADR-1) | Native demo window: platform adapter over `pkg/ui` + `ui.app` + `ui.tokens`; draws all four themes, routes input/focus/clipboard/prefs/media cache, headless captures/benchmark; icons compiled from `docs/design/zazap/icons/*.svg` | `main`, `screen`, `update`, CLI flags (`--theme`, `--state`, `--open-document`, `--cache-dir`, `--screenshot`, `--bench`, `--startup-probe`) | exit codes / reported errors |
| `apps/zazap` | `[.Clock, .Env, .Fs, .Net, .Random, .Stdio]` | CLI/GUI frontend commands, JSON output mode, redaction, exit codes | `version`, `login`, `status`, `send`, `watch`, `logout` | CLI errors -> exit code |

Dependency direction is strictly downward; no cycles. `waclient` depends on interfaces (`Transport`, `SessionStore`) so unit tests use in-memory doubles.

### 2.2 Protocol scope for the MVP

Wire compatibility must match the current WhatsApp Web Multi-Device protocol as implemented by public open-source clients. Protocol facts are verified against golden vectors captured/derived from independent reference implementations and documented in test fixtures (with source attribution). No reference implementation code is copied unless its license is compatible and attribution is added.

- **Noise**: `Noise_XX_25519_AESGCM_SHA256`, WhatsApp prologue/hello framing and transport frame length prefix. Handshake state is deterministic given injected ephemeral keys.
- **WABinary**: full token dictionary and tag set needed by login/message nodes, including packed nibble token strings and binary/string payloads; strict bounds checks on lengths/counts.
- **Protobuf**: only the schema subset required for MVP flows; unknown fields are skipped safely and preserved only if needed.
- **Signal**: identity keys (Curve25519), signed prekeys (XEdDSA over Curve25519), one-time prekeys, session establishment using prekey bundles, Double Ratchet with bounded skipped message keys, classic group sender keys (M7) with bounded skipped window and XEdDSA signatures.
- **Pairing**: linked-device QR flow and pairing-code flow; device credentials persisted atomically; logout clears local auth.
- **Messaging**: 1:1 text messages, outgoing/incoming receipts, basic retry on reconnect. No media, no groups in MVP.

### 2.3 Crypto gaps and spikes

Blood `0.0.25` stdlib provides X25519, HKDF-SHA256/384/512, SHA-256/512, HMAC-SHA256/512, AES-GCM, ChaCha20-Poly1305, Ed25519 and random (`std.crypto` + `std.sys.Random`). Missing for WhatsApp:

1. **AES-256-CBC + PKCS#7** (Signal message payload encryption with HMAC-SHA256). Plan: pure-Blood AES block cipher + CBC mode in `pkg/wacrypto`, verified against NIST AES-CBC vectors and Signal vectors.
2. **XEdDSA** (Curve25519 signatures for signed prekeys). Plan: pure-Blood implementation verified against XEdDSA vectors. This is the highest-risk spike (field/scalar arithmetic).
3. Constant-time comparison: use `std.crypto.ct_eq`; never compare MACs with `==`.

Fallback rule: if a pure-Blood primitive is proven infeasible in its milestone spike, stop and present measured evidence to the owner before considering an FFI exception; do not silently add C dependencies or weaken verification.

## 3. Data flow

### 3.1 Connect + login

1. `watransport` opens TLS WebSocket (`binary` subprotocol, certificate validation on; `allow_insecure` off outside local mock tests).
2. `wanoise` performs `XX` handshake with client static key + prologue; transport keys established.
3. `waclient` sends login capability/info IQs over the Noise transport; WABinary/protobuf encode/decode.
4. If unpaired: QR flow (`pair-device` ref/refresh) or pairing code flow; on success device credentials (JID/LID, registration id, identity key, signed prekey, Noise key, adv secret) are saved atomically in `wastore`.
5. Prekeys are generated and uploaded; identity/prekey bundle stored; client enters `Connected`.

### 3.2 Send 1:1 text

`send_text(jid, text)` -> ensure Signal session (fetch prekey bundle IQ or existing session) -> `wasignal.encrypt` into message envelope protobuf -> WABinary `<message>` node -> Noise encrypt + frame -> WebSocket binary frame -> on ack update `messages`/`outbox`.

Inbound: WebSocket frame -> Noise decrypt -> WABinary decode -> protobuf decode -> receipt/notification/message dispatch -> `wasignal.decrypt` -> persist message -> emit event to CLI (`watch`).

### 3.3 State machine (`waclient`)

States: `Disconnected -> Connecting -> Handshaking -> Authenticating -> Paired/Connected -> Reconnecting -> LoggedOut`. Every transition is a pure function of `(State, Input)` returning `(State, Actions)`; side effects (I/O, store, network) are executed by the driver. This keeps the state machine offline-testable.

Errors are typed enums with explicit `fails`; no panics in protocol code. Frame/field size limits enforced before allocation.

## 4. Storage (SQLite via `bsqlite`)

Database path: `$ZA_DB` or `~/.local/share/zazap/zazap.db`; created with `0600` permissions. WAL mode; foreign keys on; schema version in `meta`.

Planned schema v1:

```sql
meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);

auth(
  id INTEGER PRIMARY KEY CHECK (id = 1),
  jid TEXT, lid TEXT, device_id INTEGER, registration_id INTEGER,
  noise_priv BLOB NOT NULL, noise_pub BLOB NOT NULL,
  identity_priv BLOB NOT NULL, identity_pub BLOB NOT NULL,
  signed_prekey_id INTEGER NOT NULL, signed_prekey_priv BLOB NOT NULL,
  signed_prekey_pub BLOB NOT NULL, signed_prekey_sig BLOB NOT NULL,
  adv_secret BLOB, updated_at INTEGER NOT NULL
);

prekeys(id INTEGER PRIMARY KEY, pub BLOB NOT NULL, priv BLOB NOT NULL, uploaded INTEGER NOT NULL DEFAULT 0);
identities(jid TEXT PRIMARY KEY, identity_key BLOB NOT NULL, updated_at INTEGER NOT NULL);
sessions(jid TEXT PRIMARY KEY, record BLOB NOT NULL, updated_at INTEGER NOT NULL);
sender_keys(group_jid TEXT NOT NULL, sender_jid TEXT NOT NULL, record BLOB NOT NULL,
  updated_at INTEGER NOT NULL, PRIMARY KEY(group_jid, sender_jid));

chats(jid TEXT PRIMARY KEY, name TEXT, last_ts INTEGER, unread INTEGER NOT NULL DEFAULT 0);
messages(id TEXT PRIMARY KEY, chat_jid TEXT NOT NULL, from_me INTEGER NOT NULL,
  ts INTEGER NOT NULL, kind TEXT NOT NULL, body TEXT, status TEXT NOT NULL, raw BLOB,
  UNIQUE(chat_jid, id));
outbox(id INTEGER PRIMARY KEY AUTOINCREMENT, chat_jid TEXT NOT NULL, payload BLOB NOT NULL,
  created_at INTEGER NOT NULL, attempts INTEGER NOT NULL DEFAULT 0);
```

Rules: secrets never appear in logs, error messages, metrics or commits; store errors redact key material; test fixtures use throwaway keys only.

## 5. Testing and validation strategy

1. **Unit + golden vectors** (offline, VM or native): codecs/crypto/handshake/ratchet. Vectors stored as text/JSON fixtures with provenance comments; deterministic keys/seeds.
2. **State-machine tests** with `MockTransport` and in-memory store; no sockets.
3. **Integration via `blood_verify`**: `blood check`, `blood test`, `blood lint` (zero findings) on every change; `blood_show` for signatures/callers.
4. **Cross-repo MCP validation**: `blood-mcp/scripts/validate_zazap.py` runs MCP tools (`blood_info`, `blood_search_symbols`, `blood_guide`, `blood_project_map`, `blood_check`, `blood_verify`, `blood_show`) against this repo. CI runs it in `blood-mcp`.
5. **Live smoke (opt-in)**: `ZA_LIVE=1` and the owner's own test account only; minimal traffic; never required in CI. Tests that require live access are clearly separated and skipped by default.
6. **Performance/measurement**: short benchmarks for codecs/crypto once M3/M4 exist; no speculative optimization before measurements. Telemetry per session in `metrics/telemetry.jsonl` (starts M1).

## 6. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| WhatsApp protocol drift | Live login/messages break | Isolate wire formats behind codecs; keep fixtures/vectors versioned; live smoke opt-in; pin reference revisions in docs |
| XEdDSA / AES-CBC complexity in pure Blood | Schedule/correctness | Dedicated M3 spikes with public vectors; fallback requires owner decision before any FFI |
| Blood pre-alpha changes (`0.0.25`→`0.0.26`) | Breaks build | Pin toolchain in CI; keep modules small; use `blood-mcp` and `blood guide` for exact APIs |
| Secret leakage | Account compromise | `.env`/DB ignored; 0600 perms; redaction; no secrets in telemetry; throwaway test keys |
| Account/ToS risk | Number restriction | Own test number only; minimal live traffic; no bulk/spam/automation; default offline |
| Scope creep | Slow delivery | Milestone gates and explicit non-goals; vertical slices only |
| License contamination | Legal | Only implementation from scratch; reference behavior from public docs/vectors; record provenance; MIT-compatible sources only |

## 7. Workspace status (M1–M2)

M1 migrated the Phase 0 single root package to `workspace.blood` members `apps/zazap` (CLI scaffold, v0.3.0), `pkg/wabinary` (WABinary codec), `pkg/waproto` (protobuf wire + typed MVP schema subset) and `pkg/waclient` (pure `ClientState` contract). `pkg/wabinary` implements token tables (derived from MIT protococktail/Baileys, see `THIRD_PARTY_NOTICES.md`), nibble/hex packing, JID tags (`JID_PAIR`, `AD_JID`, `FB_JID`, `INTEROP_JID`), `LIST_EMPTY/8/16`, `BINARY_8/20/32`, bounds/depth limits and frame prefix (`0x00`; compressed frames were refused at the time and are now read, up to 32 MiB). The internal codec API is package-private until `watransport`/`waclient` consume it (M5), when it becomes `pub` (avoiding unwired exports in the meantime). Tests: 17/17, 0 lint; golden vectors cross-checked against the documented WABinary format (independent Python reference using the public token tables).

M2 adds `pkg/waproto` (`wire.blood`, `schema.blood`): protobuf wire subset (varint ≤10 bytes, zigzag helpers, fixed32/64 little-endian, length-delimited, field-key validation, unknown-field skipping, strict bounds/limits) with 8 `WireErrorKind` variants; typed MVP schemas using public WAProto field numbers (MIT attribution): `MessageKey`, `ExtendedTextMessage`, `Message`, `AppVersion`, `UserAgent`, `DevicePairingRegistrationData`, `ClientPayload`, `PreKeySignalMessage`, `PreKeyRecordStructure`, `SignedPreKeyRecordStructure`, `ConnectReason`, `Platform`. Golden vectors (independent Python reference), round-trips, unknown-field/duplicate-field behavior, boundary values and enum/error contract matrix.

UI slice (pre-M3, prompt-driven): adds pure `pkg/zazap_ui` (`caps: []`) and native demo `apps/zazap-ui` over first-party Blood `pkg/ui` (`ui`, `ui.app`, `ui.tokens`; FFI allowed only in the adapter). `pkg/zazap_ui` owns four role-based themes (default classic dark; minimal themes neutral except person avatars, bubble author and code syntax/TS badge), reference layout metrics, TypeScript highlight spans with cache, deterministic Abastevo Dev demo data, shell state contract (6 states × 6 events = 36 pairs, 16 valid), pure interaction state (filters, Ctrl+K search with generation cancellation, drafts, send, code insert/copy, scroll, keyboard selection, settings, prefs), virtual list/history index with anchor preservation, and an on-demand 10k-chat/100k-message synthetic dataset. `apps/zazap-ui` renders through `pkg/ui` with native vector icons/avatars/wallpaper tile, supports all themes, narrow adaptation, settings theme persistence, copy-success gating, screenshots (`--screenshot`), startup probe (`--startup-probe`) and headless benchmark (`--bench`). Reference PNGs live only under `docs/design/zazap/references/` (not embedded/assets); generated captures under `docs/design/zazap/captures/`; protocol code untouched. Workspace total after the UI slice: **49/49 tests, 0 lint** (11 core UI + 10 adapter + prior 28 protocol/CLI).

M3 adds pure `pkg/wacrypto` (`aes.blood`, `hmac.blood`, `xeddsa.blood`; `caps: []`) and `pkg/wanoise` (`noise.blood`, `frame.blood`, `contract.blood`; `caps: []`, depends only on `wacrypto`). `wacrypto` provides pure-Blood AES-256 with CBC/PKCS#7, HMAC-SHA256/HKDF-SHA256/encrypt-then-MAC, RFC 7748 X25519 with low-order rejection and XEdDSA over Curve25519/Ed25519 (spec sign-0 plus deployed libsignal sign-bit convention) verified against NIST/RFC/libsignal/independent-Python vectors. `wanoise` implements `Noise_XX_25519_AESGCM_SHA256` with protocol-name/WA-header hashing, HKDF MixKey, AES-GCM big-endian nonce counters, handshake state contract (5 phases × 9 events = 45 pairs, 12 valid), split transport keys and 3-byte length framing with nonce-atomic tamper failure, cacophony vectors and WhatsApp `WA 06 03` profile. Workspace total after M3: **58/58 tests, 0 lint**.

M4 adds pure `pkg/wasignal` (classic Signal v3 X3DH + Double Ratchet, AES-256-CBC/HMAC-SHA256 envelopes, XEdDSA signed prekeys, skipped-key bounds, atomic tamper failure, deterministic serialization, 5-phase/9-event contract) and `pkg/wastore` (pure-Blood SQLite via `bsqlite`, 0600 file permissions, versioned v1→v2 migrations in atomic transactions, auth/prekey/session/message/outbox CRUD, auth+prekeys atomic registration, redacted errors). Verified with libsignal chain-key vectors, independent Python X3DH vector, Alice/Bob out-of-order ratchet tests, migration/rollback/permission/corrupt tests. Workspace total after M4: **64/64 tests, 0 lint**.

M5 adds `pkg/watransport` (WebSocket/TLS live adapter over first-party `http.WsConn` + pure-Blood `tls.Unaudited`, deterministic `MockTransport`, bounded exponential reconnect `BackoffPolicy`, 9-phase/12-event connection contract with 108 oracle pairs) and `pkg/waclient` pairing/login (6-phase/11-event pairing contract, deterministic credential derivation, QR URL/pair-code generation, mock Noise XX + WABinary pairing end-to-end with atomic `wastore` persistence, status/logout, and CLI `login --mock [--pair-code]`/`status`/`logout`). Live transport smoke is gated by `ZA_LIVE=1` and was validated against `wss://web.whatsapp.com/ws/chat` on Linux; real companion QR/pair-code approval requires the owner's phone and remains an explicit known limit. Beta 0.1 version policy and sticky-0.1 rules are in `docs/VERSIONING.md`. Workspace total after M5: **72/72 tests, 0 lint**.

M6 adds public `waproto` message/SignalMessage/PreKeySignalMessage wire mapping, `wastore` schema v3 (`wire_id` columns + indexes for messages/outbox), and `waclient/messaging.blood`: XEdDSA-verified prekey bundle session bootstrap, WABinary `<message>/<enc type=pkmsg|msg>` envelopes, prekey-first 1:1 text send, inbound decrypt with one-time prekey consumption, delivery/read receipt status updates and outbox ack, bounded outbox retry helpers + 5-state/6-event retry contract (30 pairs), and CLI `send`/`watch`/`bench`. End-to-end tests cover Alice→Bob prekey bootstrap, normal reply, receipts, tamper atomicity, skipped/duplicate behavior inherited from `wasignal`, and outbox retry; benchmark raw data in `bench/results/zazap_m6_linux.json`. Real live-account companion approval remains issue #9; M6 live operations stay gated by `ZA_LIVE=1`. Workspace total after M6: **77/77 tests, 0 lint**.

M7 adds `wasignal/sender_key.blood` (group sender keys), `wastore` schema v4 (groups/members/sender_keys/app_state/chats/history_sync), `waclient/groups.blood` (WABinary group metadata, role-checked membership CRUD, sender-key distribution/group text), `waclient/sync.blood` (app-state mutation LWW/duplicate/conflict through `SyncActionData`, idempotent history sync batches + notification envelope), waproto schemas for group/sync, group/app-state/history contracts (45 + 56 + 35 pairs) and CLI `bench-group`; benchmark raw data in `bench/results/zazap_m7_linux.json`. Live server group/sync operations remain gated by owner pairing (#9). Workspace total after M7: **92/92 tests, 0 lint**.

M8 adds pure `pkg/wamedia` (media limits/validation, media-key HKDF + AES-256-CBC/HMAC, progressive chunk assembler, MediaDescriptor ↔ waproto Image/Video/Audio/Document messages, transfer contract), waproto media message codecs, `wastore` schema v5 media records and `waclient/media.blood` upload/download manager over a deterministic mock CDN/local cache with failure injection, pause/retry, tamper atomicity, LRU byte/entry eviction and drag-drop/paste admission sources. Workspace total after M8: **100/100 tests, 0 lint**; benchmark `bench/results/zazap_m8_linux.json`.

M9 adds status/channels/communities core in `waclient/social.blood` with `wastore` schema v6 tables (statuses/views, channels/updates/reactions, communities/members/subgroups, unified deduplicated view_events), WABinary status/channel/community metadata nodes, three contracts (status 6×7=42, channel 5×7=35, community 4×8=32) and CLI `bench-social`; benchmark raw data in `bench/results/zazap_m9_linux.json`. Workspace total after M9: **107/107 tests, 0 lint**.

M10 adds pure `pkg/wacall` (call lifecycle 8×9 contract, permission 4×4 contract, media/SDP profile, permission gating, X25519+HKDF call keys), wastore schema v7 calls/events/participants and `waclient/calls.blood` manager/signaling nodes/WABinary call signaling; CLI `bench-call` and benchmark `bench/results/zazap_m10_linux.json`. Live WebRTC media/capture and OS permission portal adapter remain pending M12/live account. Workspace total after M10: **113/113 tests, 0 lint**.

M11 adds pure `pkg/wabiz` (order/product contracts, profile/catalog/quick-reply/label validation, cart arithmetic/share text), wastore schema v8 business tables and `waclient/business.blood` manager/WABinary business+product nodes; CLI `bench-business` and benchmark `bench/results/zazap_m11_linux.json`. Live business sync/payments remain external/pending #9. Workspace total after M11: **119/119 tests, 0 lint**.

M12 adds pure `pkg/wadesk` (lock/notification contracts, settings/prefs, theme/i18n, zoom, passcode, proxy, notifications, deep links), waclient desktop seams (profile paths/OS single-instance lock, settings persistence, autostart entry, privacy-safe diagnostics) and CLI `diagnose`; native tray/OS notification/portal/UI wiring remains platform adapter work. Workspace total after M12: **124/124 tests, 0 lint**.

M13 adds deterministic fuzz/truncation and secret-hygiene security tests, `SECURITY.md`, `docs/SECURITY_AUDIT.md`, `docs/RELEASE_CHECKLIST.md`, release asset/size verifier integrated in the release workflow, toolchain caches and final benchmark summary; local release binary ~5.95 MiB. Workspace total after M13: **127/127 tests, 0 lint**; beta 0.1 exit criteria remain unmet pending live #9/account validation and external audit.

Follow-up phases F1–F5 add wastore schema v9 contacts/chat_settings, waclient contacts/chats/search helpers, pure `pkg/wasecure` PBKDF2+AES-GCM vault and file helpers, sanitized crash log/update manifest/bug-report diagnostics, and CLI `--profile`/`settings`/`report-bug`/`update-check`. Workspace total after F1–F5: **132/132 tests, 0 lint**.

## 8. Rust-grade engineering practices in Blood

Blood already provides ownership/borrowing, explicit effects and typed failures; Zazap applies the engineering discipline of high-quality Rust crates on top of it:

1. **Make illegal states unrepresentable.** Model protocol states, frames, content types and client states with dedicated structs/enums and newtypes (no stringly-typed protocol fields). Parse, don't validate: decode bytes once into typed values at boundaries. Use exhaustive `match` and pattern guards; no catch-all that hides new variants.
2. **Ownership and borrowing are design tools.** Parameters borrow by default; mutation is explicit (`mut x`) and moves explicit (`move x`). Prefer borrowed views (`[u8]`, `str`) in parsing/crypto APIs; clone only when ownership must cross a boundary and measure it. No clone ladders: refactor lifetimes/ownership first. `std.mem.take/replace` for state swaps; `defer`/`errdefer` for cleanup.
3. **Errors are part of the API.** Every fallible function declares `fails { ... }` with concrete enums; use `?`/`??`; never panic/`unwrap` in library/protocol paths (only `assert` invariants in tests/preconditions with proof). Malformed input returns typed errors; errors never include key material or message contents. Fail closed.
4. **Small, focused crates/modules with minimal APIs.** One responsibility per package (`wabinary`, `waproto`, ...). Traits only at real boundaries (`Transport`, `SessionStore`), not speculative abstractions; generics only where they remove real duplication. Keep `pub` deliberate and documented; YAGNI.
5. **Safety and determinism.** No `.Net`/`std.Unsafe`/FFI in core packages; least-privilege `caps`; constant-time `ct_eq` for MACs/secrets; explicit bounds/size limits before allocation; deterministic RNG/time injection in protocol code; forbid panics from untrusted bytes; test empty/huge/truncated/malformed inputs.
6. **Performance is measured, never guessed.** Avoid hidden allocations/copies and unnecessary clones; use views/bounded buffers; keep hot paths linear; no premature optimization. Each optimization needs a benchmark or profile before/after; compare against the WhatSie baseline protocol (`docs/BENCHMARK.md`) and keep regression data in `bench/results/`.
7. **Tests and lints are gates.** Unit/vector/round-trip/malformed tests for every protocol change; golden vectors carry provenance; no skipped tests without documented reason. Zero `blood lint` findings acts as the clippy gate; `blood check`/`blood test`/`blood lint` are part of the build contract.
8. **Dependencies and toolchain discipline.** Prefer stdlib/first-party Blood packages; every dependency needs justification, minimal capabilities and lockfile pinning (`package.lock`); CI pins the tested Blood version; semantic versioning, changelog entries and docs for public behavior.

## 9. Fast deployment

1. **Single native binary per OS, zero runtime dependencies.** Zazap ships as a self-contained native binary for **Linux x86_64 and Windows x86_64** (no Flatpak/Electron/Qt/WebEngine/Node runtime). Linux is always the primary validation and usage baseline; Windows is applied and validated after the Linux gate (see §10). Optional dictionaries/assets are separate opt-in files, never required to launch. Release artifacts: `zazap-linux-x86_64`, `zazap-windows-x86_64.exe`, `SHA256SUMS`.
2. **Local loop budgets (to validate from M1):** `blood check` < 5 s, offline `blood test` < 30 s, `blood build --release` < 60 s on the reference machine; the release binary target is **< 20 MiB** (stretch < 10 MiB). Budgets are measured and reported, not assumed.
3. **Reproducible CI/CD with protected `main`.** Every change lands through a PR; required CI checks are Linux `verify` (check/test/lint) and Windows `windows` (check/test/lint). CI runs both jobs in parallel for faster feedback (Linux remains the primary validation gate), cancels stale PR runs via concurrency, caches the Blood toolchain per OS, and skips apt installation when clang/lld are already present. Direct pushes/admin bypass are disabled by branch protection. `release.yml` runs on `v*` tags: installs Clang+Blood, runs check/test/lint on Linux then Windows, builds `blood build --release zazap.main -o zazap` (Linux) and `zazap.exe` (Windows), smokes both, writes SHA-256 `SHA256SUMS`, and publishes artifacts to the GitHub Release.
4. **Fast install and rollback.** Users install by downloading one binary + checksum (`chmod +x`), verify SHA-256, run `zazap`. Every release keeps the previous artifact/tag for rollback. No auto-update daemon in the MVP; update checks are explicit.
5. **Release gate:** zero check diagnostics, all tests passing, zero lint findings, benchmark run (3+ runs) compared with `docs/BENCHMARK.md`, telemetry entry for the session, changelog/version bumped, no secrets in `git status`/artifacts. Missing the gate blocks release.
6. **Runtime minimalism:** no network calls except WhatsApp endpoints (or configured proxy), no telemetry uploads, no background services beyond the client process; startup path avoids disk/network work before the first interactive frame; DB/cache work is lazy and bounded.

## 10. Cross-platform contract: Linux primary, Windows parity

Zazap supports and optimizes for **both Linux and Windows**. Linux is the reference for validation, baseline measurements and daily usage; Windows follows the same contracts after the Linux gate passes.

1. **Validation order is fixed.** Linux is implemented/measured/validated first for every change; Windows CI (`windows` job) runs the same check/test/lint/contract suite after Linux is green. A feature is marked done only when both platforms pass, unless an owner-approved exception is recorded in `docs/CONTRACTS.md`/`docs/RECON.md`. Windows performance is measured with the same protocol in `docs/BENCHMARK.md` against the WhatSie Windows build and reported separately.
2. **OS-independent core.** Protocol/crypto/codec/state-machine packages (`wabinary`, `waproto`, `wacrypto`, `wanoise`, `wasignal`, contract modules) stay `caps: []` with no OS branches, so the same code and tests run on both platforms.
3. **One platform contract, two native implementations.** `pkg/platform` defines a shared logical contract; OS-specific work is isolated in Linux and Windows implementations behind it:
   - App data/config/database paths and directory creation
   - Atomic file writes and file permissions (POSIX 0600 / Windows ACLs)
   - Single-instance lock and IPC/deep-link forwarding
   - Autostart registration, tray icon/notifications, dock unread badge
   - Clipboard/drag-drop, file dialogs, OS "open with" handlers
   - `whatsapp:`/`wa.me` URL handling and secure secret storage
   - Microphone/camera/location permission prompts, proxy config, sleep/resume reconnect
4. **Shared contract tests run on both OS.** Platform tests assert the same logical outcomes on Linux and Windows (success/denied/unsupported/io-error taxonomy); OS-specific test setup is isolated in the platform layer. Contract modules and tests are listed in `docs/CONTRACTS.md`.
5. **Native optimization per OS.** Linux uses Linux-native mechanisms and avoids extra runtimes; Windows uses Win32/Windows-native mechanisms (no compatibility layer or WebEngine). Both share the same startup/memory/CPU/install budgets, with Linux the reference baseline and Windows validated after the Linux gate.

## 11. Logical contracts covering all states

Every state machine/enum with transitions is specified and tested as a logical contract (`docs/CONTRACTS.md`), with exhaustive coverage of the full `state × event` Cartesian product, an independent oracle table in tests, reachability of all states, terminal-state/reset invariants, forbidden-edge invariants and persistence round-trips. The first contract is the client lifecycle in `client_state.blood` + `client_state_tests.blood` (7 states × 8 events = 56 pairs; 15 valid, 41 invalid). No module/milestone is merged without its contract tests green on Linux and Windows.

## 12. Decisions after the MVP

### ADR-1: the desktop app may use local sockets, and random numbers for the passcode

*Date: 2026-12-31. Decided by the owner.*

`pkg/ui` 0.0.28 offers no accessibility bus, notifications, tray, file dialogs or sound on Linux. All of
them are reached through two sockets that belong to the person's own session. The owner allowed
`apps/zazap-ui` to gain `.Net`, `.Clock` and `.Random` for that.

- `.Net` is used by `pkg/platform` to open Unix sockets of the same user, and nothing else. The desktop
  app contains no code that reaches the internet.
- `.Random` makes the salt of the lock passcode.
- `.Clock` was allowed and turned out not to be needed, so it was not added.
- Protocol packages keep `caps: []`. There is no FFI, process launch or new outside dependency.

Alternatives refused: calling `libdbus` or `libpulse` (FFI), starting helper programs (`.Process`), and
waiting for a toolkit release (no date).

### ADR-2: Opus written in Blood

*Date: 2026-12-31.*

WhatsApp voice messages are Opus. Linking libopus would be a native dependency. `pkg/waaudio` decodes
everything a voice message uses and encodes with the music layer (CELT) only. The constant tables come
from the public xiph/opus 1.5.2 source (BSD, see `THIRD_PARTY_NOTICES.md`).

### ADR-3: real linking without receiving

*Date: 2027-01-01.*

`zazap login --live` links a device with a QR code, hands over its one-time keys and leaves, and does nothing
else with the account. `waclient` and the CLI name `http` and `tls` directly, packages already in the lockfile. Sending
and receiving live messages needs contact lookup, remote keys and server acknowledgements, and is the
next milestone. Until then the device stays passive, so no message is taken from the server and lost.

### ADR-4: call transport stays offline for now

*Date: 2027-01-01.*

`pkg/wartc` holds the public standards every call needs. Blood has no DTLS, and WhatsApp's own way of
carrying calls is not documented. No socket is opened and the call screen remains a demonstration.

### Workspace after this stage

20 packages, **349/349 tests, 0 lint**, Linux only. The checks that need more than a unit test are
scripts, each in a private session: `check_desktop.sh`, `check_sound.sh`, `check_screen_reader.py`,
`check_orca.py`, `check_proxy.py` and `check_link.py`.
