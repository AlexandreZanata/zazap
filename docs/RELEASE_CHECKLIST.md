# Release, packaging, update and rollback checklist

## Artifacts and size budget

- Release workflow runs on `v*` tags: Linux + Windows native binaries built from
  `zazap.main`, `blood check`, `blood test`, `blood lint`, then artifacts named
  `zazap-linux-x86_64`, `zazap-windows-x86_64.exe`, `SHA256SUMS`.
- Binary size budget: **< 20 MiB per binary** (current native CLI binaries are
  ~6 MiB; the UI demo is ~1.9 MiB plus renderer libs). `scripts/verify_release_assets.py`
  verifies required assets, SHA-256 sums and the size budget before publishing.
- No runtime dependency: single native binary per OS; optional user dictionaries
  for spellcheck are separate opt-in files.

## Update check and manual update

1. Compare installed `zazap version` with the latest GitHub Release tag
   (`https://github.com/AlexandreZanata/zazap/releases`).
2. Download the matching OS binary and `SHA256SUMS`; verify with `sha256sum -c`.
3. Stop the old process (single-instance profile lock prevents concurrent
   writes), replace the binary, run `zazap diagnose` and `zazap status`.
4. Beta 0.1 stays on `0.1.NNN-MM-DD-YYYY`; no auto-update daemon is present.

## Rollback

- Keep the previous Release binary and checksum; replacing the current binary
  with the previous one is the supported rollback. Database schema migrations
  are versioned (`wastore`); a rollback across schema versions should restore a
  pre-upgrade database backup (copy the profile DB before upgrading).
- `zazap logout` wipes credentials/sessions/prekeys/social/business/bin tables.

## Final verification commands

```sh
blood check && blood test && blood lint
blood build --release zazap.main -o ./zazap
./zazap version
./zazap --help
./zazap --db /tmp/zazap-final.db login --mock
./zazap --db /tmp/zazap-final.db status
./zazap --db /tmp/zazap-final.db diagnose
./zazap --db /tmp/zazap-final.db logout
python3 scripts/verify_release_assets.py dist   # in release workflow
python3 bench/final_summary.py                  # summarized M6-M11 raw benchmark medians
```

## Beta 0.1 exit criteria (sticky 0.1)

Leaving `0.1` requires an explicit owner decision after must-have checklist:

- [ ] Real owner-phone companion QR/pair-code approval (#9) implemented and validated
- [ ] Live own-account message/file validation (send to self, receive, receipts/watch)
- [ ] Native tray/notification/permission portal/WebRTC media adapters validated on Linux + Windows
- [ ] Independent security audit of pure-Blood crypto/protocol implementations
- [ ] External real-user validation reports reviewed and documented

Release note: `v0.1.011` tag had a failed publish (missing checkout in publish job) with no assets; `0.1.012-12-31-2026` is the corrected release.

Status at M13: **not met** (all local deterministic phases M1–M13 complete; live
validation and external audit remain pending). Therefore the version remains in
beta `0.1`.
