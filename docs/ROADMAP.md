# Zazap delivery queue (beta 0.1 line)

Policy: **stay on `0.1` until validated with real users** (`0.1.NNN-MM-DD-YYYY`; see
[`VERSIONING.md`](VERSIONING.md)). Every phase below lands through a PR with `blood check`, `blood test`,
`blood lint`, deterministic contract coverage, Linux validation first, then Windows CI, plus telemetry and
benchmarks where applicable. Live-network features stay opt-in (`ZA_LIVE=1`, owner's own account) and must
not fake success.

## Immediate beta-0.1 follow-up

- [ ] **M5 live approval gap** (QR exchange implemented and tested against an independent local server on 2027-01-01; only the run with the owner's phone is missing, see `docs/BETA.md`; pair code still local only): complete real companion QR and pair-code approval against WhatsApp with the
  owner's phone (Noise application-message protobuf `waWa6` handshake + server certificate verification +
  pair-device/pair-success protobuf validation); `login --live` must only report linked after real server
  acceptance and atomic credential save.

## Planned phases (queued in order)

- [x] **M6 — 1:1 text send/receive, receipts, watch, reconnect** (local protocol core/CLI/tests/benchmark; live account smoke remains gated by #9): extend waproto with message envelope /
  SignalMessage/PreKeySignalMessage wire mapping; wire `wasignal` sessions and `waclient` to the live
  Noise transport; outbox retry/backoff; inbound dispatch; CLI `send`, `watch`, reconnect policy; offline
  tests + gated live smoke; benchmark + telemetry.
- [x] **M7 — Groups & sync** (local protocol/store core, contracts, benchmark; live account sync remains gated by #9): group metadata, sender keys, group messaging, app-state sync, history sync
  (validated against RECON IDs in README/docs/RECON.md); contracts for group state and sync actions.
- [x] **M8 — Media** (local media core/manager, mock CDN transfer, cache bounds, contract, benchmark; live CDN/account media remains gated by #9): image/audio/video/document download/upload, progressive media, thumbnails,
  download manager, drag-drop/paste, media limits/cache bounds.
- [x] **M9 — Status / Channels / Communities** (local social core/store/contracts/benchmark; live server sync remains gated by #9): status, channels/newsletters, communities, view events.
- [x] **M10 — Calls** (local signaling/lifecycle/media-state/permission core, contracts, benchmark; SRTP, STUN and jitter buffer in `pkg/wartc` tested offline; DTLS, sockets and capture portals pending): voice/video/group calls, signaling, screen sharing, permissions (platform dependent).
- [x] **M11 — Business** (local profile/catalog/quick-reply/label/order core, contracts, benchmark; live business server sync/payments pending #9/external): catalog, business profile, quick replies, labels, commerce features.
- [x] **M12 — Desktop UX / WhatSie parity** (desktop settings/state/platform seams core, contracts, diagnostics; native tray/OS notification/portal/UI panel wiring remains documented platform gap): notifications, tray/unread badge, single-instance/profile lock,
  autostart, follow-system theme, interactive zoom/accessibility, clipboard/drag-drop/file dialogs, URL
  handling, spellcheck, passcode lock, privacy blur, proxy, translations, platform contract Linux/Windows.
- [x] **M13 — Hardening, packaging and release** (local hardening/release prep, fuzz/bounds, asset verifier, docs, final summary; beta exit NOT met — live #9 and external audit pending): security audit, fuzzing/bounds, installer/package size,
  updater/rollback docs, final benchmarks and release integration; exit criteria for leaving beta 0.1.

## Per-phase gates

1. PR to protected `main`, Linux `verify` + Windows `windows` CI green.
2. Deterministic tests + exhaustive state/event contracts for new state machines (`docs/CONTRACTS.md`).
3. Linux real-environment validation first; Windows validated after Linux gate; live tests opt-in
   (`ZA_LIVE=1`, own account) and never simulated as real.
4. Telemetry entry in `metrics/telemetry.jsonl`; raw benchmark JSON in `bench/results/` for performance work.
5. Docs updated (README/ARCHITECTURE/RECON/BENCHMARK/CONTRACTS), beta version incremented per
   `docs/VERSIONING.md` when publishing.

## Follow-up phases after M13 (local)

1. **F1 — Contacts & blocklist:** contact profile CRUD, block/unblock, search.
2. **F2 — Chat management & search:** pin/archive/mute/favorite, unread, clear/delete, message search.
3. **F3 — Secret vault:** PBKDF2-HMAC-SHA256 + AES-256-GCM vault envelope and file helpers.
4. **F4 — Diagnostics/update:** sanitized crash ring buffer, bug-report JSON, offline update manifest/version compare.
5. **F5 — CLI settings/profiles:** `--profile`, `settings --file [--set]`, `report-bug`, `update-check`.

All F1–F5 implemented and validated locally in beta `0.1.013-12-31-2026`; live account validation (#9) remains pending.

## Next milestone: messages with the real account

Linking leaves the device passive. To receive and send, in this order: contact lookup on the server, other
people's keys, one message to several devices, server acknowledgements, retry of messages that fail
to open, and only then the active mode. Starting with the active mode would take messages from the server that
this client cannot keep yet.
