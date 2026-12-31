# Zazap — Logical contracts and state coverage

**Status:** M2 + UI — `ClientState` contract, WABinary codec contract, waproto wire/schema contract and the Zazap UI shell/state contract implemented.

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
- `CodecErrorKind`: **13 variants** — `Truncated`, `InvalidListSize`, `InvalidStringTag`, `InvalidNode`, `InvalidNibble`, `InvalidJid`, `NestedJid`, `InvalidUtf8`, `DepthExceeded`, `TooLarge`, `TrailingBytes`, `UnsupportedCompression`, `InvalidFrame`.
- `CodecError { kind: CodecErrorKind }` — the only failure type of the codec.

Coverage matrix (`pkg/wabinary/wabinary_tests.blood`, 10 tests):

| Contract area | Covered cases |
|---|---|
| Golden vectors | Simple node (token tag + nibble attr), iq with dictionary-token child, binary content + JID pair, UTF-8 content/attrs, empty children, `AD_JID`, `HEX_8`, minimal `ack`, frame prefix `0x00` |
| Tag classes | Single-byte tokens (first `xmlstreamstart`, last `screen_height`), double-byte dictionaries (first `read-self` dict 0 idx 0, last `1961` dict 3 idx 255), `NIBBLE_8`, `HEX_8`, `JID_PAIR`, `AD_JID`, `FB_JID`, `INTEROP_JID` (explicit and omitted-server fallback), `BINARY_8`, `BINARY_20`, `BINARY_32`, `LIST_EMPTY`, `LIST_8`, `LIST_16` (256 children), `Text`, `Bytes`, `Children`, empty text/bytes |
| Malformed/error coverage | **All 13 `CodecErrorKind` variants** produced by crafted input: empty/truncated, invalid list tag `0x05`, invalid string tags `240..244`, zero-size node, invalid nibble `13/14` (`0xD0`), invalid JID pair server, nested JID tags, invalid UTF-8, `BINARY_32` length `16,777,217` (`TooLarge`), 65-level nesting (`DepthExceeded` decode + encode), trailing byte, compressed frame flag `0x02`, invalid frame flag `0x01`, empty encode tag |
| Encode constraints | Empty tag -> `InvalidNode`; depth > 64 -> `DepthExceeded`; binary/string > 16 MiB -> `TooLarge`; list > 65535 -> `TooLarge`; compressed frames rejected until transport |
| Streams | `encode_many`/`decode_many` with 2 nodes and empty stream; `encode_frame`/`decode_frame` |
| Semantics note | Raw non-token text content encodes as `BINARY_8` and decodes as `Bytes` (matches reference); attributes always decode as UTF-8 `Text`; empty text and empty bytes share `BINARY_8 len 0` |

Contract invariants: total decode API (`Node` or `CodecError`), no panic on malformed input, bounds checked before allocation (`TooLarge` before slicing), recursion depth bounded (64), deterministic (no caps/IO/time/randomness).

Tests: 10 WABinary tests.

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

### Pure UI contracts and coverage

| Area | Module | Tested invariants |
|---|---|---|
| Themes/tokens | `theme.blood` | Four role-based palettes matching `docs/design/zazap/zazap-tokens.json`; default `classic-dark`; exact colors for canvas/accent/sent/author/keyword/focus; WCAG ≥4.5:1 for text pairs and ≥3:1 for focus/borders/receipts in all four themes; minimal themes neutral on every UI role, with exactly the three exceptions (person avatars natural, bubble author terracotta/peach, TS badge + code syntax colors); group/brand/landscape grayscale in minimal themes |
| Layout | `layout.blood` | Reference geometry at 793×496 pt / 2× scale (rail 40, sidebar 206, header 44, row 42.5, avatar 32, composer 35 with 10/12 insets), narrow breakpoint 560 pt, responsive 1280×720 / 1920×1080 and 100/125/150% logical scales in adapter tests |
| Syntax | `syntax.blood` | Exact TypeScript snippet spans: keyword `function`/`return`, function `autonomia`, types `number`; contiguous coverage; unknown language degrades to plain monospace; `SyntaxCache` reuses spans across theme changes |
| Data | `data.blood` | Nine deterministic contacts, five Abastevo Dev messages with authors/times/receipts/reaction and the exact code block; demo stays separate from protocol data |
| Virtualization | `virtual.blood` | `VirtualIndex` binary-search visible window, overscan bound, anchor-preserving prepend/recalculation; 100k messages / 10k chats bounded to visible rows |
| State behavior | `state.blood` | Filters (Todas/Não lidas/Favoritas/Grupos), search generation cancellation (`apply_search_results` drops stale results), per-conversation drafts, local send appends message + preview, Shift+Enter newline, code insertion, copy request contains only exact code (`CODE_SOURCE`) with no metadata, `CopyResult(false)` shows failure (never “Copiado”), copy success shows “Copiado”, bounded code scroll, virtual message scroll, keyboard selection movement; theme change preserves conversation, selection, draft, focus, reading position and history |
| Synthetic scale | `synthetic.blood` | On-demand 10,000 chats / 100,000 messages; materialization test renders <800 scene nodes and ≤20 visible contacts/messages |
| Native adapter | `apps/zazap-ui/app_tests.blood` | Real `pkg/ui` Scene headless tests: all four themes same geometry/a11y and minimal omits wallpaper node; click chat/filters/settings/theme/back; Ctrl+K search focus/query/filter/Esc clear; composer typing/Shift+Enter/Enter send/code button; copy request + failure/success labels; narrow resize transitions; arrow-key chat navigation with maintained search focus; wheel virtual history scroll; long-text wrapping within chat width; no-results state; theme change while typing preserving draft/chat; responsive resizes; prefs filesystem round-trip |

Feature progress (local demo vs integrated protocol) is tracked in `README.md` and `docs/RECON.md`; this contract covers presentation/interaction only and does not alter protocol, authentication or network code.

Tests: 21 UI tests (11 core UI + 10 native adapter), workspace total 49/49, 0 lint.

## 6. Planned contracts (to implement with each milestone)

Each module added in M1–M13 must add its contract module + exhaustive tests per §1 before its PR is merged.

| Contract | Milestone | States (draft) | Events/inputs (draft) | Key invariants |
|---|---|---|---|---|
| ~~WABinary frame decode~~ | ~~M1~~ | **Implemented** — see §3 | | |
| ~~Protobuf wire decode~~ | ~~M2~~ | **Implemented** — see §4 | | |
| AES/HMAC/XEdDSA | M3 | valid key, invalid key length, bad MAC/tag, low-order point | encrypt/decrypt/sign/verify with known vectors and tampered inputs | verify rejects tamper; key lengths enforced; constant-time compare |
| Noise handshake | M3 | `Init`, `AwaitingResponse`, `AwaitingFinish`, `TransportReady`, `Failed` | `WriteMsg1`, `ReadMsg2`, `WriteMsg3`, `ReadTransport`, `Fail`, `Reset` | no transport before finish; invalid prologue/key fails; rekey limits |
| Noise transport framing | M3 | `Open`, `Closed`, `Error` | frame lengths 0/1/max/max+1, bad length, bad ciphertext | exact 3-byte framing; reject oversized/undersized; no partial state leak |
| Signal session | M4 | `Empty`, `PrekeyPending`, `Established`, `RatchetAdvanced`, `Corrupted` | prekey bundle, incoming prekey msg, ratchet msg, skipped-key, tamper | no decrypt in Empty; replay/skipped-key bounds; ratchet monotonic; tamper corrupts |
| Store schema/migrations | M4 | schema versions `0..N`, `Migrating`, `Ready`, `Failed` | migrate vN→vN+1, open newer schema, corrupt DB, txn commit/rollback | atomic migrations; newer schema refused; no secret in errors; 0600/ACL |
| Transport connection | M5 | `Disconnected`, `Resolving`, `Connecting`, `TlsHandshake`, `WsOpening`, `Open`, `Closing`, `Closed`, `Failed` | connect/opened/tls ok/lost/timeout/close/reset | no send before Open; reconnect backoff; clean close |
| Pairing/login | M5 | `Unpaired`, `QrShown`, `AwaitingPairCode`, `Linking`, `Linked`, `LoggedOut` | qr refresh, code request, link ok/fail, logout, reset | credentials saved atomically before Linked; logout clears secrets |
| ~~Client lifecycle~~ | ~~M1 (contract in `pkg/waclient`)~~ | 7 states above | 8 events above | **Implemented** — table above maintained; wired into `waclient` I/O in M5 |
| Platform contract | M12 | platform ops: paths, atomic write, perms/ACL, single-instance lock, autostart, notification, tray, clipboard, URL handler, secure storage | success/unsupported/permission-denied/io-error per OS | identical logical contract on Linux and Windows; Linux validated first |
| Reconnect/retry policy | M5/M6 | connected, transient failure, retry scheduled, exhausted, logout | attempt success/fail/timer/cancel | bounded backoff; no retry after logout |

## 7. Windows parity rule for contracts

- Contract modules are OS-independent (`caps: []`) and run identically in Linux and Windows CI jobs.
- Platform-specific contracts (filesystem, ACL/perms, single-instance, notifications, tray, autostart, clipboard, URL handling) declare one shared logical contract; Linux implementation is validated first (primary baseline), then Windows implementation must pass the same contract suite before a feature is marked done on both platforms.
- Exceptions (a feature shipped Linux-only) require explicit owner approval and a note in `docs/RECON.md` + this file.
