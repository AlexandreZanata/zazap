#!/usr/bin/env python3
"""Dependabol: watch official Blood language resources and open a GitHub issue on any change.

Official resources monitored:
  * https://github.com/anomalyco/blood releases
  * https://github.com/anomalyco/blood tags
  * https://github.com/anomalyco/blood main branch commits
  * https://blood-lang.org/install.sh (official installer script checksum)

The last observed fingerprint is stored as a hidden marker in the latest issue labelled `dependabol`.
On the first run a baseline issue is created; on any subsequent change a new issue is opened with
the changed releases/tags/commits and a reminder to run `blood pkg update` / review the language.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

UPSTREAM = os.environ.get("DEPENDABOL_UPSTREAM", "anomalyco/blood")
SITE = os.environ.get("DEPENDABOL_SITE", "https://blood-lang.org/install.sh")
MARKER_RE = re.compile(r"<!-- dependabol-state (\{.*?\}) -->", re.S)
LABELS = ["dependabol", "dependencies"]


def get_json(url: str, token: str, method: str = "GET", payload: dict | None = None):
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "dependabol-agent")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read().decode("utf-8")
        return json.loads(body) if body else None


def get_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "dependabol-agent"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_state(token: str) -> dict:
    api = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
    base = f"{api}/repos/{UPSTREAM}"
    releases = get_json(f"{base}/releases?per_page=10", token)
    tags = get_json(f"{base}/tags?per_page=10", token)
    commits = get_json(f"{base}/commits?per_page=10", token)
    site = ""
    try:
        site = hashlib.sha256(get_text(SITE).encode("utf-8", errors="replace")).hexdigest()
    except Exception as exc:  # official site may be unreachable; record error text fingerprint
        site = f"unreachable:{type(exc).__name__}"
    state = {
        "upstream": UPSTREAM,
        "releases": [
            {"tag": r.get("tag_name"), "name": r.get("name"), "published_at": r.get("published_at"), "url": r.get("html_url")}
            for r in releases[:5]
        ],
        "tags": [{"name": t.get("name"), "sha": (t.get("commit") or {}).get("sha")} for t in tags[:10]],
        "commits": [
            {
                "sha": c.get("sha"),
                "message": (c.get("commit") or {}).get("message", "").splitlines()[0],
                "url": c.get("html_url"),
                "date": ((c.get("commit") or {}).get("committer") or {}).get("date"),
            }
            for c in commits[:10]
        ],
        "site_install_sha256": site,
        "observed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    canonical = json.dumps({k: state[k] for k in ("upstream", "releases", "tags", "commits", "site_install_sha256")}, sort_keys=True)
    state["fingerprint"] = hashlib.sha256(canonical.encode()).hexdigest()
    return state


def ensure_labels(api: str, repo: str, token: str):
    for label in LABELS:
        try:
            get_json(f"{api}/repos/{repo}/labels", token, "POST", {"name": label, "color": "1d76db", "description": "Blood official resource watch"})
        except urllib.error.HTTPError as exc:
            if exc.code != 422:
                raise


def latest_state(api: str, repo: str, token: str):
    # Search issues in the target repository (open or closed) with the dependabol label.
    url = f"{api}/repos/{repo}/issues?state=all&labels=dependabol&per_page=20&sort=created&direction=desc"
    issues = get_json(url, token) or []
    for issue in issues:
        if "pull_request" in issue:
            continue
        m = MARKER_RE.search(issue.get("body") or "")
        if not m:
            continue
        try:
            return issue, json.loads(m.group(1))
        except json.JSONDecodeError:
            continue
    return None, None


def build_body(state: dict, prev: dict | None, baseline: bool) -> str:
    lines = []
    marker = json.dumps(state, separators=(",", ":"))
    lines.append(f"<!-- dependabol-state {marker} -->")
    if baseline:
        lines.append("## Dependabol baseline\n")
        lines.append(f"Initial watch of official Blood resources (`{UPSTREAM}` + `{SITE}`).")
    else:
        lines.append("## Blood language change detected\n")
        lines.append(f"Dependabol observed a change in the official Blood resources since the previous snapshot (`{prev.get('fingerprint', '?')[:12]}` -> `{state['fingerprint'][:12]}`).")
    lines.append("")
    releases = state.get("releases") or []
    if releases:
        lines.append("### Latest releases")
        for r in releases:
            lines.append(f"- `{r.get('tag')}` — {r.get('name') or ''} ({r.get('published_at') or 'n/a'}) {r.get('url') or ''}")
        lines.append("")
    lines.append("### Recent tags")
    lines.append(", ".join(f"`{t.get('name')}`" for t in (state.get("tags") or [])) or "(none)")
    lines.append("")
    lines.append("### Recent main commits")
    for c in (state.get("commits") or [])[:8]:
        lines.append(f"- `{str(c.get('sha'))[:10]}` {c.get('message')} ({c.get('date') or 'n/a'}) {c.get('url') or ''}")
    lines.append("")
    lines.append(f"Official installer snapshot SHA-256: `{state.get('site_install_sha256')}`")
    lines.append("")
    lines.append("### Action\n")
    lines.append("- Review upstream release/API changes and the migration guide (`blood toolchain install <ver>` / `blood pkg update` when appropriate).")
    lines.append("- Update `package.lock`, run `blood check && blood test && blood lint`, and update docs/changelog if the language surface changed.")
    lines.append("- This issue was created automatically by Dependabol (`.github/workflows/dependabol.yml`).")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    token = os.environ.get("GITHUB_TOKEN", "")
    repo = os.environ.get("GITHUB_REPOSITORY", "AlexandreZanata/zazap")
    api = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
    state = fetch_state(token)
    prev_issue, prev_state = latest_state(api, repo, token)
    if prev_state and prev_state.get("fingerprint") == state.get("fingerprint"):
        print(json.dumps({"changed": False, "fingerprint": state["fingerprint"], "upstream": UPSTREAM}))
        return 0
    baseline = prev_state is None
    body = build_body(state, prev_state, baseline)
    latest_tag = (state["releases"][0].get("tag") if state["releases"] else "no-release")
    title = (
        f"[dependabol] baseline Blood watch ({latest_tag})"
        if baseline
        else f"[dependabol] Blood official change detected ({latest_tag})"
    )
    if args.dry_run:
        print(json.dumps({"changed": True, "baseline": baseline, "fingerprint": state["fingerprint"], "title": title, "body_preview": body[:1200]}, indent=2))
        return 0
    if not token:
        print("dependabol: GITHUB_TOKEN is required outside --dry-run", file=sys.stderr)
        return 2
    ensure_labels(api, repo, token)
    issue = get_json(
        f"{api}/repos/{repo}/issues",
        token,
        "POST",
        {"title": title, "body": body, "labels": LABELS},
    )
    print(json.dumps({"changed": True, "baseline": baseline, "issue": issue.get("html_url"), "fingerprint": state["fingerprint"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
