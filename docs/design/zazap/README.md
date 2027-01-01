# Zazap UI design references

This directory holds the design inputs for the native Zazap UI library and the captures produced by the application itself.

## Contents

- [`references/01-classic-dark.png`](references/01-classic-dark.png) — Clássico escuro (default theme): graphite surfaces, mint accents, petrol-green sent bubbles, subtle doodle wallpaper.
- [`references/02-classic-light.png`](references/02-classic-light.png) — Clássico claro: white/green surfaces, pale mint sent bubbles, soft doodle wallpaper.
- [`references/03-minimal-light.png`](references/03-minimal-light.png) — Minimalista claro: flat white background, black controls and sent bubbles with white text, no wallpaper.
- [`references/04-minimal-dark.png`](references/04-minimal-dark.png) — Minimalista escuro: flat black background, white controls and sent bubbles with black text, no wallpaper.
- [`zazap-tokens.json`](zazap-tokens.json) — role-based color, typography and geometry tokens; the Blood implementation mirrors these values in `pkg/zazap_ui/theme.blood` and resolves colors exclusively by role.
- [`icons/`](icons/README.md) — the 94 SVG sources of every icon, with an index that maps each one to its use and reference crop.
- [`strings.tsv`](strings.tsv) — every interface text in 7 languages; the Portuguese text is the key.
- [`captures/`](captures/) — screenshots rendered by `zazap_ui_app` (never by the reference images): one per theme at the reference size, `responsive/` sizes and zooms, and `screens/` for every other screen.
- [`AUDIT.md`](AUDIT.md) — what the references show, what was fixed, measured comparison, accessibility results and open differences.

## Purpose

The four PNGs are visual design references only. They are not embedded, compiled, installed or used as background images, button slices or click overlays. Every screen is drawn by native Blood code from components, selectable text and vector icons. The PNGs are excluded from the application binary and release packages.

The reference images were copied byte-for-byte (verified with `cmp`) from the supplied `Zazap-UI-Kit.zip`; no recompression or grayscale version was used.

## Capture parameters

- Reference scene: the deterministic “Abastevo Dev” conversation with nine contacts, five messages, the exact TypeScript code block, date pill “Hoje” and the composer.
- Reference image size: 1585×992 px (classic dark original) and 1586×992 px (generated captures). The UI uses logical points at 2× backing scale; 793×496 pt renders to 1586×992 px. A one-pixel width difference is expected from the reference file.
- Theme order and names: `classic-dark`, `classic-light`, `minimal-light`, `minimal-dark`.
- Command used for each capture:

  ```sh
  BLOOD_CC=/tmp/opencode/wgpu-cc blood build --release zazap_ui_app.main -o /tmp/opencode/zazap-ui-demo
  /tmp/opencode/zazap-ui-demo --theme <theme> --ephemeral --screenshot docs/design/zazap/captures/<theme>.png
  python3 bench/capture_zazap_ui.py --binary /tmp/opencode/zazap-ui-demo --out docs/design/zazap/captures
  ```

- Renderer prerequisites on Linux: `wgpu-native v29` headers/library (locally installed under `/usr/local`), Clang 19+, and `blood` 0.0.28. The renderer builds with `UI_LINUX_HAS_WGPU=1`; headless capture uses the same native renderer as the live window via `Runner.open_headless`. Recreate the local compiler wrapper if needed:

  ```sh
  printf '#!/bin/sh\nexec clang-19 -DUI_LINUX_HAS_WGPU=1 "$@"\n' > /tmp/opencode/wgpu-cc
  chmod +x /tmp/opencode/wgpu-cc
  ```
- The `--ephemeral` flag prevents capture runs from reading or writing the user's theme preference.

## Interface texts

Texts are written in Portuguese in the code, `say(s, "Texto")`. To add or change one:

1. Write it in the code, then run `python3 scripts/gen_zazap_strings.py --missing` to see what has no translation.
2. Add a line to `strings.tsv`, with the other six languages.
3. Run `python3 scripts/gen_zazap_strings.py`. `--check` fails while anything is missing or out of date.

## Comparison instructions

Run `python3 bench/compare_zazap_ui.py` for the measured comparison (needs Pillow and NumPy). By eye:

1. Open each `references/*.png` next to the matching `captures/<theme>.png` at 100% zoom.
2. Check geometry first: rail 80 px, sidebar 412 px, header 88 px, rows 84 px (the references vary from 78 to 88), avatars 64 px, composer about 70 px high with 20 px side and 24 px bottom insets (all at 2× = those values halved in logical points).
3. Check content: the nine contacts, the five Abastevo Dev messages and timestamps, the date pill, the exact TypeScript block, copy label and composer hint.
4. In the minimal themes, confirm the UI is black/white/gray except exactly three exceptions: person portrait avatars keep natural colors, the sender name inside bubbles is terracotta (`minimal-light`) or peach (`minimal-dark`), and the code block keeps the blue TS badge plus violet/blue/ochre syntax colors. Group/brand/landscape avatars are grayscale; there is no wallpaper and no green/focus-mode control.
5. Allow minor font rasterization differences (system font stack vs reference) and ±1 px width tolerance. The captures are separate from the references and never consumed by the app.
