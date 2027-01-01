# Zazap — Logical contracts and state coverage

**Status:** M5 — `ClientState`, WABinary, waproto, UI shell/state, wacrypto, wanoise, wasignal, wastore, watransport and pairing contracts implemented.

Every state machine, persisted enum and protocol state transition in Zazap is specified as a **logical contract** and protected by tests that cover **all states and all inputs/events**.

## 1. Contract test requirements (mandatory for every state machine)

For each state machine (or enum with transitions), the module and its tests must satisfy:

1. **Complete state universe:** `all_states()` (or equivalent) lists every variant; tests assert exact count and uniqueness. Adding a state without updating the contract/tests is a failure.
2. **Complete input universe:** every event/input variant is listed and asserted complete and distinct.
3. **Total transition function:** `step(state, input) -> Result<Next, ContractError>` defines an outcome for every pair. No panics, no silent default `Ok` for illegal transitions.
4. **Full Cartesian coverage:** tests loop over **every `state × event` pair** (N×M, 100%) and compare the implementation against an **independent oracle table** written in the test file. Valid count, invalid count and total must be asserted.
5. **Reachability:** every state is reachable from the initial state through a documented valid path (or explicitly marked unreachable/removed).
6. **Terminal/absorbing invariants:** terminal states accept only the documented reset/exit events; reset/exit events are rejected everywhere else.
7. **Forbidden-edge invariants:** critical failures never yield success (e.g. `SocketLost` never produces `Connected`; `AuthReady` only from `Authenticating`).
8. **Persistence round-trip:** if the state is stored/encoded (DB, JSON, wire), every state round-trips and unknown variants fail closed.
9. **Determinism:** no ambient time/randomness/IO in contract modules (`caps: []`); same test vectors run on Linux and Windows.
10. **Docs + contract synced:** transition table in this file and the oracle in tests are updated in the same PR as any state/event change.

PR checklist for contracts:

- [ ] State/event universes updated and tested for count/uniqueness
- [ ] All `state × event` pairs covered against independent oracle
- [ ] Reachability and terminal-state invariants tested
- [ ] Persistence/wire round-trip covered (if applicable)
- [ ] Linux `blood_verify` green (0 lint) and Windows CI green
- [ ] `docs/CONTRACTS.md` updated with the transition table

## 2. Implemented contract: Client lifecycle (`pkg/waclient/client_state.blood`)

Universe: **7 states** — `Disconnected`, `Connecting`, `Handshaking`, `Authenticating`, `Connected`, `Reconnecting`, `LoggedOut`.
Events: **8** — `Connect`, `SocketOpened`, `NoiseReady`, `AuthReady`, `SocketLost`, `ReconnectTick`, `Logout`, `Reset`.
Allowed transitions: **15** of **56** pairs; the remaining **41** return `.Err(InvalidTransition)`.

| State \ Event | Connect | SocketOpened | NoiseReady | AuthReady | SocketLost | ReconnectTick | Logout | Reset |
|---|---|---|---|---|---|---|---|---|
| `Disconnected` | Connecting | Err | Err | Err | Err | Err | Err | Err |
| `Connecting` | Err | Handshaking | Err | Err | Reconnecting | Err | Err | Err |
| `Handshaking` | Err | Err | Authenticating | Err | Reconnecting | Err | LoggedOut | Err |
| `Authenticating` | Err | Err | Err | Connected | Reconnecting | Err | LoggedOut | Err |
| `Connected` | Err | Err | Err | Err | Reconnecting | Err | LoggedOut | Err |
| `Reconnecting` | Err | Handshaking | Err | Err | Err | Connecting | LoggedOut | Err |
| `LoggedOut` | Err | Err | Err | Err | Err | Err | Err | Disconnected |

Invariants tested (`pkg/waclient/client_state_tests.blood`):

- All 7 states and 8 events are complete, distinct universes.
- Every one of the 56 pairs matches the independent oracle; 15 valid, 41 invalid.
- Every state is reachable from `Disconnected`:
  `Disconnected --Connect--> Connecting --SocketOpened--> Handshaking --NoiseReady--> Authenticating --AuthReady--> Connected`,
  `Connected --SocketLost--> Reconnecting`, `Connected --Logout--> LoggedOut`.
- `LoggedOut` accepts only `Reset -> Disconnected`; `Reset` is rejected in every other state.
- `SocketLost` never yields `Connected`; `AuthReady` succeeds only from `Authenticating`.
- `Reconnecting --ReconnectTick--> Connecting`; `Reconnecting --SocketOpened--> Handshaking`.

Tests: 6 contract tests (workspace total: 17/17 with app + WABinary tests, 0 lint).

## 3. Implemented contract: WABinary codec (`pkg/wabinary/codec.blood`)

Contract module types:
- `CodecErrorKind`: **14 variants** — `Truncated`, `InvalidListSize`, `InvalidStringTag`, `InvalidNode`, `InvalidNibble`, `InvalidJid`, `NestedJid`, `InvalidUtf8`, `DepthExceeded`, `TooLarge`, `TrailingBytes`, `BadCompression`, `InvalidFrame`, `TooManyParts` (more than 250,000 parts in one message).
- `CodecError { kind: CodecErrorKind }` — the only failure type of the codec.

Coverage matrix (`pkg/wabinary/wabinary_tests.blood`, 11 tests):

| Contract area | Covered cases |
|---|---|
| Golden vectors | Simple node (token tag + nibble attr), iq with dictionary-token child, binary content + JID pair, UTF-8 content/attrs, empty children, `AD_JID`, `HEX_8`, minimal `ack`, frame prefix `0x00` |
| Tag classes | Single-byte tokens (first `xmlstreamstart`, last `screen_height`), double-byte dictionaries (first `read-self` dict 0 idx 0, last `1961` dict 3 idx 255), `NIBBLE_8`, `HEX_8`, `JID_PAIR`, `AD_JID`, `FB_JID`, `INTEROP_JID` (explicit and omitted-server fallback), `BINARY_8`, `BINARY_20`, `BINARY_32`, `LIST_EMPTY`, `LIST_8`, `LIST_16` (256 children), `Text`, `Bytes`, `Children`, empty text/bytes |
| Malformed/error coverage | **All 14 `CodecErrorKind` variants** produced by crafted input: empty/truncated, invalid list tag `0x05`, invalid string tags `240..244`, zero-size node, invalid nibble `13/14` (`0xD0`), invalid JID pair server, nested JID tags, invalid UTF-8, `BINARY_32` length `16,777,217` (`TooLarge`), 65-level nesting (`DepthExceeded` decode + encode), trailing byte, compressed frame flag `0x02` with nothing, damaged, cut or oversized data behind it, invalid frame flag `0x01`, empty encode tag |
| Encode constraints | Empty tag -> `InvalidNode`; depth > 64 -> `DepthExceeded`; binary/string > 16 MiB -> `TooLarge`; list > 65535 -> `TooLarge`; frames are never sent compressed |
| Streams | `encode_many`/`decode_many` with 2 nodes and empty stream; `encode_frame`/`decode_frame`; a zlib frame opens to the same node, up to 32 MiB |
| Semantics note | Raw non-token text content encodes as `BINARY_8` and decodes as `Bytes` (matches reference); attributes always decode as UTF-8 `Text`; empty text and empty bytes share `BINARY_8 len 0` |

Contract invariants: total decode API (`Node` or `CodecError`), no panic on malformed input, bounds checked before allocation (`TooLarge` before slicing), recursion depth bounded (64), deterministic (no caps/IO/time/randomness).

Tests: 11 WABinary tests.

## 4. Implemented contract: waproto wire/schema (`pkg/waproto/wire.blood`, `schema.blood`)

Contract types:
- `WireErrorKind`: **8 variants** — `Truncated`, `VarintOverflow`, `InvalidWireType`, `InvalidFieldNumber`, `LengthTooLarge`, `InvalidUtf8`, `InvalidBool`, `InvalidEnum`.
- `WireError { kind: WireErrorKind }` — the only failure type of the wire/schema codec.

Coverage matrix (`pkg/waproto/waproto_tests.blood`, 11 tests):

| Contract area | Covered cases |
|---|---|
| Golden vectors | `MessageKey` full, `Message` + `ExtendedTextMessage` (fixed32/bytes/bool nested), `ClientPayload` login fields (u64/varint/sfixed32/enum/repeated), `UserAgent`+`AppVersion` nested, `DevicePairingRegistrationData`, `PreKeySignalMessage`, `PreKeyRecordStructure`, `SignedPreKeyRecordStructure` (fixed64) |
| Wire types | varint (0/1/127/128/300/16384/u64::MAX), fixed32 (`sfixed32` 0/±1/±2/i32 MIN/MAX and ARGB), fixed64 (0/1/mid/u64::MAX), length-delimited string/bytes, zigzag sint32/sint64 helper round-trip at boundaries |
| Schema fields | every subset field of every struct populated and round-tripped; empty messages encode to 0 bytes and decode to defaults; repeated `paired_peripherals`; duplicate singular fields use last value; unknown fields of wire types 0/1/2/5 skipped |
| Enums | all 7 `ConnectReason` variants and all 7 `Platform` subset variants round-trip through their schemas |
| Malformed/error coverage | **All 8 `WireErrorKind` variants** produced by crafted input: truncated varint/field, 10-byte varint overflow, invalid/mismatched wire type (known field, unknown group wire), field number 0 and >29-bit max, length >16 MiB, invalid UTF-8, bool value 2, unknown enum values (connect reason 7, platform 99) |

Invariants: decoder total (`T` or `WireError`), no panic on malformed input, length checked before slicing (`LengthTooLarge`), field number/wire type validated on every tag, enum decoding fail-closed, decoder tolerates any field order and skips unknown fields, deterministic `caps: []`.

Tests: 11 waproto tests; workspace total 28/28, 0 lint.

## 5. Implemented contract: Zazap UI shell and state (`pkg/zazap_ui`, `apps/zazap-ui`)

The UI library is split into a pure, capability-free core (`pkg/zazap_ui`, `caps: []`) and a native platform adapter (`apps/zazap-ui`, `pkg/ui` + FFI allowed only in the adapter). The core owns tokens, layout metrics, syntax spans, demo data, virtual indexing, state transitions, persistence encoding and the shell contract; the adapter only draws and routes window/input/clipboard/filesystem effects.

### Shell state machine (`state.blood::shell_step`)

Universe: **6 states** — `WideChat`, `WideSettings`, `NarrowList`, `NarrowChat`, `NarrowListSettings`, `NarrowChatSettings`.
Events: **6** — `OpenSettings`, `CloseSettings`, `SelectChat`, `Back`, `ResizeNarrow`, `ResizeWide`.
Allowed transitions: **16** of **36** pairs; the remaining **20** return `.Err(InvalidShellTransition)`.

| State \ Event | OpenSettings | CloseSettings | SelectChat | Back | ResizeNarrow | ResizeWide |
|---|---|---|---|---|---|---|
| `WideChat` | WideSettings | Err | WideChat | Err | NarrowChat | Err |
| `WideSettings` | Err | WideChat | Err | Err | NarrowChatSettings | Err |
| `NarrowList` | NarrowListSettings | Err | NarrowChat | Err | Err | WideChat |
| `NarrowChat` | NarrowChatSettings | Err | NarrowChat | NarrowList | Err | WideChat |
| `NarrowListSettings` | Err | NarrowList | Err | Err | Err | WideSettings |
| `NarrowChatSettings` | Err | NarrowChat | Err | Err | Err | WideSettings |

Invariants tested (`pkg/zazap_ui/zazap_ui_tests.blood`):

- All 6 states and 6 events are complete, distinct universes; all 36 pairs match an independent oracle; 16 valid, 20 invalid.
- Every state is reachable from the initial `WideChat`: `WideChat --OpenSettings--> WideSettings --ResizeNarrow--> NarrowChatSettings`, `NarrowChatSettings --CloseSettings--> NarrowChat --Back--> NarrowList --OpenSettings--> NarrowListSettings` (and `ResizeWide` returns to the wide counterpart).
- `Esc` closes the active layer: settings, search focus/query, then narrow chat back to list; unsupported transitions never silently change state.
- Accessibility labels exist for all six screen states (`screen_accessible_label`) and the adapter exposes click/field/action labels; focus order is exercised by the Scene keyboard tests.
- Theme persistence: `prefs_encode(theme)` / `prefs_decode(text)` round-trips all four themes with unknown/empty values falling back to `classic-dark`; the adapter persists via `std.sys.Fs` (`config_dir/zazap/ui.prefs`) and restores on startup unless `--ephemeral` is passed.

### Document preview state machine (`preview.blood::preview_step`)

Universe: **6 phases** — `Closed`, `Loading`, `Ready`, `Unsupported`, `Failed`, `Missing`.
Events: **7** — `Open`, `Loaded`, `Reject`, `Fail`, `Miss`, `Retry`, `Close`.
Allowed transitions: **13** of **42** pairs; the remaining **29** return `.Err(InvalidTransition)`.

| Phase \ Event | Open | Loaded | Reject | Fail | Miss | Retry | Close |
|---|---|---|---|---|---|---|---|
| `Closed` | Loading | Err | Err | Err | Err | Err | Err |
| `Loading` | Err | Ready | Unsupported | Failed | Missing | Err | Closed |
| `Ready` | Err | Err | Err | Err | Missing | Err | Closed |
| `Unsupported` | Err | Err | Err | Err | Err | Err | Closed |
| `Failed` | Err | Err | Err | Err | Err | Loading | Closed |
| `Missing` | Err | Err | Err | Err | Err | Loading | Closed |

Invariants tested (`pkg/zazap_ui/viewer_tests.blood`): both universes complete and distinct; all 42 pairs match an independent oracle; every phase is reachable from `Closed` and can be closed; `Ready` comes only from `Loading`; answers for a file that is no longer open are ignored; page and zoom stay in range (25% to 400%). The phase is never persisted.

### Linking state machine (`link.blood::link_step`)

This drives the linking screens of the local demonstration. It performs no pairing: the network contract is `waclient`'s (§8).

Universe: **7 phases** — `ShowingQr`, `QrExpired`, `EnteringPhone`, `ShowingCode`, `Linking`, `Linked`, `Failed`.
Events: **9** — `RefreshQr`, `Expire`, `UsePhone`, `UseQr`, `SubmitPhone`, `Confirmed`, `Complete`, `Fail`, `Unlink`.
Allowed transitions: **17** of **63** pairs; the remaining **46** return `.Err(InvalidTransition)`.

| Phase \ Event | RefreshQr | Expire | UsePhone | UseQr | SubmitPhone | Confirmed | Complete | Fail | Unlink |
|---|---|---|---|---|---|---|---|---|---|
| `ShowingQr` | Err | QrExpired | EnteringPhone | Err | Err | Linking | Err | Failed | Err |
| `QrExpired` | ShowingQr | Err | EnteringPhone | Err | Err | Err | Err | Err | Err |
| `EnteringPhone` | Err | Err | Err | ShowingQr | ShowingCode | Err | Err | Err | Err |
| `ShowingCode` | Err | EnteringPhone | Err | ShowingQr | Err | Linking | Err | Failed | Err |
| `Linking` | Err | Err | Err | Err | Err | Err | Linked | Failed | Err |
| `Linked` | Err | Err | Err | Err | Err | Err | Err | Err | ShowingQr |
| `Failed` | ShowingQr | Err | EnteringPhone | Err | Err | Err | Err | Err | Err |

Invariants tested (`pkg/zazap_ui/viewer_tests.blood`): all 63 pairs match an independent oracle; every phase is reachable; `Linked` comes only from `Linking`, so a code on screen never counts as linked; `SubmitPhone` is refused while the number is not 10 to 15 digits; the demonstration QR lacks the timing pattern, so no phone can read it. The phase is never persisted.

### Pure UI contracts and coverage

| Area | Module | Tested invariants |
|---|---|---|
| Themes/tokens | `theme.blood` | Four role-based palettes matching `docs/design/zazap/zazap-tokens.json` (including `nav`, `onNav`, `hairline` and `danger`); default `classic-dark`; exact colors for canvas/accent/sent/author/keyword/focus; WCAG ≥4.5:1 for text pairs and ≥3:1 for focus/borders/receipts in all four themes; minimal themes neutral on every UI role, with exactly the three exceptions (person avatars natural, bubble author terracotta/peach, TS badge + code syntax colors); group/brand/landscape grayscale in minimal themes |
| Layout | `layout.blood` | Reference geometry at 793×496 pt / 2× scale (rail 40, sidebar 206, header 44, row 42, avatar 32, composer 35 with 10/12 insets), narrow breakpoint 560 pt, responsive 1280×720 / 1920×1080 and 100/125/150% logical scales in adapter tests |
| Syntax | `syntax.blood` | Exact TypeScript snippet spans: keyword `function`/`return`, function `autonomia`, types `number`; contiguous coverage; unknown language degrades to plain monospace; `SyntaxCache` reuses spans across theme changes |
| Data | `data.blood` | Nine deterministic contacts, five Abastevo Dev messages with authors/times/receipts/reaction and the exact code block; demo stays separate from protocol data |
| Virtualization | `virtual.blood` | `VirtualIndex` binary-search visible window, overscan bound, anchor-preserving prepend/recalculation; 100k messages / 10k chats bounded to visible rows |
| State behavior | `state.blood` | Filters (Todas/Não lidas/Favoritas/Grupos), search generation cancellation (`apply_search_results` drops stale results), per-conversation drafts, local send appends message + preview, Shift+Enter newline, code insertion, copy request contains only exact code (`CODE_SOURCE`) with no metadata, `CopyResult(false)` shows failure (never “Copiado”), copy success shows “Copiado”, bounded code scroll, virtual message scroll, keyboard selection movement; theme change preserves conversation, selection, draft, focus, reading position and history |
| Sections and settings | `sections.blood`, `settings.blood`, `strings.blood` | Opening a section resets its selection; archive, star and mute are reversible; calls follow the `wacall` lifecycle and orders the `wabiz` rules; switches, zoom (50 to 200%), proxy and language keep `wadesk` settings valid; every interface string exists in the 7 supported languages |
| Documents | `document.blood`, `pdf.blood`, `raster.blood`, `media.blood` | Format detection trusts bytes, not names; PDF text, lines, fonts and accents; damaged, truncated, encrypted and hostile PDF, PNG and JPEG input fails with a reason; transfer actions are offered only when the `wamedia` transfer contract accepts them; a file missing from the cache becomes `Missing` |
| Icons | `scripts/gen_zazap_icons.py` | SVG sources compile to `icon_paths.blood`; unsupported SVG features are errors; `--check` fails when the table or the index is stale |
| Synthetic scale | `synthetic.blood` | On-demand 10,000 chats / 100,000 messages; materialization test renders <800 scene nodes and ≤20 visible contacts/messages |
| Native adapter | `apps/zazap-ui/app_tests.blood` | Real `pkg/ui` Scene headless tests: all four themes same geometry/a11y and minimal omits wallpaper node; click chat/filters/settings/theme/back; Ctrl+K search focus/query/filter/Esc clear; composer typing/Shift+Enter/Enter send/code button; copy request + failure/success labels; narrow resize transitions; arrow-key chat navigation with maintained search focus; wheel virtual history scroll; long-text wrapping within chat width; no-results state; theme change while typing preserving draft/chat; responsive resizes; prefs filesystem round-trip |
| Native screens | `apps/zazap-ui/screen_tests.blood` | 50 states in each theme with no contrast or layout finding; names, roles, selection and delivery in the accessibility tree; Tab order and visible focus; every popup takes the keyboard and Escape returns it to the button that opened it; pointer accuracy at 50, 100 and 200% zoom; preview by keyboard; media cache by plain identifier only; saved copies never replace a file |

Feature progress (local demo vs integrated protocol) is tracked in `README.md` and `docs/RECON.md`; this contract covers presentation/interaction only and does not alter protocol, authentication or network code.

Tests: see section 20 for the current totals.

## 6. Implemented contract: wacrypto + wanoise (M3)

### `pkg/wacrypto` (`caps: []`)

- `CryptoErrorKind`: `InvalidKeyLength`, `InvalidIvLength`, `InvalidBlockLength`, `InvalidPadding`, `TagMismatch`, `LowOrderPoint`, `InvalidInput`.
- Pure-Blood AES-256 block cipher (key expansion, 14 rounds, inverse cipher), CBC mode raw/padded, strict PKCS#7 padding; no host crypto FFI.
- HMAC-SHA256 via stdlib with constant-time verification; HKDF-SHA256 extract/expand (RFC 5869); encrypt-then-MAC (AES-256-CBC/PKCS#7 + HMAC-SHA256 over `aad || ciphertext`, verify before decrypt); X25519 shared secret with RFC 7748 low-order rejection.
- XEdDSA over Curve25519/Ed25519 implemented in pure Blood field (16×i64 limbs), extended Edwards points, scalar arithmetic mod L and SHA-512 hashing: both the spec sign-0 signer (`xeddsa_sign_spec`) and the deployed libsignal sign-bit convention (`xeddsa_sign`); verifier accepts the deployed convention, rejects non-canonical keys, all-FF keys, small-order A/R, non-canonical `s` and any tampered bit.

Vectors/tests (`pkg/wacrypto/wacrypto_tests.blood`):

| Area | Coverage |
|---|---|
| AES-256-CBC | NIST SP 800-38A 4-block vector; PKCS#7 encrypt/decrypt round-trip; invalid key/iv/block/padding errors |
| HMAC/HKDF | RFC 4231 cases 1–3; RFC 5869 case 1 (with salt/info and empty salt/info) |
| Encrypt-then-MAC | Independent PyCryptodome/cryptography vector; tampered tag -> `TagMismatch` |
| X25519 | RFC 7748 §6.1 shared secret; low-order peer -> `LowOrderPoint`; bad key length -> `InvalidKeyLength` |
| XEdDSA | libsignal-protocol-c spec sign-0 vector byte-exact; libsignal verify vector (sign bit carried); independent Python oracle deployed vector byte-exact + verify; tamper/all-FF/ed-public checks |

### `pkg/wanoise` (`caps: []`, depends on pure `wacrypto`)

- Protocol `Noise_XX_25519_AESGCM_SHA256`, protocol name padded to 32 bytes, prologue/WA header mixing, `HKDF-SHA256` chaining key/key schedule, AES-256-GCM with 12-byte big-endian nonce counter (WhatsApp `generateIV` compatible), 3-byte big-endian length framing, `WA` connection header constant `[0x57,0x41,0x06,0x03]`.
- Handshake `Role.Initiator`/`Role.Responder` with standard XX message flow (`e`; `e,ee,s,es`; `s,se`), atomic decrypt-and-hash (nonce/hash not advanced on bad ciphertext), static/ephemeral key injection (deterministic tests, no ambient RNG), fail-closed `Failed` phase.
- Transport split: initiator sends HKDF output1 / receives output2; responder sends output2 / receives output1; per-direction nonce counters; rekey/nonce limit `MAX_REKEY_MESSAGES` enforced; `Transport.from_keys` for resume/tests; framing `frame_encode`/`frame_decode`/`frame_seal`/`frame_open`.

State/event contract (`pkg/wanoise/contract.blood`): **5 phases** `Init`, `AwaitingResponse`, `AwaitingFinish`, `TransportReady`, `Failed`; **9 events** `Msg1Written`, `Msg1Read`, `Msg2Written`, `Msg2Read`, `Msg3Written`, `Msg3Read`, `TransportFrame`, `Fail`, `Reset`. Every one of the **45 pairs** is checked against an independent oracle: **12 valid, 33 invalid**. Every phase is reachable from `Init` (initiator and responder paths); only `Failed` accepts `Reset -> Init`; transport frames are accepted only in `TransportReady` and never before handshake completion.

Vectors/tests (`pkg/wanoise/wanoise_tests.blood`):

- Cacophony Noise XX vector: exact messages 1–3 ciphertexts, handshake hash, and all three post-split transport ciphertexts.
- WhatsApp header (`WA 06 03`) handshake and bidirectional transport round-trip.
- Framing lengths 0, 1, max (0xFFFFFF) and max+1 (`FrameTooLarge`), truncated header/body, trailing bytes; tampered frame leaves receive nonce unchanged and a following valid frame opens; rekey limit boundary returns `RekeyLimit`; bad key/prologue lengths and failed-state operations return typed errors.

Tests: 9 new M3 tests (4 wacrypto + 5 wanoise); workspace total **58/58**, 0 lint.

## 7. Implemented contract: wasignal + wastore (M4)

### `pkg/wasignal` (`caps: []`, depends only on pure `wacrypto`)

- Classic Signal v3 suite (Curve25519 X3DH + Double Ratchet, AES-256-CBC/PKCS#7 + HMAC-SHA256, XEdDSA signed prekeys); post-quantum Kyber/SPQR is out of MVP scope and noted as pending.
- `KeyPair`, serialized public keys (`0x05 || key`), `SignedPreKeyRecord`/`PreKeyRecord`/`PreKeyBundle`, `verify_signed_prekey`/`verify_prekey_bundle` using XEdDSA; signed-prekey signature covers `serialized_public(signed_pre_key)`.
- KDFs: `chain_next` (HMAC-SHA256(CK, 0x02)), `chain_message_keys` (HMAC(CK, 0x01) then HKDF-SHA256(salt=zero, info="WhisperMessageKeys", 80) -> cipher32‖mac32‖iv16), `root_create_chain` (HKDF-SHA256(salt=RK, info="WhisperRatchet", 64)), X3DH `WhisperText` HKDF over `0xFF*32 || DH...` (DH4 optional).
- `Session.initiator` / `Session.accept` (recipient), deterministic seed-based ratchet key derivation, `encrypt`/`encrypt_prekey`/`decrypt` with Signal v3 envelope (version 0x33, protobuf header fields, 8-byte truncated HMAC over sender/recipient serialized identities + signed body). Decrypt is atomic: MAC/AEAD/gap failures leave root, chains, skipped keys and counters untouched.
- Double Ratchet: skipped-key cache bounded by `MAX_SKIP_KEYS = 1000`; duplicate delivery -> `DuplicateMessage`; excessive gaps -> `TooManySkipped`; unknown/used prekeys and signed prekeys fail closed; `Session.serialize`/`deserialize` round-trips state for persistence.

Vectors/tests (`pkg/wasignal/wasignal_tests.blood`):
- libsignal chain-key test vector exact (`seed` -> cipher/mac/iv/next chain key).
- Independent Python X3DH vector exact (root/chain), initiator/recipient agreement, signed-prekey verification/tamper, bundle tamper.
- Alice/Bob Double Ratchet conversation over two ratchet steps, out-of-order delivery with skipped keys, bad-MAC tamper preserving state/skipped keys, duplicate rejection, too-many-skipped rejection before state consumption, serialized-session continuation, bad ciphertext format, unknown prekey/signed-prekey ids.

Session lifecycle contract (`pkg/wasignal/contract.blood`): **5 phases** `Empty`, `PrekeyPending`, `Established`, `RatchetAdvanced`, `Corrupted`; **9 events** `PrekeyBundle`, `OutgoingPrekey`, `IncomingPrekey`, `RatchetMessage`, `SkippedMessage`, `RatchetStep`, `Tamper`, `Corrupt`, `Reset`. All **45 pairs** match an independent oracle: **18 valid, 27 invalid**; all phases reachable from `Empty`; `Reset` only leaves `Corrupted`.

### `pkg/wastore` (`caps: [.Clock, .Fs, .Random, .Stdio]`, depends on `bsqlite` with matching caps)

- Pure-Blood SQLite store via `bsqlite` (no FFI), private DB file created with POSIX mode 0600.
- Schema migrations: `SCHEMA_VERSION = 2`; v1 creates `meta`, `auth`, `prekeys`, `sessions`, `messages`, `outbox`; v2 adds indexes `messages_chat_ts`, `outbox_chat`, `sessions_updated`. Migration runs in `BEGIN IMMEDIATE` with rollback on failure; newer schema -> `UnsupportedSchema`; corrupt DB/header -> `Corrupt`; all errors redacted to a `StoreErrorKind` (no key material in errors).
- CRUD: `save_auth`/`load_auth`/`clear_auth`; `put_prekey`/`load_prekey`/`remove_prekey`/`prekey_count`; `register_auth_atomic` (auth + prekeys in one transaction, rollback verified); `put_session`/`load_session`/`delete_session`; `insert_message`/`load_messages`/`update_message_status`; `enqueue_outbox`/`next_outbox`/`delete_outbox`.

Tests (`pkg/wastore/wastore_tests.blood`): v0->v2 migration, 0600 permission check, auth/prekey/session/message/outbox CRUD, atomic transaction rollback, legacy v1->v2 migration with data retained, newer schema refusal, corrupt file refusal.

Tests: 6 new M4 tests (4 wasignal including contract + 2 wastore); workspace total **64/64**, 0 lint. (wastore schema advanced to v3 in M6 and v4 in M7; migration tests assert v1→v4.)

## 8. Implemented contract: watransport + waclient pairing (M5)

### `pkg/watransport`

- Real WebSocket transport (`ws.blood`) over first-party `pkg/http` (`http.WsConn`) + pure-Blood `tls.Unaudited` with `Origin: https://web.whatsapp.com` and `binary` protocol; `WsTransport` exposes `connect`, `send`, `recv(timeout_ms)`, `close`, `abort`, frame-size cap and no send before Open.
- `MockTransport` (`mock.blood`): deterministic inbound/outbound queues, connect/timeout/socket-loss failure injection, open-before-send enforcement, frame cap, clean close and reset.
- Bounded reconnect `BackoffPolicy`: `base_ms=1000`, `max_ms=60000`, `max_attempts=8`, exponential delay clamped to max, retry-count predicate.
- Connection state contract (`contract.blood`): **9 phases** `Disconnected`, `Resolving`, `Connecting`, `TlsHandshake`, `WsOpening`, `Open`, `Closing`, `Closed`, `Failed`; **12 events** `Connect`, `Resolved`, `Connected`, `TlsReady`, `WsOpened`, `Send`, `Recv`, `Close`, `Closed`, `SocketLost`, `Timeout`, `Reset`. All **108 pairs** match an independent oracle: **21 valid, 87 invalid**. No `Send`/`Recv` before `Open`; `Reset` only from `Closed`/`Failed`.
- Tests: 3 mock/backoff/contract tests plus a live smoke gated by `ZA_LIVE=1` (`live_smoke_tests.blood`) that connected to `wss://web.whatsapp.com/ws/chat` over TLS/WebSocket and closed cleanly on the local Linux run.

### `pkg/waclient` pairing/login

- Pairing contract (`pairing_contract.blood`): **6 phases** `Unpaired`, `QrShown`, `AwaitingPairCode`, `Linking`, `Linked`, `LoggedOut`; **11 events** `RequestQr`, `QrRefresh`, `QrScanned`, `RequestPairCode`, `PairCodeReady`, `CompanionRegistered`, `LinkSucceeded`, `LinkFailed`, `PeerDisconnected`, `Logout`, `Reset`. All **66 pairs** match an independent oracle: **17 valid, 49 invalid**; `Reset` only from `LoggedOut`; logout wipes credentials/sessions.
- `pairing.blood`: deterministic credential derivation from an injected 32-byte seed (identity/noise keys, adv secret, registration id, XEdDSA-signed prekey, one-time prekey); WhatsApp-compatible QR URL `https://wa.me/settings/linked_devices#ref,noise_b64,identity_b64,adv_b64,type`; deterministic `XXXX-XXXX` pair code; atomic store persistence via `wastore.Store.register_auth_atomic`; `link_status` reads status without secrets; `logout_account` atomically wipes auth/prekeys/sessions/outbox.
- Mock QR pairing (`mock_pair_qr`): drives Noise_XX_25519_AESGCM_SHA256 handshake with WA header prologue, split transport cipher, 3-byte framing, WABinary `pair-device` -> QR refs -> ACK `iq` -> `pair-success`, then atomic persistence. Mock pair-code (`mock_pair_code`) covers pair-code state path and persistence.
- CLI (`apps/zazap`): `version`, `login --mock [--pair-code]`, `status`, `logout`. `login --live` is described in section 20.
- Tests: 3 waclient pairing tests + 4 watransport tests (3 deterministic + 1 live smoke gated); workspace total **72/72**, 0 lint.

Known live limitation: real companion QR/pair-code approval against the WhatsApp service needs the owner's phone/account; the live network transport smoke is validated, while the complete pairing exchange is validated against the deterministic mock transport and real filesystem/SQLite persistence.

## 9. Implemented contract: M6 1:1 messaging (`pkg/waproto`, `pkg/wastore`, `pkg/waclient`, CLI)

- `waproto` public wire mapping: `Message`/`ExtendedTextMessage` (text envelope `conversation` field), `PreKeySignalMessage` and new `SignalMessage` proto fields (`ratchet_key=1`, `counter=2`, `previous_counter=3`, `ciphertext=4`) with public encode/decode; `WireError`/`WireErrorKind` public so callers can map malformed wire data.
- `wastore` schema **v3**: migration 3 adds `messages.wire_id`, `outbox.wire_id` and indexes `messages_wire`/`outbox_wire`; existing v1/v2 databases migrate through v2 to v3. New/updated methods: `insert_message_wire`, `update_message_status_by_wire`, `enqueue_outbox_wire`, `bump_outbox_attempt`, `delete_outbox_by_wire`; `StoredMessage`/`OutboxItem` carry `wire_id`; existing CRUD remains compatible.
- `waclient/messaging.blood`: `establish_session` verifies the signed prekey bundle signature (XEdDSA) before `Session.initiator` and persists the serialized session; `send_text` encrypts `waproto.Message.conversation` via `wasignal` (first message `pkmsg` prekey envelope, later `msg`, clearing pending prekey), writes a WABinary `<message>` with `<enc v=2 type=pkmsg|msg>` content, stores the outbound message (`pending`) and enqueues the exact wire bytes in outbox; `receive_wire` decrypts `pkmsg` via `Session.accept` (consuming the one-time prekey only on success) or existing `msg` session, atomically updates the session/message store, and returns text; tampered ciphertext/decrypt failure leaves stored session/messages intact; `receive_receipt` maps `delivery`/`read`/`sent` receipts to `delivered`/`read`/`sent`, updates by `wire_id` and deletes the matching outbox row on delivery/read; `send_secure_wire`/`recv_secure_wire` seal/open WABinary wire bytes over an established `wanoise.Transport` and `watransport.MockTransport`; `receive_wire_default` derives the CLI ratchet seed from stored identity; `outbox_delay_s`/`outbox_due`/`outbox_exhausted` implement bounded exponential retry (`BackoffPolicy`).
- Retry/reconnect contract (`retry_contract.blood`): **5 states** `Connected`, `TransientFailure`, `RetryScheduled`, `Exhausted`, `LoggedOut`; **6 events** `AttemptSuccess`, `AttemptFail`, `TimerFired`, `Cancel`, `Logout`, `Reset`. All **30 pairs** match an independent oracle: **14 valid, 16 invalid**; `Reset` only from `Exhausted`/`LoggedOut`; bounded retries stop at `Exhausted`.
- CLI: `send --to JID --text TEXT` encrypts/enqueues to outbox; `watch --wire-file PATH` dispatches one inbound message or receipt via the default ratchet seed; `bench --dir PATH [--iterations N]` runs the deterministic two-store mock roundtrip benchmark.
- M6 tests (`pkg/waclient/messaging_tests.blood`): retry contract 30 pairs; waproto envelope/SignalMessage public roundtrip; full Alice→Bob prekey bootstrap (real `waproto` parse of wire prekey), Bob normal reply, delivery/read receipts updating status and removing outbox, prekey consumption, tampered ciphertext atomic failure + valid retry; full Noise_XX handshake + framed encrypted mock-transport exchange of a prekey message and delivery receipt; outbox backoff/due/exhausted/delete-by-wire. Workspace total **77/77**, 0 lint.
- Live-network boundary: real companion account pairing is still the owner-phone follow-up (#9). M6 full protocol tests use real Noise/WABinary/wasignal/SQLite over deterministic mock transport; `ZA_LIVE=1` remains the gate for real network operations.

## 10. Implemented contract: M7 groups & sync (`pkg/waproto`, `pkg/wasignal`, `pkg/wastore`, `pkg/waclient`, CLI)

- `waproto` additions: public `SenderKeyDistributionMessage` (`group_id=1`, `axolotl_sender_key_distribution_message=2`), `HistorySyncNotification` (fileSha256=1, fileLength=2, mediaKey=3, directPath=4, syncType=5 enum 0..6, chunkOrder=6, originalMessageId=7), `SyncActionData` (`index=1`, `value=2`, `padding=3`, `version=4`) and `SyncActionValue` subset (`timestamp=1`, star=2, contact=3, mute=4, pin=5, labelEdit=12, archiveChat=15, markChatAsRead=18) with public encode/decode and round-trip tests.
- `wasignal/sender_key.blood`: classic group sender keys — `SenderKeyDistribution`/`SenderKeyState`/`SenderKeyReceiver`; AES-256-CBC + HMAC-SHA256 (`WhisperGroup` HKDF) with XEdDSA signature over the wire body; bounded `MAX_SKIP_KEYS` window; out-of-order/duplicate/key-id/signature/tamper failures are atomic and leave receiver state unchanged; serialization for sender/receiver/distribution.
- `wastore` schema **v4**: migration 4 adds `groups`, `group_members`, `sender_keys`, `app_state`, `chats`, `history_sync` tables + indexes; existing v1/v2/v3 databases migrate to v4; `wipe_account` clears the new tables too. CRUD: group/member CRUD + clear/delete; `put/load/delete_sender_key`; `put/load/list_app_state`; `upsert/load/list_chat`; `insert/load/list/mark_processed history_sync`; `message_wire_exists`.
- `waclient/groups.blood`: `GroupMetadata`/`GroupMember` validation (1..1024 members, exactly one superadmin, unique member JIDs, roles member/admin/superadmin, subject/description bounds); WABinary `<group><participant/></group>` encode/decode; create/edit/announce/add/remove/role-change/leave/delete with admin role enforcement, last-admin/superadmin invariants, ownership transfer on superadmin leave, group deletion when last member leaves; sender-key distribution envelope + group text `<message><enc type=skmsg|skdist>`; send/receive enforce membership, announce-only blocks non-admin senders, duplicate/tamper atomicity, failed sender-key decrypt/insert leaves state/messages unchanged until success.
- `waclient/sync.blood`: typed app-state mutations encoded through `SyncActionData`; apply outcomes `Applied`, `IgnoredStale`, `Duplicate`, `Conflict` (strictly higher version applied; lower stale; equal version+same value+timestamp duplicate; equal version different value/timestamp conflict); persisted `app_state` rows; history batches encoded as WABinary `<history>` nodes, validated (known sync type, unique chats/messages, chat membership), applied idempotently via wire-id dedupe, recorded as processed `history_sync` rows; history notification WABinary envelope.
- Contracts (`group_contract.blood`, `sync_contract.blood`):
  - Group lifecycle: **5 states** `Absent`, `Active`, `AnnounceOnly`, `Left`, `Deleted` × **9 events** `Create`, `EditMetadata`, `SetAnnounce`, `ClearAnnounce`, `AddMember`, `RemoveMember`, `Leave`, `Delete`, `Reset` = **45 pairs**, **15 valid / 30 invalid** vs independent oracle.
  - App-state sync: **7 states** `Idle`, `Fetching`, `Decoding`, `Applying`, `Synced`, `Conflict`, `Failed` × **8 events** = **56 pairs**, **17 valid / 39 invalid**.
  - History sync: **5 states** `Idle`, `NotificationSeen`, `Downloaded`, `Applied`, `Failed` × **7 events** = **35 pairs**, **11 valid / 24 invalid**.
- CLI: `bench-group --dir PATH [--iterations N]` runs the deterministic two-account sender-key group roundtrip benchmark.
- M7 tests: 3 waproto additions, 2 wasignal sender-key tests, 1 wastore M7 CRUD test, 3 group tests (metadata/CRUD/group messaging), 3 sync tests (contracts/mutation/history). Workspace total **92/92**, 0 lint.
- Live-network boundary: owner real-account pairing remains issue #9; M7 is validated offline with deterministic wire bytes + real SQLite, live server group/app-state/history sync stays gated by `ZA_LIVE=1`.

## 11. Implemented contract: M8 media (`pkg/wamedia`, `pkg/waproto`, `pkg/wastore`, `pkg/waclient`, CLI)

- `wamedia` pure core (`caps: []`): image/video/audio/document kinds and limits (16 MiB / 64 MiB / 16 MiB / 2 GiB), MIME and magic validation (JPEG/PNG/WebP, ISO-BMFF ftyp, Ogg/MP3/AAC/M4A, document allowlist blocking executable/HTML), filename path-separator/traversal bounds (255 bytes), JPEG thumbnail validation (64 KiB), HKDF-SHA256 `WhatsApp Media Keys` derivation, AES-256-CBC/PKCS#7 + truncated 10-byte HMAC-SHA256, SHA-256 file/encrypted hashes, progressive `ProgressiveAssembler` bounds/completion/hash checks, `MediaDescriptor` to/from waproto media message conversion.
- `waproto` media subset: public `ImageMessage`, `VideoMessage`, `AudioMessage`, `DocumentMessage` codecs and `Message` fields image=3/document=8/audio=9/video=10 (existing text fields retained); all media messages round-trip through `encode_message`/`decode_message`.
- `wastore` schema **v5**: migration 5 adds `media` table (metadata, hashes, media key, thumbnail, progressive/view-once flags, status, attempts, error, timestamps, cache names) + status/last-accessed/chat indexes; CRUD `upsert/load/list/update/delete/count_media`; `wipe_account` clears media too.
- `waclient/media.blood`: `prepare_media_upload` validates/encrypts and writes bounded cache, records `ready`; `media_wire_message` produces waproto media envelope; `upload_media` mock CDN failure injection + retry + idempotent uploaded; `enqueue_media_download` idempotent by encrypted SHA id; `download_media` progressive chunk read/verify/decrypt with pause-after-N-chunks retry, cache hit path, tamper/decrypt failure status `failed` with no plaintext; `load_downloaded_media`; `enforce_media_cache_bounds` LRU eviction by bytes/entries preserving history rows; drag-drop/paste/camera/voice admitted via `MediaInputSource`.
- Media transfer contract (`pkg/wamedia/transfer_contract.blood`): **7 states** `Queued`, `Running`, `Paused`, `Completed`, `Failed`, `Cancelled`, `Evicted` × **10 events** `Start`, `Progress`, `Pause`, `Resume`, `Complete`, `Fail`, `Retry`, `Cancel`, `Evict`, `Reset` = **70 pairs**, **16 valid / 54 invalid** vs independent oracle.
- CLI: `bench-media --dir PATH [--iterations N]` deterministic media prepare/upload/wire/download benchmark.
- M8 tests: 5 pure wamedia tests (validation/limits/thumbnails, media crypto/tamper, progressive chunks, 4-kind proto round-trip, transfer contract), 1 wastore media CRUD/wipe test, 2 waclient media manager tests (upload/download/progressive/tamper/paste, LRU cache bounds). Workspace total **100/100**, 0 lint.
- Live-network boundary: mock CDN and local cache only; real WhatsApp media endpoints/live account require issue #9 and stay gated by `ZA_LIVE=1`.

## 12. Implemented contract: M9 status, channels & communities (`pkg/wastore`, `pkg/waclient`, CLI)

- `wastore` schema **v6**: migration 6 adds `status_posts`, `status_views`, `channels`, `channel_updates`, `channel_reactions`, `communities`, `community_members`, `community_subgroups`, `view_events` + indexes; CRUD methods for all records, soft-delete updates, deduplicated view-event upsert/update and `wipe_account` clearing all social tables.
- `waclient/social.blood`: status posts (text/image/video metadata, TTL 1..86400s, audience contacts/contacts_except/selected, 700-byte text cap, owner/viewer checks), feed excludes expired/deleted unless kept, view/views viewer list, reactions/replies, owner delete, privacy/mute/kept flags, status_phase_of mapping, WABinary `<status>` encode/decode; channels/newsletters (`@newsletter` JID validation, 128-byte name/1024 description, verified/followers/following/muted, follow/unfollow follower accounting, feed updates 4096-byte cap + media_id, update delete, view/reaction event + reactions list, WABinary `<channel>` node); communities (`@community` JID + `@g.us` announcement group, owner/admin/member roles, owner immutability, admin-only promote/demote rules, subgroup add/remove max 50 validating existing group, metadata edit, announcement set, leave owner protection, owner delete cascade, WABinary `<community>` node with subgroups); unified view-event log validates target kind/exists, event kind view/reaction/reply, 4096-byte payload and deduplicates by `(target_kind,target_id,viewer_jid,event_kind)`.
- Contracts (`social_contract.blood`):
  - Status lifecycle: **6 states** `Empty`, `Active`, `Viewed`, `Kept`, `Expired`, `Deleted` × **7 events** `Post`, `View`, `Keep`, `Unkeep`, `Expire`, `Delete`, `Reset` = **42 pairs**, **15 valid / 27 invalid** vs independent oracle.
  - Channel follow state: **5 states** `Unknown`, `Preview`, `Following`, `Muted`, `Unfollowed` × **7 events** `Discover`, `Preview`, `Follow`, `Mute`, `Unmute`, `Unfollow`, `Reset` = **35 pairs**, **13 valid / 22 invalid**.
  - Community lifecycle: **4 states** `Absent`, `Created`, `Active`, `Deleted` × **8 events** `Create`, `SetAnnouncement`, `AddSubgroup`, `AddMember`, `Promote`, `Leave`, `Delete`, `Reset` = **32 pairs**, **11 valid / 21 invalid**.
- CLI: `bench-social --dir PATH [--iterations N]` deterministic status/channel/community roundtrip benchmark.
- M9 tests: 6 waclient social tests (3 contract matrices + status flow + channel flow + community flow) + 1 wastore M9 CRUD/wipe test. Workspace total **107/107**, 0 lint.
- Live-network boundary: local deterministic store/wire only; live status/channel/community sync remains gated by issue #9 / `ZA_LIVE=1`.

## 13. Implemented contract: M10 calls (`pkg/wacall`, `pkg/wastore`, `pkg/waclient`, CLI)

- `wacall` pure core (`caps: []`): call kinds Voice/Video/GroupVoice/GroupVideo, media SDP-like profile validation/encode/decode (audio codecs opus/pcmu/pcma, video vp8/h264/av1, screen requires video, group max 32/1:1 max 2, 4096-byte limit), permission gating (`PermissionSet` microphone/camera/screen_share), X25519 low-order-checked shared secret + HKDF-SHA256 (`ZazapCallSRTP`, call-id salt) 32-byte call key derivation.
- `wastore` schema **v7**: migration 7 adds `calls`, `call_events`, `call_participants` + indexes; CRUD `upsert/load/list_call`, `update_call_state`, `add/list_call_events`, `upsert/list/count_call_participants`; `wipe_account` clears calls/events/participants.
- `waclient/calls.blood`: `start_call` validates JIDs/direction/permissions/video compatibility/group participants (max 32, host + members), stores initial Dialing (outgoing) or Ringing (incoming), participants and start event; `advance_call` uses the contract state machine with terminal timestamps/duration (`connected_at`, `ended_at`, `duration_s`), event log; `update_call_media` only while Active, requires video call for video/screen, enabled video and granted screen permission for screen sharing, records media event; `add_call_participant` host-only group call max 32 idempotent; `set_call_favorite`, `list_call_history`, `list_missed_calls`; WABinary `<call id from to type t><sdp/><pubkey/></call>` signaling encode/decode for Offer/Accept/Reject/Terminate/ScreenShare/MediaUpdate/Reaction.
- Contracts (`wacall/contract.blood`, `wacall/wacall_tests.blood`):
  - Call lifecycle: **8 states** `Idle`, `Dialing`, `Ringing`, `Connecting`, `Active`, `Ended`, `Missed`, `Rejected` × **9 events** `StartOutgoing`, `ReceiveIncoming`, `Accept`, `Reject`, `Connected`, `Activated`, `End`, `Timeout`, `Reset` = **72 pairs**, **18 valid / 54 invalid** vs independent oracle.
  - Permission lifecycle: **4 states** `NotRequested`, `Requested`, `Granted`, `Denied` × **4 events** `Request`, `Grant`, `Deny`, `Reset` = **16 pairs**, **6 valid / 10 invalid**.
- CLI: `bench-call --dir PATH [--iterations N]` deterministic call lifecycle/media/favorite roundtrip benchmark.
- M10 tests: 3 wacall tests (2 contracts + SDP/gating/key derivation), 2 waclient call manager tests, 1 wastore call store test. Workspace total **113/113**, 0 lint.
- Live-network/platform boundary: the pure parts of the media transport are in `pkg/wartc` (section 20); DTLS, sockets, video and the camera and screen portals are not implemented; permission contract/gating and signaling/media state are validated locally and live account calls stay gated by #9 / `ZA_LIVE=1`, with native portal wiring tracked in M12.

## 14. Implemented contract: M11 business (`pkg/wabiz`, `pkg/wastore`, `pkg/waclient`, CLI)

- `wabiz` pure core (`caps: []`): validation for business JID, IDs, names/text lengths, categories/address/website(http/https)/email/hours, away message required when enabled, catalog product fields/price bounds/ISO-4217 uppercase currency/media id, quick reply shortcuts `/...` and text, labels name/color 0..19, safe cart arithmetic with max 100 items, quantity 1..99, price x quantity and cumulative overflow checks, price formatting and product share text.
- `wastore` schema **v8**: migration 8 adds `business_profiles`, `products`, `quick_replies`, `labels`, `chat_labels`, `orders`, `order_items` + indexes; CRUD methods for all records, profile/product listings/counts/deletes, label cascade delete, chat-label assign/unassign/list, order/order-item CRUD; `wipe_account` clears all business tables.
- `waclient/business.blood`: business profile save/load/list/away message/verified flag + WABinary `<business>` node; catalog product create (existing profile required, max 100 per business), draft/publication/out-of-stock/hidden/archived lifecycle, published-only filter, share text only for published products, WABinary `<product>` node; quick replies CRUD/unique shortcut/cap 50/expand; labels CRUD/cap 20/chat assignment/unassignment/details; cart order creation validates non-empty unique items, quantities, business ownership, published availability, single currency, computes total and snapshots unit prices; order lifecycle advance Cart→Placed→Confirmed→Completed/Cancelled and Reset.
- Contracts (`wabiz/contract.blood`, `wabiz/wabiz_tests.blood`):
  - Order lifecycle: **6 states** `Empty`, `Cart`, `Placed`, `Confirmed`, `Completed`, `Cancelled` × **6 events** `AddItem`, `PlaceOrder`, `Confirm`, `Complete`, `Cancel`, `Reset` = **36 pairs**, **10 valid / 26 invalid** vs independent oracle.
  - Product lifecycle: **5 states** `Draft`, `Published`, `OutOfStock`, `Hidden`, `Archived` × **7 events** `Publish`, `MarkOutOfStock`, `Restock`, `Hide`, `Show`, `Archive`, `Reset` = **35 pairs**, **10 valid / 25 invalid**.
- CLI: `bench-business --dir PATH [--iterations N]` deterministic cart/order/quick-reply/label roundtrip benchmark.
- M11 tests: 3 wabiz tests (2 contracts + validation/arithmetic/share), 2 waclient business manager tests, 1 wastore business store test. Workspace total **119/119**, 0 lint.
- Live-network/payments boundary: local business state/catalog/orders only; live business catalog/order sync remains gated by issue #9 / `ZA_LIVE=1`; regional payments and mobile-managed automation remain external/verify and no payment processing is performed.

## 15. Implemented contract: M12 desktop UX & platform seams (`pkg/wadesk`, `pkg/waclient`, CLI)

- `wadesk` pure core (`caps: []`): desktop settings model with validation and key=value prefs codec (theme/follow-system, 7 locales + auto, zoom 50..200, refresh rates, notifications/previews/sounds/DND, tray/badge/autostart/start-minimized/single-instance/profile, spellcheck languages, privacy blur, lock-on-hide/idle, memory budget 128..4096 MiB, proxy mode/host/port/auth with password never persisted), theme/locale resolution and translations (en/pt-BR/es/fr/de/it/ru), zoom/memory clamps, proxy host/port/auth validation + redacted URL, PBKDF2-HMAC-SHA256 passcode hash/verify (10k..1M iterations, constant-time compare), deep-link parsing (wa.me, whatsapp://send, chat.whatsapp.com, channel links), notification decision/preview policy.
- `waclient/desktop.blood`: validated profile directory paths, linear `ProfileLock` over OS `Fs.try_lock_path` single-instance lock, settings atomic file persistence/fallback, `.desktop` autostart entry generation/write/remove, privacy-safe diagnostics JSON (version/platform/schema_version/linked flags only; no JIDs, paths, keys or message content) + save.
- Contracts (`wadesk/contract.blood`, `wadesk/wadesk_tests.blood`):
  - App lock: **4 states** `Unconfigured`, `Unlocked`, `Locked`, `LockedOut` × **7 events** `SetupPasscode`, `Lock`, `UnlockSuccess`, `UnlockFail`, `DisablePasscode`, `Reset`, `Erase` = **28 pairs**, **8 valid / 20 invalid** vs independent oracle. `Erase` is "I forgot the passcode": it leaves `Locked` or `LockedOut` for `Unconfigured`, and the caller must also end the session that the passcode protected.
  - Notification delivery: **7 states** `Idle`, `Pending`, `Delivered`, `Clicked`, `Dismissed`, `Suppressed`, `Failed` × **7 events** `Emit`, `DeliverOk`, `DeliverFail`, `Suppress`, `Click`, `Dismiss`, `Reset` = **49 pairs**, **10 valid / 39 invalid**.
- CLI: `diagnose` prints privacy-safe JSON (no content/secrets); `--db` schema/linked awareness.
- M12 tests: 3 wadesk tests (2 contracts + settings/prefs/lock/proxy/passcode + deep links/notifications), 2 waclient desktop seam tests (profile path/lock/settings/autostart; diagnostics). Workspace total **124/124**, 0 lint.
- Platform boundary: the tray icon, notifications, file dialogs and screen lock signals are in `pkg/platform` on Linux (section 20); drag and drop and the camera and screen portals are not available; core settings/contracts/locks/autostart entries/diagnostics are validated locally on Linux, Windows CI runs the same deterministic suite.

## 16. Implemented hardening: M13 security, fuzz/bounds and release verification (cross-cutting)

- Deterministic PRNG fuzz smoke (`pkg/waclient/security_tests.blood`): 140 random byte arrays (0..128 bytes) fed to WABinary `decode_node`, waproto `decode_message`, wasignal `parse_signal`/`parse_prekey`/`parse_sender_key_message`, wamedia `decrypt_media`, wacall `decode_sdp` and wadesk `settings_decode`; every decoder must return typed error or valid result (no panic/trap) and settings output must validate.
- Truncation fail-closed tests: every byte prefix of a valid WABinary node, Signal message and media ciphertext fails with its typed error (BINARY/PROTO/Signal/Media).
- Secret hygiene test: desktop prefs encoding omits proxy password and sets `proxy_auth_set=1`; diagnostics report contains no DB path/profile/JID/password and is marked `message_content=false`, `secrets_redacted=true`.
- Security audit/docs: `SECURITY.md` (disclosure/trust boundaries) and `docs/SECURITY_AUDIT.md` (assets, controls, findings/residual risks). Packaging/update/rollback/exit criteria: `docs/RELEASE_CHECKLIST.md`.
- Release asset hardening: `scripts/verify_release_assets.py` verifies required artifacts, SHA-256 manifest and `<20 MiB` binary size budget; release workflow caches Blood toolchain and runs the verifier before publish.
- Final benchmark summary: `bench/final_summary.py` aggregates M6–M11 Linux mock benchmark raw files into `bench/results/zazap_final_linux.json`.
- M13 tests: 3 waclient security tests (fuzz, truncation, secret hygiene). Workspace total **127/127**, 0 lint.
- Beta 0.1 exit remains **NOT met** (live companion pairing #9, live account validation, native platform media/portal adapters and independent crypto audit pending).

## 17. Follow-up phases F1–F5 (contacts/chats/vault/diagnostics/CLI)

- **F1 contacts:** `wastore` schema **v9** `contacts` table (JID PK, push name/about/phone/photo/business/blocked/updated_at, unique non-empty phone); `waclient/contacts_chats.blood` `save_contact` (validation, preserves blocked), load/list, block/unblock/is_blocked, delete, case-insensitive search across name/about/phone (limit 50).
- **F2 chats:** schema v9 `chat_settings` table; `get_chat_settings`/pin/archive/mute/favorite (partial updates, timestamp), `list_chat_settings`, `set_chat_unread` (validated max 9999), `clear_chat` (delete messages count), `delete_chat` (messages+settings+row), `search_messages` across all chats or one filter (case-insensitive, bound 100 hits, invalid UTF-8 rows skipped safely).
- **F3 vault:** `pkg/wasecure` (`caps: []`) ZSV1 envelope: 4-byte magic + iterations + 16-byte salt + 12-byte nonce + AES-256-GCM sealed data; PBKDF2-HMAC-SHA256 32-byte key with 10k..1M iterations, passphrase 8..128 bytes, plaintext 1..1 MiB; tamper/wrong passphrase/truncation fail closed; `waclient` vault file save/load maps errors (`InvalidPassphrase`→Crypto, weak/empty/iterations→InvalidInput, missing→NotFound).
- **F4 diagnostics/update:** `wadesk` sanitized crash records (allow-listed tokens, ring buffer latest 1..64, pipe-line codec), update manifest parser (beta/stable/nightly, https URL, 64-hex SHA256, notes <=512), numeric version compare and `update_available`; `waclient` crash file append/read, manifest load, privacy-safe `bug_report` JSON adding only newest sanitized crash line.
- **F5 CLI:** `--profile NAME` isolated DB under `config_dir/zazap/profiles/<name>/zazap.db`; `settings --file PATH [--set KEY=VALUE]` updates validated keys (theme/locale/zoom/profile/booleans/proxy tuple/memory/idle); `report-bug [--crash-log PATH]`; `update-check --manifest PATH` offline only.
- Tests: 2 `wasecure` tests (round-trip/determinism/tamper/truncation; bounds) + 3 `waclient/followup_tests.blood` tests (contacts/chats/search; vault file; crash/update/settings). Workspace total **132/132**, 0 lint. Wastore migration tests assert v1→v9.

## 18. Planned contracts (to implement with each milestone)

Each module added in M1–M13 must add its contract module + exhaustive tests per §1 before its PR is merged.

| Contract | Milestone | States (draft) | Events/inputs (draft) | Key invariants |
|---|---|---|---|---|
| ~~WABinary frame decode~~ | ~~M1~~ | **Implemented** — see §3 | | |
| ~~Protobuf wire decode~~ | ~~M2~~ | **Implemented** — see §4 | | |
| ~~AES/HMAC/XEdDSA~~ | ~~M3~~ | **Implemented** — see §6 | | |
| ~~Noise handshake~~ | ~~M3~~ | **Implemented** — see §6 | | |
| ~~Noise transport framing~~ | ~~M3~~ | **Implemented** — see §6 | | |
| ~~Signal session~~ | ~~M4~~ | **Implemented** — see §7 | | |
| ~~Store schema/migrations~~ | ~~M4~~ | **Implemented** — see §7 | | |
| ~~Transport connection~~ | ~~M5~~ | **Implemented** — see §8 | | |
| ~~Pairing/login~~ | ~~M5~~ | **Implemented** — see §8 | | |
| ~~M6 1:1 messaging/receipts/outbox~~ | ~~M6~~ | **Implemented** — see §9 | | |
| ~~Reconnect/retry policy~~ | ~~M5/M6~~ | **Implemented** — see §9 | | |
| ~~Group lifecycle~~ | ~~M7~~ | **Implemented** — see §10 | | |
| ~~App-state sync~~ | ~~M7~~ | **Implemented** — see §10 | | |
| ~~History sync~~ | ~~M7~~ | **Implemented** — see §10 | | |
| ~~Media transfer manager~~ | ~~M8~~ | **Implemented** — see §11 | | |
| ~~Status lifecycle~~ | ~~M9~~ | **Implemented** — see §12 | | |
| ~~Channel follow state~~ | ~~M9~~ | **Implemented** — see §12 | | |
| ~~Community lifecycle~~ | ~~M9~~ | **Implemented** — see §12 | | |
| ~~Call lifecycle~~ | ~~M10~~ | **Implemented** — see §13 | | |
| ~~Call permissions~~ | ~~M10~~ | **Implemented** — see §13 | | |
| ~~Order lifecycle~~ | ~~M11~~ | **Implemented** — see §14 | | |
| ~~Product lifecycle~~ | ~~M11~~ | **Implemented** — see §14 | | |
| ~~App lock~~ | ~~M12~~ | **Implemented** — see §15 | | |
| ~~Notification delivery~~ | ~~M12~~ | **Implemented** — see §15 | | |
| ~~Hardening/fuzz smoke~~ | ~~M13~~ | **Implemented** — see §16 | | |
| ~~Client lifecycle~~ | ~~M1 (contract in `pkg/waclient`)~~ | 7 states above | 8 events above | **Implemented** — table above maintained; wired into `waclient` I/O in M5 |
| Platform contract (rest) | M12 | Linux bus, tray, notices, dialogs and sound are in section 20; still planned: ACL, clipboard files, URL handler registration, secure storage | success/unsupported/permission-denied/io-error per OS | identical logical contract on Linux and Windows; Linux validated first |

## 19. Windows parity rule for contracts

- Contract modules are OS-independent (`caps: []`) and run identically in Linux and Windows CI jobs.
- Platform-specific contracts (filesystem, ACL/perms, single-instance, notifications, tray, autostart, clipboard, URL handling) declare one shared logical contract; Linux implementation is validated first (primary baseline), then Windows implementation must pass the same contract suite before a feature is marked done on both platforms.
- Exceptions (a feature shipped Linux-only) require explicit owner approval and a note in `docs/RECON.md` + this file.

## 20. Implemented contracts: desktop, sound, live link and call transport

Added after F1–F5. Every table below is the whole `state × event` product, checked against an oracle
written apart from the code. A dash is a refused pair. Linux only was tested.

### Linking with the real service (`pkg/waclient/linking_contract.blood`, `linking.blood`, `live.blood`)

9 states x 12 events = **108 pairs, 27 valid, 81 invalid**

| State \ Event | Start | ProvedToNew | ProvedToKnown | CodesArrived | NextCode | CodesEnded | Approved | RestartAsked | LetIn | Refused | Lost | Dropped |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `Idle` | Greeting | - | - | - | - | - | - | - | - | - | - | - |
| `Greeting` | - | Registering | Entering | - | - | - | - | - | - | Failed | Failed | Restarting |
| `Registering` | - | - | - | Scanning | - | - | - | - | - | Failed | Failed | - |
| `Scanning` | - | - | - | Scanning | Scanning | Failed | Confirming | - | - | Failed | Failed | - |
| `Confirming` | - | - | - | - | - | - | - | Restarting | - | Failed | Failed | Restarting |
| `Restarting` | Greeting | - | - | - | - | - | - | - | - | - | - | - |
| `Entering` | - | - | - | - | - | - | - | Restarting | Linked | Failed | - | Restarting |
| `Linked` | - | - | - | - | - | - | - | Restarting | - | Failed | - | Restarting |
| `Failed` | - | - | - | - | - | - | - | - | - | - | - | - |

- `Lost` means the connection ended and no keys are saved yet; `Dropped` means the saved keys can open
  another. `Linked` is reached only through `LetIn`, which the server sends after a login with saved keys.
- Keys are saved in one transaction **before** the approval is confirmed, so a failure in between never
  leaves the phone with a device that this computer forgot.
- The server is trusted only when its certificate chain leads to WhatsApp's own root key. Until then
  nothing about this device is sent. Certificate dates are not checked, as in WhatsApp Web.
- An approval counts only when its seal was made with the secret shown in the code on screen.
- Each step has 30 seconds, and a linked server that stays silent for 65 seconds is taken as lost. Up to 8 tries are
  made with growing pauses, and the count starts again only after a minute linked. Telling the account to forget this device has 60 seconds.
- The end always says why: the server is not WhatsApp's, it answered nonsense, the approval was not signed, no phone
  read the code, it refused (with its number), no connection, another program took this account, the proxy said no, or the keys could not be saved.
- Success needs the server to take the one-time keys. When it refuses them, or says nothing for 20 seconds, the command says so
  and ends with an error.
- One program at a time uses an account file, and the file holds one account.
- The code is shown only on a terminal: a file or a pipe is refused. It is never logged, and no option or environment variable of
  the released program changes the server or what is trusted.
- After the login the device stays passive and the command ends: messages remain on the server for the phone and for the
  other devices, because receiving from the live account is not implemented yet.
- `LinkSession` is pure and is tested against a simulated server and phone. `scripts/check_link.py`
  repeats it over a real local TLS connection with a second implementation written in Python.
- **Not validated:** the exchange with WhatsApp itself. It needs the owner's phone (issue 9).

### Call path and sound (`pkg/wartc`, `caps: []`)

6 states x 5 events = **30 pairs, 13 valid, 17 invalid**

| State \ Event | Start | Answered | Silence | GaveUp | Close |
|---|---|---|---|---|---|
| `New` | Checking | - | - | - | Closed |
| `Checking` | - | Connected | - | Failed | Closed |
| `Connected` | - | Connected | Disconnected | - | Closed |
| `Disconnected` | - | Connected | - | Failed | Closed |
| `Failed` | Checking | - | - | - | Closed |
| `Closed` | - | - | - | - | - |

- RTP (RFC 3550), SRTP `AES_CM_128_HMAC_SHA1_80` (RFC 3711) and STUN checks (RFC 8489), all pure.
  Checked against the values printed in RFC 3711 B.2 and B.3 and the three messages of RFC 5769, and
  against packets sealed by the Python `cryptography` library.
- A packet that is changed, repeated, foreign or older than 64 places is refused and changes nothing. The
  same number is never sealed twice. A message without both seals is refused.
- The jitter buffer starts with 60 ms, grows to 240 ms when packets come late and shrinks when the network calms down.
  It never holds more than 12 pieces: after a long hole or a burst it catches up instead of staying behind.
  With 5% lost, 10% out of order and 5% repeated, the sound never stops and every loss is counted.
- **Not implemented:** DTLS, sockets, candidate gathering, TURN and video. WhatsApp does not publish how
  its own calls carry media, so no real call was made and the call screen stays a demonstration.

### Voice messages (`pkg/waaudio/contract.blood`, `caps: []`)

Playing: 5 states x 6 events = **30 pairs, 14 valid, 16 invalid**

| State \ Event | Play | Ready | Pause | Finish | Stop | Break |
|---|---|---|---|---|---|---|
| `Stopped` | Opening | - | - | - | - | - |
| `Opening` | - | Playing | Paused | - | Stopped | Failed |
| `Playing` | - | - | Paused | Stopped | Stopped | Failed |
| `Paused` | Opening | - | - | - | Stopped | Failed |
| `Failed` | Opening | - | - | - | Stopped | - |

Recording: 5 states x 6 events = **30 pairs, 16 valid, 14 invalid**

| State \ Event | Start | Ready | Pause | Send | Discard | Break |
|---|---|---|---|---|---|---|
| `Idle` | Opening | - | - | - | - | - |
| `Opening` | - | Recording | Paused | - | Idle | Failed |
| `Recording` | - | - | Paused | Idle | Idle | Failed |
| `Paused` | Opening | - | - | Idle | Idle | Failed |
| `Failed` | Opening | - | - | Idle | Idle | - |

Opus and Ogg are written in Blood. Decoded sound equals libopus on 75 of 75 streams from
`scripts/gen_opus_vectors.py`.

### Desktop bus and sound server (`pkg/platform`)

D-Bus connection: 4 states x 5 events = **20 pairs, 8 valid, 12 invalid**

| State \ Event | Connect | Accepted | Named | Reject | Lost |
|---|---|---|---|---|---|
| `Closed` | Authenticating | - | - | - | - |
| `Authenticating` | - | Naming | - | Closed | Closed |
| `Naming` | - | - | Ready | Closed | Closed |
| `Ready` | - | - | - | - | Closed |

Sound server connection: 4 states x 5 events = **20 pairs, 8 valid, 12 invalid**

| State \ Event | Connect | Accepted | Opened | Refused | Lost |
|---|---|---|---|---|---|
| `Closed` | Greeting | - | - | - | - |
| `Greeting` | - | Opening | - | Closed | Closed |
| `Opening` | - | - | Running | Closed | Closed |
| `Running` | - | - | - | - | Closed |

Only local sockets of the same user are opened. A sound server on another machine is refused and its
login cookie is never read. A lost bus or sound server never ends the app: the feature says it is unavailable, and a lost
bus is looked for again after 2 s, 4 s and so on up to 10 minutes. Signals and answers count only when their sender has the
service's name at that moment. A message that cannot be understood is skipped without ending the connection.

### Proxy (`pkg/watransport/proxy.blood`)

6 states x 7 events = **42 pairs, 12 valid, 30 invalid**

| State \ Event | StartSocks | StartHttp | NoPassword | AskPassword | Accepted | Refused | Malformed |
|---|---|---|---|---|---|---|---|
| `Idle` | Greeting | Requesting | - | - | - | - | - |
| `Greeting` | - | - | Requesting | Password | - | Failed | Failed |
| `Password` | - | - | - | - | Requesting | Failed | Failed |
| `Requesting` | - | - | - | - | Open | Failed | Failed |
| `Open` | - | - | - | - | - | - | - |
| `Failed` | - | - | - | - | - | - | - |

The proxy receives the server's name, so nothing is looked up on this computer. A refused proxy is never
followed by a direct connection, and neither are settings that are missing, damaged or without the password they need.

### Screen lock on the window (`pkg/zazap_ui/desktop.blood`)

The wadesk lock contract above, with the form, the waiting time after wrong tries and the job in
progress: 720 situations (state × form × field contents × event) match an independent oracle. While
locked, no conversation, name or count is drawn, announced to the screen reader, notified or shown in the tray, the title
or the taskbar. Locking takes back the notices on screen. Unlocking and removing the passcode share the count of wrong tries,
also between windows, and the fifth one starts the wait. Erasing without the passcode unlinks, and the whole account leaves the window.

### Totals

| Suite | Tests |
|---|---|
| `wabinary` | 11 |
| `waproto` | 19 |
| `wacrypto` | 4 |
| `wanoise` | 12 |
| `wasignal` | 6 |
| `wastore` | 7 |
| `watransport` | 10 |
| `waclient` | 55 |
| `wamedia` | 5 |
| `wacall` | 3 |
| `wabiz` | 3 |
| `wadesk` | 3 |
| `wasecure` | 2 |
| `waaudio` | 18 |
| `waqr` | 4 |
| `wartc` | 16 |
| `platform` | 30 |
| `zazap_ui` | 87 |
| `apps/zazap-ui` | 49 |
| `apps/zazap` | 5 |
| **Workspace** | **349** |

0 lint findings. Windows was not run.
