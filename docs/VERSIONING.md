# Zazap version and beta release policy

Zazap starts public delivery with **beta 0.1**. The `0.1` line is intentionally sticky:

- **We do not leave `0.1` until the client has been validated with real users.** Validation means real users
  running a linked own account and reporting normal messaging use; passing our own unit/integration tests is
  necessary but not sufficient.
- While in `0.1`, every correction or adjustment gets a new three-digit revision, starting at `001`, then
  `002`, `003`, and so on. Never reuse a revision, skip a number, or publish the same number twice.
- Every version string carries the release date, e.g. **`0.1.001-10-30-2026`**.

## Exact format

```
0.1.<NNN>-<MM>-<DD>-<YYYY>
```

| Part | Rule |
|---|---|
| `0.1.` | Beta line; fixed until the real-user validation exit criteria are met. |
| `<NNN>` | Exactly three decimal digits, zero-padded, starting at `001` (`001`..`999`). Increment by one for every published correction/adjustment, including documentation-only rebuilds if a binary is re-published. |
| `<MM>-<DD>-<YYYY>` | Zero-padded month, day and four-digit year of the build/release date, in month-day-year order. Example: `10-30-2026` is October 30, 2026. |
| Example | `0.1.001-10-30-2026` is beta 0.1, revision 1, built on October 30, 2026. |

The same string is used everywhere: CLI `VERSION` (`apps/zazap/main.blood`), Git tag
`v0.1.013-12-31-2026` (prefix `v` only in the tag), release name and changelog heading.
Because Blood's Windows PE VERSIONINFO requires strict SemVer (leading zeroes in a numeric patch are rejected),
`package.blood` uses the SemVer-normalized numeric patch without leading zeroes (e.g. policy
`0.1.013-12-31-2026` -> package `0.1.13-12-31-2026`); the CLI, tag and public docs keep the canonical
three-digit `0.1.013-...` string. The date is the UTC
calendar date of the release build. Changing code without publishing a binary does not consume a version;
publishing any correction consumes the next `NNN`. (Note: tag `v0.1.011` was created but its release publish failed before any asset was published because the publish job lacked checkout; the corrected release is `0.1.013-12-31-2026`.)

## Exit from 0.1

Leaving `0.1` requires an explicit owner decision after real-user validation and a new documented policy
(for example `0.2.001-...` if minor beta increments are opened, or `1.0.0-...` once stable). No automated
workflow may bump away from `0.1` on its own.

## Current beta

- Version: `0.1.013-12-31-2026`
- Scope: M3 crypto/Noise, M4 Signal/store, M5 transport/pairing/CLI, M6 1:1 messaging/receipts/outbox, M7 groups/sender keys/app-state/history sync, M8 media crypto/validation/upload/download/cache, M9 status/channels/communities/view events, M10 calls signaling/media state/permissions, M11 business profile/catalog/quick replies/labels/orders, M12 desktop UX settings/lock/proxy/i18n/deep-links/diagnostics, M13 security hardening/fuzz/packaging/release checklist, follow-up phases F1-F5 (contacts/chats/secret vault/bug-report+update manifest/settings+profiles), plus the native four-theme UI demo.
- Known limits: real-account QR/pair-code approval requires the owner's phone; classic Signal v3 crypto
  (post-quantum Kyber/SPQR is not in the MVP); live transport smoke requires `ZA_LIVE=1`. See
  [`docs/BETA.md`](BETA.md).
