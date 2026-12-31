# Zazap beta 0.1 release notes (`0.1.003-12-31-2026`)

Beta 0.1 is the first public beta line. Version rules and the sticky-0.1 policy are in
[`docs/VERSIONING.md`](VERSIONING.md).

## What is in this beta

- Native Zazap UI library (`pkg/zazap_ui`) and four-theme demo (`apps/zazap-ui`): classic dark/light and
  minimal light/dark, deterministic Abastevo Dev conversation, Ctrl+K search, filters, drafts, code block
  copy/insert, settings theme persistence, responsive/narrow layout, virtual history.
- M3: pure-Blood `wacrypto` (AES-256-CBC/PKCS#7, HMAC/HKDF/encrypt-then-MAC, X25519, XEdDSA) and `wanoise`
  (Noise_XX_25519_AESGCM_SHA256 handshake, transport cipher, 3-byte framing, WA `06 03` header profile).
- M4: pure-Blood `wasignal` (classic Signal v3 X3DH + Double Ratchet, XEdDSA signed prekeys, skipped-key
  bounds, session serialization) and `wastore` (pure-Blood SQLite via bsqlite, v1→v2 migrations, 0600 DB,
  auth/prekeys/sessions/messages/outbox CRUD, atomic auth+prekeys registration).
- M5: `watransport` (mock transport, bounded reconnect backoff, transport contract, live WebSocket/TLS
  adapter via `http.WsConn` + pure-Blood TLS) and `waclient` pairing/login core (deterministic device
  credentials, QR URL, pair code, contract, mock Noise+WABinary pairing with store persistence, status/logout).
- M6: 1:1 text send/receive core (WABinary message/enc envelopes, Waproto message/SignalMessage mapping, XEdDSA prekey bundle verification, Signal session bootstrap/encrypt/decrypt, prekey consumption), delivery/read receipts, outbox retry/backoff, schema v3 wire ids/indexes, Noise-framed mock transport secure wire send/recv, CLI `send --to JID --text TEXT`, `watch --wire-file PATH`, `bench --dir PATH`; tests 77/77 and benchmark `bench/results/zazap_m6_linux.json`.
- CLI `apps/zazap`: `version`, `login --mock [--pair-code]`, `send`, `watch`, `bench`, `status`, `logout`; version `0.1.003-12-31-2026`.

## Verification performed (Linux)

- `blood check` ok; `blood test` **77/77** (including contract matrices: client 7×8, transport 9×12,
  pairing 6×11, retry 5×6, Noise 5×9, Signal 5×9, UI 6×6); `blood lint` 0 findings.
- Live transport smoke gated by `ZA_LIVE=1` connected to `wss://web.whatsapp.com/ws/chat` over TLS/WebSocket
  with `tls.Unaudited` and closed cleanly.
- Mock QR pairing executed the Noise XX handshake, framed encrypted WABinary `pair-device`/ACK/`pair-success`
  exchange, and persisted credentials atomically; `status`/`logout` verified against the real filesystem DB.

## Known limits / pending live validation

- Companion QR approval against the real WhatsApp service needs the owner's phone/account and was not
  performed by the agent; `login --live` is gated by `ZA_LIVE=1` and refuses to fake a linked state.
- Pair-code node encryption of the real service is represented by the contract and local deterministic
  path; live pair-code approval is pending owner validation.
- Classic Signal v3 suite only (no Kyber/PQXDh/SPQR); group sender keys remain post-MVP. M6 messaging is validated end-to-end over deterministic mock transport + real SQLite; live account messaging requires the owner-phone pairing follow-up (#9).
- Windows CI runs the same deterministic check/test/lint suite; Windows live/network and performance
  measurements are separate and not claimed here.
