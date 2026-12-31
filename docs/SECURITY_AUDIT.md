# Zazap security audit and hardening (M13)

Date: 2026-12-31. Scope: repository as of M13 (beta 0.1 line). This is an
internal engineering audit of our own code, not an independent third-party
penetration test or cryptographic certification.

## Assets and trust boundaries

| Asset | Boundary / protection |
|---|---|
| Device identity/signed prekey/one-time prekeys/sessions | SQLite store (`wastore`) with 0600 file mode on POSIX, atomic auth+prekeys transaction, wipe on logout; never printed or committed |
| Wire frames / protobuf / media / call signaling | Pure decoders with strict bounds; malformed input fails closed with typed errors |
| Signal session / media / sender-key / call secrets | Pure-Blood crypto (`wacrypto`/`wasignal`/`wamedia`/`wacall`); XEdDSA/AES-CBC/HMAC verified against independent vectors |
| Desktop prefs | Validated key=value file; proxy password intentionally excluded; profile lock prevents concurrent writers |
| Passcode lock | PBKDF2-HMAC-SHA256 (≥10,000 iterations, constant-time compare); only hash/salt/output stored by callers via contract |
| Diagnostics / bug report | `diagnose` emits version/platform/schema/linked flags only; no JIDs, paths, keys or message content |
| Live floor | Network/account operations gated by `ZA_LIVE=1`; live pairing #9 not implemented/faked |

## Controls verified in code/tests

- **Bounds and malformed input:** 13 WABinary error kinds, 8 Protobuf wire error
  kinds, Signal/Noise/media/call/business/desktop validation bounds; deterministic
  fuzz/bounds tests feed random and truncated bytes into every exposed wire
  decoder and assert only typed errors/no crashes.
- **Atomic failure:** Signal Double Ratchet/session, sender-key receiver,
  media MAC/hash verification and Noise transport leave state unchanged on
  authentication/decryption failure.
- **Secret handling:** error types carry kinds only; diagnostics omit content and
  identifiers; desktop prefs encode never persists proxy password; online JIDs
  are absent from diagnostics; store errors redact key material.
- **Key hygiene:** X25519 low-order rejection; XEdDSA canonical/small-order
  rejection; PBKDF2 minimum iterations; media key HKDF domain separation.
- **Dependencies:** pure-Blood stdlib plus pinned Blood packages (`bsqlite`,
  `http`/`tls` for transport grants); lockfile pinned; Dependabol monitors
  official Blood releases/tags/installer checksum.
- **Supply chain / release:** signed-checksum `SHA256SUMS` generated in CI,
  asset verification script checks hashes and <20 MiB binary budget; rollback
  via previous GitHub Release tag; no auto-update daemon.

## Findings and residual risks

| Severity | Finding | Status |
|---|---|---|
| Medium | Live companion pairing (#9) not implemented; `login --live` refuses and never fakes linked state | Open, gated |
| Medium | Pure-Blood crypto/protocol implementations have not had an independent external audit or side-channel review | Residual risk documented |
| Medium | Native WebRTC/SRTP media transport, OS capture/permission portal, tray/notification/UI shell adapters are not wired | Open platform gap |
| Medium | SQLite history/at-rest encryption (`NET-09`) and OS keychain secret storage are not implemented; local DB relies on OS file permissions | Open |
| Low | `wadesk` proxy validation/logic tested but actual network proxy transport not wired | Open, documented |
| Low | Malformed-input fuzzing is deterministic PRNG-based smoke coverage, not continuous coverage-guided fuzzing | Open |
| Low | Legacy `v0.1.001` tag from failed release attempt remains; use `v0.1.011`+ | Documented in VERSIONING |

No critical/high code-execution or authentication-bypass findings were observed
in the local deterministic review. Live account validation remains required
before leaving beta 0.1.
