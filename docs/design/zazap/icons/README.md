# Zazap icons

These SVG files are the source of truth for every icon, avatar mark and wallpaper doodle in the app.
[`manifest.json`](manifest.json) maps each file to its use and, for the 41 visible in the
references, to the crop it was traced from. The other 53 cover screens the references do not show
and follow the same rules: round caps and joins, one stroke weight per icon, no filled shapes unless
the reference fills them.

## How they reach the app

`pkg/ui` has no SVG loader at run time, and a parser package would be a new dependency. So
[`scripts/gen_zazap_icons.py`](../../../../scripts/gen_zazap_icons.py), which needs only the Python
standard library, compiles the SVG paths to `apps/zazap-ui/icon_paths.blood`: the same lines, curves
and arcs, as numbers the native canvas paints with anti-aliasing. Nothing is parsed or read from disk
when the app runs. An SVG feature outside the supported subset is an error, never dropped silently.

```sh
python3 scripts/gen_zazap_icons.py          # after editing an SVG or the manifest
python3 scripts/gen_zazap_icons.py --check  # fails when the table or this index is stale
```

## Colour, weight and states

- **Colour** comes from the theme role of the control (`currentColor`), so one file serves the four
  themes. Only `ts-badge` and `thumb-up-emoji` carry their own colours.
- **Weight.** Light lines on dark look thicker, and the references compensate. Strokes are drawn at
  1.18 times the SVG weight in dark ink and 0.84 times in light ink (`stroke_gain`), never under
  0.9 pt, which keeps them visible on 1x displays.
- **Size.** The design size is half the view box in points (44 units are 22 pt).
- **States.** Resting icons use `text`. The open section uses `onNav` on a `nav` tile. Hover and
  pressed fill the control with `selected`. Keyboard focus draws the `focus` ring around the whole
  control. Disabled controls are dimmed and announced as unavailable.
- **Accessibility.** Icons are decorative. The control that holds one carries the name.

## Index

Reference images: 01 classic-dark, 02 classic-light, 03 minimal-light, 04 minimal-dark. Box and
stroke are in SVG units, which are pixels at 2x.

<!-- icons:start -->
| Icon | File | Used in | Reference crop (image: x, y, w x h px) | Box | Stroke |
|---|---|---|---|---|---|
| ![](zazap-logo.svg) | `zazap-logo.svg` | Rail brand mark, pairing screen | 03: 16, 18, 50 x 50 | 50 x 50 | 2 |
| ![](chats.svg) | `chats.svg` | Rail: conversations | 03: 18, 110, 44 x 44 | 44 x 44 | 2.18 |
| ![](status.svg) | `status.svg` | Rail: status updates | 03: 18, 184, 44 x 44 | 44 x 44 | 2.34 |
| ![](channels.svg) | `channels.svg` | Rail: channels | 03: 18, 254, 44 x 44 | 44 x 44 | 2.29 |
| ![](communities.svg) | `communities.svg` | Rail: communities, group avatar | 03: 18, 323, 44 x 44 | 44 x 44 | 2.25 |
| ![](archive.svg) | `archive.svg` | Rail: archived chats | 03: 18, 420, 44 x 44 | 44 x 44 | 2.27 |
| ![](star.svg) | `star.svg` | Rail: starred messages | 03: 18, 483, 44 x 44 | 44 x 44 | 2.43 |
| ![](settings.svg) | `settings.svg` | Rail: settings | 03: 18, 815, 44 x 44 | 44 x 44 | 2.6 |
| ![](compose.svg) | `compose.svg` | Sidebar header: new chat | 03: 382, 18, 44 x 44 | 44 x 44 | 2.25 |
| ![](more-horizontal.svg) | `more-horizontal.svg` | Sidebar header: menu | 03: 434, 18, 44 x 44 | 44 x 44 | 2.6 |
| ![](more-vertical.svg) | `more-vertical.svg` | Chat header: menu | 03: 1526, 18, 46 x 46 | 46 x 46 | 2.6 |
| ![](search.svg) | `search.svg` | Sidebar search box, chat header search | 03: 1464, 18, 46 x 46 | 46 x 46 | 2.59 |
| ![](pin.svg) | `pin.svg` | Pinned chat row | 03: 444, 252, 32 x 32 | 32 x 32 | 2.2 |
| ![](mic-small.svg) | `mic-small.svg` | Audio message preview in a chat row | 03: 182, 512, 32 x 32 | 32 x 32 | 2.02 |
| ![](mic.svg) | `mic.svg` | Composer: record audio; call controls | 03: 1502, 912, 48 x 48 | 48 x 48 | 2.5 |
| ![](camera.svg) | `camera.svg` | Photo message preview in a chat row | 03: 184, 916, 32 x 32 | 32 x 32 | 2.11 |
| ![](video.svg) | `video.svg` | Chat header: video call; video attachment | 03: 1338, 18, 46 x 46 | 46 x 46 | 2.43 |
| ![](chevron-down.svg) | `chevron-down.svg` | Chat header: call menu; collapsed groups | 03: 1380, 26, 32 x 32 | 32 x 32 | 2.59 |
| ![](copy.svg) | `copy.svg` | Copy code block | 03: 1170, 440, 34 x 34 | 34 x 34 | 2.15 |
| ![](thumb-up.svg) | `thumb-up.svg` | Reaction (minimal-light) | 03: 610, 595, 32 x 32 | 32 x 32 | 2.07 |
| ![](thumb-up-filled.svg) | `thumb-up-filled.svg` | Reaction (minimal-dark) | 04: 610, 595, 32 x 32 | 32 x 32 | 2 |
| ![](thumb-up-emoji.svg) | `thumb-up-emoji.svg` | Reaction (classic themes) | 01: 610, 595, 32 x 32 | 32 x 32 | 1.2 |
| ![](check-double.svg) | `check-double.svg` | Delivered/read receipt | 03: 1518, 297, 36 x 36 | 36 x 36 | 2.5 |
| ![](plus.svg) | `plus.svg` | Composer: attach | 03: 530, 914, 42 x 42 | 42 x 42 | 2.44 |
| ![](smile.svg) | `smile.svg` | Composer: emoji | 03: 584, 914, 44 x 44 | 44 x 44 | 2.44 |
| ![](code.svg) | `code.svg` | Composer: code block | 03: 1410, 912, 48 x 48 | 48 x 48 | 2.6 |
| ![](avatar-fuel-pump.svg) | `avatar-fuel-pump.svg` | Avatar: Abastevo Dev | 03: 508, 8, 70 x 70 | 70 x 70 | 2.49 |
| ![](avatar-code.svg) | `avatar-code.svg` | Avatar: code group | 03: 98, 726, 72 x 72 | 72 x 72 | 4.05 |
| ![](avatar-z-italic.svg) | `avatar-z-italic.svg` | Avatar: Zaflas | 03: 98, 400, 72 x 72 | 72 x 72 | 2 |
| ![](ts-badge.svg) | `ts-badge.svg` | Code block language badge | 03: 620, 440, 38 x 38 | 38 x 38 | 2.3 |
| ![](doodle-coffee.svg) | `doodle-coffee.svg` | Conversation wallpaper (classic themes) | 02: 1500, 106, 66 x 70 | 66 x 70 | 1.7 |
| ![](doodle-code.svg) | `doodle-code.svg` | Conversation wallpaper (classic themes) | 02: 692, 112, 60 x 46 | 60 x 46 | 1.7 |
| ![](doodle-plane.svg) | `doodle-plane.svg` | Conversation wallpaper (classic themes) | 02: 830, 106, 56 x 50 | 56 x 50 | 1.7 |
| ![](doodle-plane-left.svg) | `doodle-plane-left.svg` | Conversation wallpaper (classic themes) | 02: 1364, 824, 50 x 44 | 50 x 44 | 1.7 |
| ![](doodle-star-large.svg) | `doodle-star-large.svg` | Conversation wallpaper (classic themes) | 02: 550, 824, 42 x 40 | 42 x 40 | 1.7 |
| ![](doodle-star.svg) | `doodle-star.svg` | Conversation wallpaper (classic themes) | 02: 1446, 168, 26 x 28 | 26 x 28 | 1.7 |
| ![](doodle-cursor.svg) | `doodle-cursor.svg` | Conversation wallpaper (classic themes) | 02: 1124, 102, 40 x 48 | 40 x 48 | 1.7 |
| ![](doodle-smile.svg) | `doodle-smile.svg` | Conversation wallpaper (classic themes) | 02: 1200, 136, 54 x 50 | 54 x 50 | 1.7 |
| ![](doodle-rocket.svg) | `doodle-rocket.svg` | Conversation wallpaper (classic themes) | 02: 1464, 356, 60 x 60 | 60 x 60 | 1.7 |
| ![](doodle-rocket-tilt.svg) | `doodle-rocket-tilt.svg` | Conversation wallpaper (classic themes) | 02: 1158, 722, 58 x 52 | 58 x 52 | 1.7 |
| ![](doodle-branch.svg) | `doodle-branch.svg` | Conversation wallpaper (classic themes) | 02: 928, 280, 46 x 50 | 46 x 50 | 1.7 |
| ![](arrow-left.svg) | `arrow-left.svg` | Back, collapsed layout | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](close.svg) | `close.svg` | Close overlay, clear search | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](check.svg) | `check.svg` | Selected option | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](check-single.svg) | `check-single.svg` | Sent receipt | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](clock.svg) | `clock.svg` | Pending receipt | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](alert.svg) | `alert.svg` | Error states, failed send | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](info.svg) | `info.svg` | Notices and honest limits | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](send.svg) | `send.svg` | Composer: send | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](attach.svg) | `attach.svg` | Attachment row in lists | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](image.svg) | `image.svg` | Image attachment | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](document.svg) | `document.svg` | Document attachment | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](document-text.svg) | `document-text.svg` | Text attachment | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](document-sheet.svg) | `document-sheet.svg` | Spreadsheet attachment | none: drawn in the same style | 44 x 44 | 2.1 |
| ![](audio.svg) | `audio.svg` | Audio attachment | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](play.svg) | `play.svg` | Play media | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](pause.svg) | `pause.svg` | Pause media or transfer | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](download.svg) | `download.svg` | Start or resume download | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](upload.svg) | `upload.svg` | Upload transfer | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](retry.svg) | `retry.svg` | Retry transfer, reload code | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](trash.svg) | `trash.svg` | Remove from cache | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](eye.svg) | `eye.svg` | Reveal value | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](eye-off.svg) | `eye-off.svg` | Hide value, privacy blur | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](lock.svg) | `lock.svg` | App lock, encryption notice | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](bell.svg) | `bell.svg` | Notifications | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](bell-off.svg) | `bell-off.svg` | Muted chat | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](moon.svg) | `moon.svg` | Do not disturb | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](palette.svg) | `palette.svg` | Appearance settings | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](globe.svg) | `globe.svg` | Language settings | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](zoom-in.svg) | `zoom-in.svg` | Preview and app zoom in | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](zoom-out.svg) | `zoom-out.svg` | Preview and app zoom out | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](fit-page.svg) | `fit-page.svg` | Preview: fit page | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](chevron-left.svg) | `chevron-left.svg` | Preview: previous page | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](chevron-right.svg) | `chevron-right.svg` | Preview: next page; row disclosure | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](save.svg) | `save.svg` | Preview: save a copy | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](folder.svg) | `folder.svg` | Reveal saved file | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](phone.svg) | `phone.svg` | Voice call | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](call-incoming.svg) | `call-incoming.svg` | Call history: incoming | none: drawn in the same style | 44 x 44 | 2.2 |
| ![](call-outgoing.svg) | `call-outgoing.svg` | Call history: outgoing | none: drawn in the same style | 44 x 44 | 2.2 |
| ![](call-missed.svg) | `call-missed.svg` | Call history: missed | none: drawn in the same style | 44 x 44 | 2.2 |
| ![](call-end.svg) | `call-end.svg` | End call | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](mic-off.svg) | `mic-off.svg` | Muted microphone | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](screen-share.svg) | `screen-share.svg` | Call: share screen | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](user-plus.svg) | `user-plus.svg` | New contact, invite | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](qr-code.svg) | `qr-code.svg` | Pair with QR code | none: drawn in the same style | 44 x 44 | 2.2 |
| ![](laptop.svg) | `laptop.svg` | Linked devices | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](logout.svg) | `logout.svg` | Unlink device | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](store.svg) | `store.svg` | Business section | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](tag.svg) | `tag.svg` | Labels | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](bag.svg) | `bag.svg` | Catalog product | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](receipt.svg) | `receipt.svg` | Orders | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](network.svg) | `network.svg` | Proxy settings | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](keyboard.svg) | `keyboard.svg` | Accessibility and shortcuts | none: drawn in the same style | 44 x 44 | 2.35 |
| ![](announcement.svg) | `announcement.svg` | Announcement channel or group | none: drawn in the same style | 44 x 44 | 2.35 |
<!-- icons:end -->
