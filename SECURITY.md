# Security policy

Zazap is an unofficial open-source interoperability client for the owner's own
WhatsApp account. Do not use it against accounts or data you do not own.

## Reporting a vulnerability

Open a private security advisory on the GitHub repository (Security -> Report a
vulnerability) or contact the maintainer privately. Do not include real
credentials, private keys, QR payloads, pair codes, chat content or third-party
data. Include the affected version, component, minimal reproduction with
synthetic data, and observed impact.

## Security boundaries

- Live network and account operations are opt-in via `ZA_LIVE=1` and the owner's
  own account; live companion pairing (#9) remains gated and is not simulated.
- The pure protocol packages (`wabinary`, `waproto`, `wacrypto`, `wanoise`,
  `wasignal`, `wamedia`, `wacall`, `wabiz`, `wadesk`) make no network, filesystem
  or ambient randomness calls (`caps: []`).
- Secrets (identity/private keys, prekeys, sessions, passcodes, proxy passwords)
  are never logged, written to docs/metrics or included in diagnostics. Desktop
  prefs omit proxy passwords; runtime credentials belong in an external secret
  store.
- Decoders validate lengths, field numbers, depth and wire types before slicing
  or allocating; authenticated ciphers verify tags/signatures/MACs before use.
- See [`docs/SECURITY_AUDIT.md`](docs/SECURITY_AUDIT.md) for the audit scope,
  controls, fuzz tests and known limitations.
