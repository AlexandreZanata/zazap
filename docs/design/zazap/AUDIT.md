# Visual audit of the native Zazap UI

Review of `apps/zazap-ui` and `pkg/zazap_ui` against the four design references, what was wrong, what
changed and what is still open. Everything here was measured on Linux with the headless renderer and
with real windows on a private X server, message bus and sound server. Windows was not tested. No WhatsApp account was used.

Related: [icon index](icons/README.md) · [tokens](zazap-tokens.json) · [captures](captures/) ·
[state contracts](../../CONTRACTS.md) §5.

## 1. What the references show

| Image | Theme | Size | Content |
|---|---|---|---|
| `01-classic-dark.png` | Classic dark (default) | 1585 x 992 px | Graphite panes, mint accent, petrol-green sent bubbles, doodle wallpaper |
| `02-classic-light.png` | Classic light | 1585 x 992 px | White and pale green, green navigation tile, white composer, outlined bubbles, doodle wallpaper |
| `03-minimal-light.png` | Minimal light | 1586 x 992 px | White, black controls, black sent bubbles, date line across the pane, no wallpaper |
| `04-minimal-dark.png` | Minimal dark | 1586 x 992 px | Black, white controls, white sent bubbles, no wallpaper |

All four show one screen: the rail, the chat list and the group "Abastevo Dev" with five messages, a
TypeScript block, one reaction and the composer. They show **no** other screen. Attachments, document
preview, calls, status, channels, communities, business, linking, settings and every error or empty
state were designed here from the same tokens, shapes and icon rules.

| Region | Icons visible in the references |
|---|---|
| Rail | brand mark, chats, status, channels, communities, archive, star, settings, profile picture |
| Chat list | compose, more (horizontal), search, pin, microphone (audio), camera (photo), group marks (fuel pump, Z, code) |
| Chat header | video, chevron, search, more (vertical) |
| Messages | TS badge, copy, reaction (outlined in 03, solid in 04, colour in 01 and 02), double check |
| Composer | plus, smile, code, microphone |
| Wallpaper (01 and 02) | cup, code, plane (two directions), star (two sizes), cursor, smile, rocket (two angles), branch |

Position, size and stroke of each one are in the [icon index](icons/README.md). Colours are theme
roles, in the tokens file.

## 2. Before and after

"Before" is the capture set committed at `949e0c7`; "now" is the set in `captures/`. Both were measured
by the same script, [`bench/compare_zazap_ui.py`](../../../bench/compare_zazap_ui.py).

| measure | before | now |
|---|---|---|
| edges found in both | 70 of 76 | 76 of 76 |
| mean edge offset (px at 2x) | 4.89 | 1.32 |
| largest edge offset (px at 2x) | 20 | 5 |
| edges within 2 px | 33 | 66 |
| mean colour difference (0-255) | 3.9 | 1.4 |
| largest colour difference (0-255) | 60 | 6 |
| mean icon overlap | 0.256 | 0.758 |
| icons above 0.60 overlap | 2 of 41 | 40 of 41 |

Icon overlap is ink shared by both pictures divided by all ink. Two antialiased drawings of the same
3 px line half a pixel apart already lose about a third of it, so 0.7 to 0.9 is a close match here.

### Problems found and fixed

| Area | Before | Now |
|---|---|---|
| Icons | Approximations drawn by hand in code; 2 of 41 matched | 94 SVG sources, 41 traced from the references, compiled to the native canvas |
| Chat list | Never scrolled past the first nine chats | Scrolls, keeps the keyboard selection visible, 10,000 rows |
| History | Jumped one row at a time; a sent message could land off screen | Scrolls by point and follows a sent message |
| Receipts | A local message showed the "read" ticks at once | Shows "pending", then "sent" when its upload ends |
| Copy button | Copied a constant | Copies the block of that message |
| Composer | Painted the draft twice | One editable line, finished lines above it, per-chat drafts |
| Code block | Ran out of the bubble in narrow windows | Scrolls by columns with a visible thumb |
| Zoom | Stretched the picture, so text blurred | The window scales from 75% to 160% and text is redrawn at that size |
| Rail and menus | Most entries did nothing | Every entry opens its screen or says why it cannot |
| Message menu | Mouse only: the toolkit skips controls at opacity zero | Tab reaches it, and it shows on focus |
| Popups | Focus stayed behind them; a press on the panel could close it | Focus moves in, Escape closes and returns it to the button |
| Document preview | Did not exist | See section 3 |
| Privacy | Setting without effect | Covers names, previews and messages; hover reveals one |

## 3. Document preview

Opens from any attachment card, or with `--open-document PATH`.

- **PDF**: a reader written in Blood inside the pure package: object streams, Flate and ASCIIHex data,
  simple and composite fonts, ToUnicode, kerning, lines, fills and images. It finds objects by
  scanning, so a damaged cross-reference table still opens. A page with content it cannot draw says so.
- **Images**: PNG and JPEG (baseline and progressive). **Text**: paginated, wrapped, UTF-8.
- **Controls**: page turning, zoom from 25% to 400%, fit, save a copy to the downloads folder without
  replacing a file, by pointer or keyboard (Page Up/Down, arrows, Ctrl with +, - and 0, Escape).
- **States**: loading, ready, unsupported format, damaged or protected, missing from the cache. They
  are a contract of 42 pairs, tested against an independent table.
- **Limits**: files over the size limit, encrypted PDFs and hostile files end in a reason, not a
  crash. The tests cut and corrupt files to check it.
- Files are read from the media cache by plain identifier only, so a name cannot point outside it.

## 4. Screens and captures

64 pictures. Four are at reference size, in the folder root.

| Folder | Covers |
|---|---|
| `captures/screens/` | Linking (QR, expired, phone, code, failed), media and file chats, draft, sent, empty search, filter, privacy, English, menus, emoji, attach error, unlink question, six previews, status, channels, communities, archived, starred, calls, business, six settings pages, a desktop without notifications, a voice message playing and being recorded, no microphone, lock form, locked, wrong passcode, settings in German, business in Russian, Arabic and Hebrew with emoji |
| `captures/responsive/` | 1280 x 720, 1920 x 1080, 125% and 150% logical scale, 75%, 150% and 200% zoom, 360 pt list, chat and settings |

The QR picture is not a QR code. It lacks the timing pattern every reader needs, and a test checks that.
The pairing code reads `DEMO-0000`.

## 5. Accessibility

| Check | Result |
|---|---|
| Contrast, 50 states in each of the 4 themes (automated) | 0 findings |
| Controls without a name, 88 states with real fonts | 0 |
| Targets under 24 x 24 pt, same 88 states | 0 |
| Tab order and visible focus ring | Tested on the rail and in all 7 popups |
| Escape | Closes popups, preview, ended call, search and settings |
| Names, roles, selection and delivery in the accessibility tree | Tested |
| Pointer accuracy at 50%, 100% and 200% zoom | Tested |

**Screen readers work on Linux.** `pkg/ui` 0.0.28 builds the accessibility tree and does not publish it, so
the app publishes it itself over the desktop's own bus (`pkg/platform`, no library).

| Check, in a private session | Result |
|---|---|
| Read with Atspi, the library screen readers use (`check_screen_reader.py`) | 12 of 12: every control has a name, focus and window changes are announced, a conversation opens when pressed |
| Read with the real Orca (`check_orca.py`) | It speaks the window, the composer, the buttons and the conversations, with role and position |
| Passcode field | The reader receives bullets, never the passcode |
| Locked app | No conversation is readable |

Windows was not tested.

## 6. Differences that remain

| Difference | Why |
|---|---|
| Words are up to 3.4% wider or narrower | The references use a font that is not installed; the app uses the system font, with sizes adjusted to match the references |
| Contacts without a picture get a drawn portrait | The references are never used as assets, and photos of people are not ours to ship. A profile picture in the cache is shown as a photo |
| Chat rows are 84 px; the references vary from 78 to 88 | A list needs one height to scroll 10,000 rows |
| The date pill is centred; the references are about 10 px left of centre | Centred stays right at every width |
| The video icon sits 13 px left | It leaves the chevron beside it a 24 pt target |
| Classic light navigation is `#04AA65`, not `#04B065` | The closest green with 3:1 contrast for the white icon |
| Composer is 70 px; the references are 67 to 69 | Kept the token |

Open limits of this version:

- Translations were written here and not reviewed by native speakers. Messages and demonstration content are
  never translated. Prices stay in reais and times in 24 hours.
- Dragging a file into the window is not possible: the toolkit has no drop event on Linux. The attach button
  opens the system's file dialog, and pasting a file copied in the file manager fills the attach form.
- Inside the text field an emoji is drawn in one colour. In messages, lists and menus it is in colour when
  the system has the Noto Color Emoji font.
- Voice messages play in Opus only. MP3, M4A and AAC are refused with a reason. There is no way to hear a
  recording before sending it.
- Spell checking is saved and does nothing yet. The settings page says so.
- Calls never leave the computer. Status, channels, communities and orders are demonstration data. Live
  validation still depends on the owner's phone (issue 9).

## 7. Performance

Synthetic history of 10,000 chats and 100,000 messages, three alternating runs on a busy machine.

| Measure | Before | Now |
|---|---|---|
| Frame, 95th percentile | 2.1 to 2.3 ms | 2.7 to 3.7 ms (limit 16.7 ms) |
| Search over everything | 39 to 62 ms | 25 to 52 ms |
| Building the whole history | 62 to 68 ms | 122 to 141 ms, once at start |
| Release binary | 1.99 MB | 2.80 MB |

The version with desktop services, sound and languages was then compared with the one above, run alternately
on the same private X server. The machine was busy with other programs, so the two columns can be
compared with each other and not with the table above. Raw data:
[`zazap_ui_desktop_linux.json`](../../../bench/results/zazap_ui_desktop_linux.json).

| Measure, median | 537a571 | Now |
|---|---|---|
| First frame of a real window, 21 runs | 485 ms | 476 ms |
| Processor time until that frame | 457 ms | 474 ms |
| Memory of a real window | 222.4 MiB | 224.9 MiB |
| Frame, 95th percentile, 7 runs | 2.4 ms | 4.6 ms (limit 16.7 ms) |
| Search over everything | 30 ms | 25 ms |
| Release binary | 2.80 MB | 3.90 MB |

Two targets are still missed, as before: the 64 and 128 MiB memory limits of a real window, which the
renderer exceeds by itself.

## 8. Measurements

Each cell is reference / capture (difference), in pixels at 2x.

| edge (px at 2x) | classic-dark | classic-light | minimal-light | minimal-dark |
|---|---|---|---|---|
| rail / sidebar line | 79 / 80 (+1) | 79 / 80 (+1) | 79 / 79 (+0) | 80 / 79 (-1) |
| sidebar / chat line | 491 / 492 (+1) | 490 / 491 (+1) | 492 / 491 (-1) | 494 / 491 (-3) |
| header line | 88 / 88 (+0) | 87 / 87 (+0) | 89 / 87 (-2) | 87 / 87 (+0) |
| search box left | 93 / 93 (+0) | 93 / 93 (+0) | 93 / 93 (+0) | 94 / 93 (-1) |
| search box top | 83 / 84 (+1) | 86 / 84 (-2) | 84 / 84 (+0) | 84 / 84 (+0) |
| search box bottom | 134 / 133 (-1) | 132 / 133 (+1) | 134 / 131 (-3) | 134 / 131 (-3) |
| open chat row left | 91 / 88 (-3) | 86 / 88 (+2) | 86 / 88 (+2) | 92 / 88 (-4) |
| open chat row right | 485 / 485 (+0) | 484 / 485 (+1) | 486 / 485 (-1) | 485 / 485 (+0) |
| open chat row bottom | 300 / 301 (+1) | 300 / 301 (+1) | 302 / 301 (-1) | 300 / 301 (+1) |
| received bubble left | 574 / 579 (+5) | 576 / 578 (+2) | 578 / 578 (+0) | 575 / 579 (+4) |
| received bubble top | 172 / 171 (-1) | 171 / 172 (+1) | 172 / 171 (-1) | 172 / 171 (-1) |
| sent bubble top | 276 / 276 (+0) | 276 / 276 (+0) | 278 / 276 (-2) | 277 / 276 (-1) |
| sent bubble bottom | 334 / 333 (-1) | 334 / 333 (-1) | 336 / 333 (-3) | 335 / 333 (-2) |
| code block top | 435 / 434 (-1) | 434 / 433 (-1) | 435 / 434 (-1) | 435 / 434 (-1) |
| code header line | 480 / 480 (+0) | 481 / 480 (-1) | 482 / 480 (-2) | 482 / 480 (-2) |
| composer left | 513 / 511 (-2) | 513 / 511 (-2) | 512 / 511 (-1) | 514 / 511 (-3) |
| composer right | 1566 / 1567 (+1) | 1566 / 1567 (+1) | 1568 / 1567 (-1) | 1565 / 1567 (+2) |
| composer top | 900 / 898 (-2) | 900 / 898 (-2) | 901 / 898 (-3) | 900 / 898 (-2) |
| composer bottom | 967 / 968 (+1) | 968 / 968 (+0) | 970 / 968 (-2) | 967 / 968 (+1) |

Medians of flat patches. "Difference" is the largest of red, green and blue, from 0 to 255.

| theme | role | reference | token | capture | difference |
|---|---|---|---|---|---|
| classic-dark | rail | #080C0F | #0C1013 | #0C1013 | 4 |
| classic-dark | panel | #080C0F | #0B0F12 | #0B0F12 | 3 |
| classic-dark | field | #181D21 | #171B1F | #171B1F | 2 |
| classic-dark | selected | #262C31 | #242A2E | #242A2E | 3 |
| classic-dark | canvas | #070B0E | #070B0E | #070B0E | 0 |
| classic-dark | nav | #074938 | #084635 | #084635 | 3 |
| classic-dark | received | #1E2327 | #1D2327 | #1D2327 | 1 |
| classic-dark | sent | #064A3A | #074A3A | #074A3A | 1 |
| classic-dark | code | #111619 | #111619 | #111619 | 0 |
| classic-light | rail | #F3F8F7 | #F4F9F7 | #F4F9F7 | 1 |
| classic-light | panel | #FEFEFE | #FFFFFF | #FFFFFF | 1 |
| classic-light | field | #F1F1F2 | #F5F7F6 | #F5F7F6 | 6 |
| classic-light | selected | #E0FCEB | #E2FDEC | #E2FDEC | 2 |
| classic-light | canvas | #F0F6F5 | #F1F7F5 | #F1F7F5 | 1 |
| classic-light | nav | #04B065 | #04AA65 | #04AA65 | 6 |
| classic-light | received | #FEFEFE | #FFFFFF | #FFFFFF | 1 |
| classic-light | sent | #D0FDE1 | #D1FDE2 | #D1FDE2 | 1 |
| classic-light | code | #F9F9F9 | #F9FAFA | #F9FAFA | 1 |
| minimal-light | rail | #FEFEFE | #FFFFFF | #FFFFFF | 1 |
| minimal-light | panel | #FEFEFE | #FFFFFF | #FFFFFF | 1 |
| minimal-light | field | #FEFEFE | #FFFFFF | #FFFFFF | 1 |
| minimal-light | selected | #ECECEC | #EDEDED | #EDEDED | 1 |
| minimal-light | canvas | #FEFEFE | #FFFFFF | #FFFFFF | 2 |
| minimal-light | nav | #000000 | #000000 | #000000 | 0 |
| minimal-light | received | #F2F2F2 | #F1F1F1 | #F1F1F1 | 1 |
| minimal-light | sent | #000000 | #000000 | #000000 | 0 |
| minimal-light | code | #FEFEFD | #FFFFFF | #FFFFFF | 2 |
| minimal-dark | rail | #000000 | #000000 | #000000 | 0 |
| minimal-dark | panel | #000000 | #000000 | #000000 | 0 |
| minimal-dark | field | #000000 | #000000 | #000000 | 0 |
| minimal-dark | selected | #1E1E1E | #1E1E1E | #1E1E1E | 0 |
| minimal-dark | canvas | #000000 | #000000 | #000000 | 0 |
| minimal-dark | nav | #FEFEFE | #FFFFFF | #FFFFFF | 1 |
| minimal-dark | received | #1C1C1C | #1C1C1C | #1C1C1C | 0 |
| minimal-dark | sent | #FEFEFE | #FFFFFF | #FFFFFF | 1 |
| minimal-dark | code | #0A0A0A | #0B0B0B | #0B0B0B | 1 |

`thumb-up` and `copy` move with the text beside them, which explains their shift.

| icon | overlap | shift x | shift y |
|---|---|---|---|
| doodle-rocket | 0.58 | +1 | +1 |
| doodle-rocket-tilt | 0.65 | +0 | +0 |
| thumb-up-emoji | 0.65 | +6 | -1 |
| channels | 0.67 | -1 | +0 |
| doodle-smile | 0.67 | +0 | +0 |
| status | 0.68 | +0 | +0 |
| doodle-star | 0.68 | +0 | +0 |
| doodle-coffee | 0.69 | +0 | +1 |
| thumb-up | 0.71 | +8 | -2 |
| settings | 0.71 | +0 | +0 |
| chats | 0.72 | +0 | +0 |
| copy | 0.72 | -5 | -1 |
| compose | 0.72 | +0 | +0 |
| doodle-plane | 0.72 | +0 | -1 |
| doodle-code | 0.73 | -1 | +1 |
| doodle-plane-left | 0.74 | -1 | +0 |
| doodle-star-large | 0.74 | +0 | -1 |
| chevron-down | 0.74 | +0 | -2 |
| doodle-branch | 0.74 | +0 | +0 |
| star | 0.74 | +0 | +0 |
| thumb-up-filled | 0.75 | +4 | -1 |
| doodle-cursor | 0.76 | +0 | +0 |
| video | 0.77 | -13 | +0 |
| plus | 0.77 | +1 | +0 |
| camera | 0.78 | +3 | +11 |
| ts-badge | 0.78 | -4 | -3 |
| communities | 0.78 | +0 | +0 |
| search | 0.79 | +1 | +0 |
| mic-small | 0.79 | +5 | -5 |
| more-horizontal | 0.80 | +0 | -1 |
| check-double | 0.80 | +2 | -2 |
| more-vertical | 0.81 | +1 | +0 |
| mic | 0.83 | +0 | -1 |
| smile | 0.83 | +0 | -1 |
| pin | 0.84 | +0 | +0 |
| avatar-z-italic | 0.84 | -1 | -9 |
| zazap-logo | 0.85 | -2 | +1 |
| archive | 0.86 | +0 | +0 |
| code | 0.87 | +0 | -1 |
| avatar-fuel-pump | 0.88 | +0 | -1 |
| avatar-code | 0.89 | -1 | +1 |

## 9. Repeat it

```sh
BLOOD_CC=/tmp/opencode/wgpu-cc blood build --release zazap_ui_app.main -o /tmp/opencode/zazap-ui-demo
python3 scripts/gen_zazap_icons.py --check
python3 bench/capture_zazap_ui.py --binary /tmp/opencode/zazap-ui-demo
python3 bench/compare_zazap_ui.py                       # needs Pillow and NumPy; developer tool only
python3 bench/compare_zazap_ui.py --baseline OLD_DIR    # adds the before column
```
