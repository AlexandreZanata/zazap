# Zazap beta 0.1 release notes (`0.1.013-12-31-2026`)

Beta 0.1 is the first public beta line. Version rules and the sticky-0.1 policy are in
[`docs/VERSIONING.md`](VERSIONING.md).

## What is in this beta

- Native Zazap UI library (`pkg/zazap_ui`) and four-theme demo (`apps/zazap-ui`): classic dark/light and
  minimal light/dark, deterministic Abastevo Dev conversation, Ctrl+K search, filters, drafts, code block
  copy/insert, settings theme persistence, responsive/narrow layout, virtual history. It also has linking,
  media, document preview (PDF, PNG, JPEG, text), calls, status, channels, communities, business and settings
  screens, all over local demonstration data. See `docs/design/zazap/AUDIT.md`.
- Desktop services on Linux (`pkg/platform`, no library): screen readers (checked with Orca), notifications
  that open the conversation, tray, unread counter, system file dialog, links, and lock on sleep or screen lock. Every
  screen exists in 7 languages. Colour emoji and right-to-left text are drawn by the app.
- Voice messages (`pkg/waaudio`): play at 1x, 1.5x and 2x, record, pause, discard and send inside the demonstration.
- Screen lock with a passcode: while locked, nothing outside the window counts or names a conversation. HTTP and
  SOCKS5 proxies, with a password too: one that fails is never replaced by a direct connection.
- `login --live`: links this computer to the owner's account by QR code. Tested against a server and phone
  imitated on this machine; **not yet run against WhatsApp** (see the checklist below).
- `pkg/wartc`: RTP, SRTP, STUN and the jitter buffer for calls, tested offline. No real call yet.
- M3: pure-Blood `wacrypto` (AES-256-CBC/PKCS#7, HMAC/HKDF/encrypt-then-MAC, X25519, XEdDSA) and `wanoise`
  (Noise_XX_25519_AESGCM_SHA256 handshake, transport cipher, 3-byte framing, WA `06 03` header profile).
- M4: pure-Blood `wasignal` (classic Signal v3 X3DH + Double Ratchet, XEdDSA signed prekeys, skipped-key
  bounds, session serialization) and `wastore` (pure-Blood SQLite via bsqlite, v1→v2 migrations, 0600 DB,
  auth/prekeys/sessions/messages/outbox CRUD, atomic auth+prekeys registration).
- M5: `watransport` (mock transport, bounded reconnect backoff, transport contract, live WebSocket/TLS
  adapter via `http.WsConn` + pure-Blood TLS) and `waclient` pairing/login core (deterministic device
  credentials, QR URL, pair code, contract, mock Noise+WABinary pairing with store persistence, status/logout).
- M6: 1:1 text send/receive core (WABinary message/enc envelopes, Waproto message/SignalMessage mapping, XEdDSA prekey bundle verification, Signal session bootstrap/encrypt/decrypt, prekey consumption), delivery/read receipts, outbox retry/backoff, schema v3 wire ids/indexes, Noise-framed mock transport secure wire send/recv, CLI `send --to JID --text TEXT`, `watch --wire-file PATH`, `bench --dir PATH`; tests 77/77 and benchmark `bench/results/zazap_m6_linux.json`.
- M7: groups & sync core — WABinary group metadata node + role-checked membership CRUD (create/edit/announce/add/remove/promote/demote/leave ownership transfer/delete), `wasignal` sender keys (AES-256-CBC/HMAC + XEdDSA, bounded skipped window, serialization), sender-key distribution/group text send/receive with membership checks, waproto `SenderKeyDistributionMessage`/`HistorySyncNotification`/`SyncActionData`+action subset, app-state sync LWW/duplicate/stale/conflict outcomes persisted in schema v4, idempotent history sync batch apply + notification wire; contracts: group 5×9 (45), app-state sync 7×8 (56), history sync 5×7 (35); CLI `bench-group`; benchmark `bench/results/zazap_m7_linux.json`; tests 92/92.
- M8: media core — new pure `pkg/wamedia` (image/video/audio/document limits, MIME/signature/filename/JPEG thumbnail validation, HKDF media keys + AES-256-CBC + 10-byte HMAC, progressive chunk assembler, MediaDescriptor ↔ waproto media messages, transfer 7×10 contract 70 pairs = 16 valid/54 invalid), waproto ImageMessage/VideoMessage/AudioMessage/DocumentMessage subset, wastore schema v5 `media` records, waclient upload prepare (file picker/drop/paste/camera/voice source admission), mock CDN upload/download with pause/retry, bounded LRU cache eviction and media wire messages; CLI `bench-media`; benchmark `bench/results/zazap_m8_linux.json`; tests 100/100.
- M9: social core — status lifecycle/posts/feed/viewers/views/reactions/replies/privacy/expiry/delete + WABinary status node; channels/newsletters metadata/follow/mute/feed/reactions/views + node; communities metadata/roles/subgroups/announcement/edit/leave/delete + node; unified deduplicated view-event log; wastore schema v6; contracts status 6×7=42 (15/27), channel 5×7=35 (13/22), community 4×8=32 (11/21); CLI `bench-social`; benchmark `bench/results/zazap_m9_linux.json`; tests 107/107.
- M10: calls core — new pure `pkg/wacall` (call lifecycle/ permission contracts, media/SDP validation, permission gating, X25519+HKDF call key derivation), wastore schema v7 calls/events/participants, waclient call manager (lifecycle advance/duration/missed/rejected, media mute/video/noise/screen-share controls, group participants up to 32 host-only add, history/favorites/missed, WABinary signaling offer/accept/reject/terminate/screen/media/reaction nodes); contracts call 8×9=72 (18/54), permission 4×4=16 (6/10); CLI `bench-call`; benchmark `bench/results/zazap_m10_linux.json`; tests 113/113.
- M11: business core — pure `pkg/wabiz` validation/order arithmetic/contracts (order 6×6=36 pairs 10/26, product 5×7=35 pairs 10/25); wastore schema v8 profiles/products/quick replies/labels/chat labels/orders/order items; waclient manager for profile/away/verified/WABinary node, catalog lifecycle/caps/share/product node, quick reply CRUD/expand/caps, labels/chat assignment, cart order totals/currency/product validation and order lifecycle; CLI `bench-business`; benchmark `bench/results/zazap_m11_linux.json`; tests 119/119.
- M12: desktop UX core — pure `pkg/wadesk` (settings validate/encode/decode with secret redaction, theme follow-system, 7 locales + auto, zoom/memory clamp, spellcheck, notification/DND/preview decisions, privacy flag, PBKDF2 passcode, proxy validation/redaction, deep links, lock/notification contracts); waclient platform seams (profile dirs, OS single-instance lock, settings persistence, autostart `.desktop` writer/remover, privacy-safe diagnostics) and CLI `diagnose`; contracts lock 4×6=24 (6/18), notification 7×7=49 (10/39); tests 124/124.
- M13: hardening/release — deterministic fuzz/truncation smoke across all exposed wire decoders, secret-hygiene tests, `SECURITY.md`/`docs/SECURITY_AUDIT.md`, packaging/updater/rollback/exit-criteria `docs/RELEASE_CHECKLIST.md`, release asset/size verifier integrated into release workflow with per-OS Blood toolchain cache, final benchmark summary `bench/results/zazap_final_linux.json`; tests 127/127.
- Follow-up F1–F5: contacts/blocklist persistence+search, chat settings/unread/clear/delete/message search, encrypted secret vault (`pkg/wasecure` PBKDF2-HMAC-SHA256 + AES-256-GCM), sanitized crash ring buffer + bug-report JSON + offline update manifest/version comparison, CLI `--profile`, `settings`, `report-bug`, `update-check`; wastore schema v9; tests 132/132.
- CLI `apps/zazap`: `version`, `login --mock [--pair-code]`, `send`, `watch`, `bench`, `bench-group`, `bench-media`, `bench-social`, `bench-call`, `bench-business`, `diagnose`, `report-bug`, `update-check`, `settings`, `status`, `logout`; `--profile NAME`; version `0.1.013-12-31-2026`.

## Verification performed (Linux)

- `blood check` ok; `blood test` **132/132** (including contract matrices: client 7×8, transport 9×12,
  pairing 6×11, retry 5×6, Noise 5×9, Signal 5×9, group 5×9, app-state sync 7×8, history sync 5×7, media transfer 7×10, status 6×7, channel 5×7, community 4×8, call 8×9, permission 4×4, order 6×6, product 5×7, lock 4×6, notification 7×7, UI 6×6 + fuzz/security/secret-vault/follow-up tests); `blood lint` 0 findings.
- Live transport smoke gated by `ZA_LIVE=1` connected to `wss://web.whatsapp.com/ws/chat` over TLS/WebSocket
  with `tls.Unaudited` and closed cleanly.
- Mock QR pairing executed the Noise XX handshake, framed encrypted WABinary `pair-device`/ACK/`pair-success`
  exchange, and persisted credentials atomically; `status`/`logout` verified against the real filesystem DB.

## Owner validation checklist

Zazap validates offline paths without network access: `./zazap --db /tmp/zazap-mock.db login --mock`,
`send --to ... --text ...` (only with an established local session), `bench`, `bench-group`, `status`, `logout`;
`blood check && blood test && blood lint` run the deterministic suites (92/92, 0 lint).

Real-account validation requires the owner's own phone (#9). Nothing below was run by the agent.

**Before starting.** Zazap is an unofficial client. WhatsApp's terms do not allow one, and an account that
uses it can be limited or banned. Use a number you can afford to lose.

1. Build it: `blood build --release zazap.main -o ./zazap`.
2. Run `ZA_LIVE=1 ./zazap --profile conta login --live`. Without `ZA_LIVE=1` the command refuses and exits with 2.
   Run it in a real terminal: when the output goes to a file or another program it refuses, because the code is a secret.
   A QR code appears. The first lasts 60 seconds and the next ones 20.
3. On the phone: WhatsApp > Linked devices > Link a device, and read the code. The phone must show "Zazap"
   or a desktop device in the list. The terminal ends with `login: ready`.
4. Run `./zazap --profile conta status`. It must show your own number as linked.
5. Run step 2 again. It must log in **without** a code: that proves the saved keys.
6. Run `ZA_LIVE=1 ./zazap --profile conta logout --live`. The device must disappear from the phone.

If the answer is "this version is too old", open web.whatsapp.com, find the version in use and repeat with
`--wa-version 2.3000.N`. To go through a proxy, add `--file PATH` with the saved settings, and put its password, if it
has one, in the variable `ZAZAP_PROXY_PASSWORD`. Settings that cannot be used stop the command: it never
connects directly instead. A server that stays silent is given up on after 30 seconds.

What to report: the last line of the terminal and the exit code. **Never** share the QR code, the profile
folder or the database: each one gives access to the account. Linking by phone number (`--pair-code`) exists only in the
local demonstration. Sending and receiving with the real account is the next milestone, so messages stay
on the phone and on the server.

## Known limits / pending live validation

- Linking with the real WhatsApp service needs the owner's phone and was not performed by the agent.
  `login --live` is gated by `ZA_LIVE=1` and never fakes a linked state.
- Pair-code node encryption of the real service is represented by the contract and local deterministic
  path; live pair-code approval is pending owner validation.
- Classic Signal v3 suite only (no Kyber/PQXDh/SPQR); M7 group sender keys use classic AES-256-CBC/HMAC + XEdDSA. M6 messaging, M7 groups/sync, M8 media, M9 social, M10 calls and M11 business are validated end-to-end over deterministic mock transport/wire bytes/CDN + real SQLite/cache files; live account messaging/groups/history/media/status/channels/communities/calls/business come after the owner-phone pairing (#9). Real calls (DTLS, sockets, video, camera and screen sharing), spell checking and payments are not implemented. Drag and drop into the window is not offered by the toolkit: use the attach button or paste a copied file.
- Windows CI runs the same deterministic check/test/lint suite; Windows live/network and performance
  measurements are separate and not claimed here.
