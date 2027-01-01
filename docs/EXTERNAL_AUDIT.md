# Package for an independent security audit

Nobody outside this project has reviewed Zazap. This page is what an auditor needs to start: what to look
at, what is claimed, how to repeat every check, and what we already know is weak. It is not an audit.

State: branch `feat/ui-visual-fidelity`, Blood 0.0.28, Linux x86_64, 2027-01-01.

## Order of work we suggest

| # | Area | Where | Question to answer |
|---|---|---|---|
| 1 | Curve25519 and XEdDSA | `pkg/wacrypto/xeddsa.blood` | Are low-order points, non-canonical values and timing handled? |
| 2 | AES-CBC, AES-128 block, HMAC order | `pkg/wacrypto/aes.blood`, `hmac.blood` | Is the seal always checked before decrypting? Does table timing matter here? |
| 3 | Handshake and server identity | `pkg/wanoise/noise.blood`, `whatsapp.blood` | Can anything about this device leave before the server proves who it is? |
| 4 | Linking | `pkg/waclient/linking.blood`, `live.blood` | Can a third party be accepted as the phone, or make a device save keys it should not? |
| 5 | Signal sessions and group keys | `pkg/wasignal` | Forward secrecy, skipped keys, state after a failed message |
| 6 | Readers of hostile input | `pkg/wabinary`, `pkg/waproto`, `pkg/zazap_ui/pdf.blood`, `raster.blood`, `emoji_font.blood`, `pkg/waaudio`, `pkg/wartc` | Memory, time and recursion limits |
| 7 | TLS | package `tls` (`tls.Unaudited`) of the Blood distribution | The name is a warning by its authors. Should it be replaced before a stable release? |
| 8 | Data at rest | `pkg/wastore`, `pkg/wasecure`, `apps/zazap-ui/lock.blood` | What does someone with the disk, or with the open session, obtain? |
| 9 | Local services | `pkg/platform` | Can another program of the same user send messages that hurt the app? |

## Who we defend against

| Attacker | Defended | Not defended |
|---|---|---|
| Network in the middle, including the proxy | Reading or changing traffic, posing as WhatsApp | Seeing that the connection goes to WhatsApp, and when |
| Hostile contact or file | Crash, endless work, access outside the media folder | Harmful content opened in another program by the person |
| Someone at the unlocked computer | Reading the screen while the app is locked | Copying the profile folder: the database is **not** encrypted |
| Another user of the computer | Reading the database, preferences or passcode record (mode 0600) | An administrator |
| Another program of the same user | Nothing is promised | It can read the same files, delete the passcode record and talk on the same bus. Only forged signals are refused |
| WhatsApp itself | Message contents, by end-to-end encryption | Who talks to whom, blocking the account |

## Claims to attack

1. Nothing that identifies the device is sent before the certificate chain is checked against the fixed root key.
2. An approval is accepted only with a seal made from the secret of the code on screen, and only then are keys saved.
3. No option, environment variable or file changes the server or the trusted root of the released program.
   The test that does so is compiled only into the test program and needs `ZA_LINK_CHECK`.
4. Keys, QR codes, message contents and account numbers never reach logs, error texts or `diagnose`.
5. A message that fails its check leaves every counter and key as it was.
6. A configured proxy that fails, or settings that cannot be read, never lead to a direct connection. The proxy receives the
   server's name only.
7. The same SRTP number is never sealed twice with one key.
8. While locked, no name, text, picture or count is drawn, announced, notified or put in the tray, the title or the
   taskbar. A notice for a new message says only that there is one.
9. After unlinking, nothing written, received or recorded stays in the window or in its memory of the account.
10. Another program on the same bus cannot make the app lock, open, attach or change by pretending to be a service.

## Evidence that exists

| Subject | Compared with |
|---|---|
| AES, HMAC, HKDF, X25519, XEdDSA | NIST, RFC and libsignal values, and a Python program |
| Noise | Cacophony vectors |
| Signal | libsignal chain keys, and X3DH in Python |
| Protobuf messages of the link | Google's protobuf library, 12 messages (`gen_link_vectors.py`) |
| QR codes | Python `qrcode`, 80 codes square by square (`gen_qr_vectors.py`) |
| SRTP and STUN | RFC 3711 B.2 and B.3, RFC 5769, Python `cryptography` (`gen_srtp_vectors.py`) |
| Opus | libopus, 75 streams (`gen_opus_vectors.py`) |
| Linking from end to end | A server and phone written apart in Python, over local TLS, 13 cases with silent, lying and dropping servers (`check_link.py`) |
| Desktop services | Stand-in services, a stranger on the bus and a bus that restarts (`check_desktop.sh`) |
| Proxies | Real local SOCKS5 and HTTP proxies (`check_proxy.py`) |

## Repeat everything

```sh
blood check && blood test && blood lint
for s in link_vectors qr_vectors srtp_vectors zazap_strings zazap_icons; do python3 scripts/gen_$s.py --check; done
perl scripts/gen_unicode_tables.pl --check
python3 scripts/check_link.py
python3 scripts/check_proxy.py
scripts/check_desktop.sh APP
scripts/check_sound.sh APP
```

The Python scripts need `protobuf`, `cryptography`, `pynacl`, `qrcode`, `opencv` and `Pillow`. They are for developers
and are not part of the program. Nothing above contacts WhatsApp. `APP` is the built window program.

## Weak points we already know

- `tls.Unaudited` protects the outer connection. The Noise layer inside it has its own keys, so breaking TLS alone does not
  give messages or keys, but it would expose addresses and timing.
- AES in `wacrypto` reads tables at positions that depend on the key. On a machine shared with an attacker
  this may leak through the processor cache. AES-GCM comes from the standard library.
- Secret values live in ordinary memory and are not wiped in every path.
- The database is not encrypted. The passcode protects the screen only, and the app says so. Whoever controls the
  session can delete its record and open the app.
- `logout` overwrites the files before removing them, but a solid-state disk or a copying file system may keep old blocks.
- WhatsApp's certificate dates are not checked, as in WhatsApp Web.
- Fuzzing is short and repeatable, not guided by coverage.
- The linking exchange was never run against WhatsApp, so differences between the public description and the
  service would only appear then.
- Windows was not tested for anything added after F1–F5.

## What we ask for

A written report with severity and a way to repeat each finding, kept private until there is a fix. See
[`SECURITY.md`](../SECURITY.md) for the contact. Until such a report exists, no text in this project may say that Zazap was audited.
