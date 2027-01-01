#!/usr/bin/env python3
"""Compile docs/design/zazap/strings.tsv into the interface text catalogue.

Interface text is written in Portuguese in the source and looked up by that text, as gettext does,
so the code stays readable and a missing entry still shows something. `Word##context` tells apart
two uses of one word; the context is never shown. `{0}`, `{1}` are values, and a Russian plural is
written `few|many`.

Usage:
  python3 scripts/gen_zazap_strings.py            # rewrite pkg/zazap_ui/catalog.blood
  python3 scripts/gen_zazap_strings.py --check    # fail on a stale table, a gap or untranslated text
  python3 scripts/gen_zazap_strings.py --missing  # list source text that has no entry yet
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / "docs/design/zazap/strings.tsv"
OUT = ROOT / "pkg/zazap_ui/catalog.blood"
LANGUAGES = ["pt-BR", "en", "es", "fr", "de", "it", "ru"]
# Demonstration content is what people wrote, not interface text. The others hold file-format names,
# font names, command-line help and the names of the languages themselves.
SKIP = {
    "data.blood", "demo_files.blood", "demo_sections.blood", "synthetic.blood", "catalog.blood", "icon_paths.blood",
    "icons.blood", "script.blood", "pdf.blood", "rich.blood", "syntax.blood", "main.blood",
}
WORDS = re.compile(r"[A-Za-zÀ-ÿ]{2,}")
# Text given to the catalogue by name always needs an entry, even a single lower-case word.
ASKED = re.compile(r'\b(?:say|say_with|tr|tr_with|tr_when)\((?:[^()"]|\([^()"]*\))*$')


def sources(skip: set[str]) -> list[Path]:
    out = []
    for folder in ("apps/zazap-ui", "pkg/zazap_ui"):
        for path in sorted((ROOT / folder).glob("*.blood")):
            if path.name not in skip and not path.name.endswith("_tests.blood"):
                out.append(path)
    return out


def strings(code: str) -> list[tuple[str, int]]:
    """String literals of one line with where each starts, those inside `${...}` included."""
    found: list[tuple[str, int]] = []
    at = 0
    while at < len(code):
        if code.startswith("//", at):
            break
        if code[at] != '"':
            at += 1
            continue
        start = at
        at += 1
        text = ""
        while at < len(code) and code[at] != '"':
            if code[at] == "\\":
                text += code[at : at + 2]
                at += 2
            elif code.startswith("${", at):
                depth, end = 1, at + 2
                while end < len(code) and depth:
                    c = code[end]
                    if c == '"':
                        end += len(inner_span(code[end:]))
                        continue
                    depth += (c == "{") - (c == "}")
                    end += 1
                found += [(t, at + 2 + o) for t, o in strings(code[at + 2 : end - 1])]
                text += "${}"
                at = end
            else:
                text += code[at]
                at += 1
        at += 1
        found.append((text, start))
    return found


def inner_span(code: str) -> str:
    """The literal at the start of `code`, quotes and nested `${...}` included."""
    at = 1
    while at < len(code) and code[at] != '"':
        if code[at] == "\\":
            at += 2
        elif code.startswith("${", at):
            depth, at = 1, at + 2
            while at < len(code) and depth:
                if code[at] == '"':
                    at += len(inner_span(code[at:]))
                    continue
                depth += (code[at] == "{") - (code[at] == "}")
                at += 1
        else:
            at += 1
    return code[: at + 1]


def literals(skip: set[str]) -> dict[str, tuple[str, bool]]:
    """Every string a person could see: where it is, and whether the catalogue is asked for it."""
    found: dict[str, tuple[str, bool]] = {}
    for path in sources(skip):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for text, start in strings(line):
                asked = bool(ASKED.search(line[:start])) and bool(WORDS.search(text))
                before = found.get(text)
                found[text] = (before[0] if before else f"{path.relative_to(ROOT)}:{number}", asked or bool(before and before[1]))
    return found


def is_prose(text: str) -> bool:
    plain = text.replace("${}", " ")
    if not WORDS.search(plain):
        return False
    return bool(re.search(r"[À-ÿ]", plain) or re.match(r"\s*[A-ZÀ-Þ][a-zà-ÿ]", plain) or re.search(r"[a-zà-ÿ] [a-zà-ÿA-Z]", plain))


def load() -> tuple[dict[str, list[str]], set[str]]:
    rows: dict[str, list[str]] = {}
    fixed: set[str] = set()
    for number, line in enumerate(TABLE.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        cells = line.split("\t")
        if cells[0] == "=":
            fixed.add(cells[1])
            continue
        if len(cells) != len(LANGUAGES):
            sys.exit(f"strings.tsv:{number}: {len(cells)} columns instead of {len(LANGUAGES)}: {cells[0]}")
        if cells[0] in rows:
            sys.exit(f"strings.tsv:{number}: repeated entry: {cells[0]}")
        rows[cells[0]] = cells
    return rows, fixed


def problems(rows: dict[str, list[str]], fixed: set[str]) -> list[str]:
    out = []
    seen = literals(SKIP)
    # A day before an hour (`Ontem, 09:22`) is translated on its own, and the demonstration writes it.
    used = {part for text in literals({"catalog.blood"}) for part in (text, text.split(", ")[0])}
    for key, cells in rows.items():
        want = sorted(re.findall(r"\{\d\}", key))
        for language, text in zip(LANGUAGES[1:], cells[1:]):
            if not text.strip():
                out.append(f"no {language} text: {key}")
            for form in text.split("|") if language == "ru" else [text]:
                if sorted(re.findall(r"\{\d\}", form)) != want:
                    out.append(f"{language} values differ: {key} -> {text}")
        if key not in used:
            out.append(f"not used in the source: {key}")
    for text in fixed:
        if text not in used:
            out.append(f"fixed text not used in the source: {text}")
    for text, (where, asked) in seen.items():
        if (asked or is_prose(text)) and text not in rows and text not in fixed:
            out.append(f"{where}: no translation: {text}")
    return out


def quote(text: str) -> str:
    return '"' + text + '"'


def render(rows: dict[str, list[str]]) -> str:
    keys = sorted(rows, key=lambda k: k.encode("utf-8"))
    out = [
        "/// Generated by scripts/gen_zazap_strings.py from docs/design/zazap/strings.tsv. Do not edit.",
        "namespace zazap_ui",
        "",
        f"pub const CATALOG_SIZE: u64 = {len(keys)}u64",
        "",
    ]
    names = ["CATALOG_KEYS", "CATALOG_EN", "CATALOG_ES", "CATALOG_FR", "CATALOG_DE", "CATALOG_IT", "CATALOG_RU"]
    for column, name in enumerate(names):
        out.append(f"const {name}: [str; {len(keys)}] = [")
        out += [f"    {quote(rows[k][column])}," for k in keys]
        out += ["]", ""]
    return "\n".join(out)


def main() -> int:
    rows, fixed = load()
    if "--missing" in sys.argv:
        for text, (where, asked) in literals(SKIP).items():
            if (asked or is_prose(text)) and text not in rows and text not in fixed:
                print(f"{where}\t{text}")
        return 0
    text = render(rows)
    if "--check" in sys.argv:
        found = problems(rows, fixed)
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            found.append("catalog.blood is stale: run scripts/gen_zazap_strings.py")
        print("\n".join(found) if found else f"ok: {len(rows)} entries in {len(LANGUAGES)} languages")
        return 1 if found else 0
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(rows)} entries")
    return 0


sys.exit(main())
