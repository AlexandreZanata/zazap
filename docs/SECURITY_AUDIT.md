# Zazap security audit and hardening (M13)

Date: 2026-12-31. Scope: repository as of M13 (beta 0.1 line). This is an
internal engineering audit of our own code, not an independent third-party
penetration test or cryptographic certification.

## Assets and trust boundaries

| Asset | Boundary / protection |
|---|---|
| Device identity/signed prekey/one-time prekeys/sessions | SQLite store (`wastore`) with 0600 file mode on POSIX, atomic auth+prekeys transaction; one account per file; `logout` erases the rows and then overwrites and removes the file and its journals (a solid-state disk may still keep old copies); never printed or committed |
| Wire frames / protobuf / media / call signaling | Pure decoders with strict bounds; malformed input fails closed with typed errors |
| Signal session / media / sender-key / call secrets | Pure-Blood crypto (`wacrypto`/`wasignal`/`wamedia`/`wacall`); XEdDSA/AES-CBC/HMAC verified against independent vectors |
| Desktop prefs | Validated key=value file; proxy password intentionally excluded; a lock file keeps two programs from using the same account at once, in linking and in `logout` too |
| Passcode lock | PBKDF2-HMAC-SHA256 (≥10,000 iterations, constant-time compare); only hash/salt/output stored by callers via contract |
| Diagnostics / bug report | `diagnose` emits version/platform/schema/linked flags only; no JIDs, paths, keys or message content |
| Live floor | `--live` typed by the person **and** `ZA_LIVE=1`; the server must prove it is WhatsApp's before anything about this device is sent |
| Screen lock | PBKDF2 record in a file with mode 0600, wrong tries counted on disk, damaged record stays locked. Every open window shares the count, and removing the passcode counts too. Locking takes back the notices on screen and hides every count. It protects the screen, it does not encrypt the database |
| Local desktop services | Only Unix sockets of the same user; lengths checked before use; a signal or answer counts only when it comes from the service itself, so another program cannot fake a press, a chosen file or a lock; a message that makes no sense is skipped; sound servers on other machines refused and their cookie never read |
| Microphone | Opens on the person's press, closes on pause, send, discard, lock or leaving the conversation; recordings stay in memory |

## Controls verified in code/tests

- **Bounds and malformed input:** 14 WABinary error kinds, 8 Protobuf wire error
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
| Medium | Live linking (#9) is implemented and tested against an independent local server, but was never run against WhatsApp | Open, needs the owner's phone |
| Medium | TLS is the pure-Blood `tls.Unaudited`; AES in `wacrypto` uses tables, so its timing may depend on secret data on a shared machine | Open, for the external audit |
| Medium | Pure-Blood crypto/protocol implementations have not had an independent external audit or side-channel review | Residual risk documented |
| Low | Call transport has SRTP and STUN but no DTLS or sockets; nothing of a call leaves the computer | Open, documented |
| Medium | SQLite history/at-rest encryption (`NET-09`) and OS keychain secret storage are not implemented; local DB relies on OS file permissions | Open |
| Low | The proxy password is asked for nowhere in the window, because there is no system vault adapter; the command line takes it from the variable `ZAZAP_PROXY_PASSWORD` and never from a file | Open, documented |
| Low | Malformed-input fuzzing is deterministic PRNG-based smoke coverage, not continuous coverage-guided fuzzing | Open |
| Low | Legacy `v0.1.001` tag from failed release attempt remains; use `v0.1.011`+ | Documented in VERSIONING |

No critical/high code-execution or authentication-bypass findings were observed
in the local deterministic review. Live account validation remains required
before leaving beta 0.1.

Updated 2027-01-01 for linking, desktop services, sound, lock and proxy. On that day two reviews of the
new code, made by AI agents separate from the one that wrote it, listed 43 problems. The defects are fixed, most of
them with a test of their own, and the rest are limits written in [`OWNER_REVIEW.md`](OWNER_REVIEW.md). They are not an external audit. The package for an independent
auditor is [`EXTERNAL_AUDIT.md`](EXTERNAL_AUDIT.md).
