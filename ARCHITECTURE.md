# Zazap Architecture

Status: **closed for MVP** (Phase 0). Changes require an ADR-style note in the commit message and a rules review.

## 1. Goals and non-goals

**Goals**

1. A real WhatsApp Web Multi-Device client in Blood: pairing/login, session persistence, and 1:1 text messages send/receive with receipts.
2. Offline-first validation: every codec, crypto primitive, handshake and state transition is testable deterministically without network or a real phone.
3. Fast, measurable iteration with Blood and `blood-mcp` (check/test/lint/verify loop, exact API lookup, telemetry).
4. Open source (MIT), minimal host capabilities, no secrets in the repository, no code copied from non-license-compatible sources.

**Non-goals (post-MVP)**

Groups, media upload/download, stickers, presence/last-seen, status/stories, calls, newsletters, communities, WhatsApp Business Cloud API, multi-account, TUI, push notifications, Windows/macOS specific UX. Live sending is limited to the owner's own test account and must be opt-in (`ZA_LIVE=1`).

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
| `pkg/waclient` | `[.Clock, .Env, .Fs, .Random]` (+ grants to `watransport`) | Pairing/login state machine, prekey upload, session creation, 1:1 text send/receive, receipts, reconnect, event dispatch | `Client.new(store, transport, cfg)`, `pair_qr()`, `pair_code(phone)`, `send_text(jid, text)`, `next_event()` | `ClientError` |
| `apps/zazap` | `[.Clock, .Env, .Fs, .Net, .Random, .Stdio]` | CLI commands, JSON output mode, redaction, exit codes | `version`, `login`, `status`, `send`, `watch`, `logout` | CLI errors -> exit code |

Dependency direction is strictly downward; no cycles. `waclient` depends on interfaces (`Transport`, `SessionStore`) so unit tests use in-memory doubles.

### 2.2 Protocol scope for the MVP

Wire compatibility must match the current WhatsApp Web Multi-Device protocol as implemented by public open-source clients. Protocol facts are verified against golden vectors captured/derived from independent reference implementations and documented in test fixtures (with source attribution). No reference implementation code is copied unless its license is compatible and attribution is added.

- **Noise**: `Noise_XX_25519_AESGCM_SHA256`, WhatsApp prologue/hello framing and transport frame length prefix. Handshake state is deterministic given injected ephemeral keys.
- **WABinary**: full token dictionary and tag set needed by login/message nodes, including packed nibble token strings and binary/string payloads; strict bounds checks on lengths/counts.
- **Protobuf**: only the schema subset required for MVP flows; unknown fields are skipped safely and preserved only if needed.
- **Signal**: identity keys (Curve25519), signed prekeys (XEdDSA over Curve25519), one-time prekeys, session establishment using prekey bundles, Double Ratchet with bounded skipped message keys, sender-key support deferred to post-MVP groups (interface reserved).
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

## 7. Phase 0 scaffold note

Phase 0 is intentionally a single root package (`package.blood` + `main.blood` + `tests.blood`) so `blood check/test/lint` and the `blood-mcp` integration test work immediately. M1 converts it to the `workspace.blood` layout above without changing the architecture contract.
