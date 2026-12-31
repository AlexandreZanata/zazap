# Dependabol — Blood official resource watcher

Dependabol is the repository's Dependabot-style agent for the Blood language. It runs daily
(`.github/workflows/dependabol.yml`, `0 9 * * *` UTC) and on manual `workflow_dispatch`.

## What it checks

[dependabol.py](../scripts/dependabol.py) reads the official upstream resources:

- releases of `anomalyco/blood` (tag, name, date, URL)
- tags of `anomalyco/blood` (name, commit SHA)
- latest commits on the upstream main branch (SHA, title, date, URL)
- SHA-256 snapshot of the official installer `https://blood-lang.org/install.sh`

The combined fingerprint is stored as a hidden marker in the latest issue labelled `dependabol`.
When the fingerprint changes, the agent opens a new issue with the changed official resources and the
action checklist (`blood pkg update` / toolchain pin review, `blood check && blood test && blood lint`,
docs/changelog update). The first run creates a labelled baseline issue so subsequent changes can be
detected without needing a writable branch on protected `main`.

## Local test

```sh
python3 scripts/dependabol.py --dry-run
```

`--dry-run` fetches the official public resources and prints the would-be issue without creating it.
In Actions, `GITHUB_TOKEN` with `issues: write` is provided automatically by the workflow permissions.
The upstream repository can be overridden with `DEPENDABOL_UPSTREAM` for tests.
