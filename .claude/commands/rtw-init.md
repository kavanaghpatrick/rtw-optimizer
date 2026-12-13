---
description: First-time credential & environment setup
allowed-tools: Bash, Read, Write, Edit
model: sonnet
---

Walk the user through first-time setup of the RTW Optimizer environment. Check each prerequisite in turn, report status with a checkmark/cross, and offer to fix anything missing.

## Steps

Run the checks in parallel where possible, then walk through any fixes interactively.

### 1. Check `uv` is installed

```bash
command -v uv && uv --version
```

If missing: instruct the user to install via `brew install uv` (macOS) or curl install per https://docs.astral.sh/uv/getting-started/installation/.

### 2. Check `.venv` exists and is populated

```bash
test -d .venv && ls .venv/bin/python3 && echo "venv OK"
```

If missing: run `uv sync` from the project root to create it.

### 3. Check `SERPAPI_API_KEY` env var (used by scrape / search / check-nonstop)

```bash
test -n "$SERPAPI_API_KEY" && echo "SERPAPI_API_KEY set (${#SERPAPI_API_KEY} chars)" || echo "SERPAPI_API_KEY missing"
```

If missing: tell the user to obtain a key from https://serpapi.com/ and add `export SERPAPI_API_KEY=...` to `~/.zshrc`, then `source ~/.zshrc`. Without this, `search`, `scrape`, and `check-nonstop` will fail.

### 4. Check ExpertFlyer keyring credentials (used by `verify`, `scan-dates`)

```bash
python3 -c "import keyring; u = keyring.get_password('rtw-expertflyer', 'username'); p = keyring.get_password('rtw-expertflyer', u) if u else None; print(f'EF stored for: {u}' if u and p else 'EF credentials missing')" 2>&1
```

If missing: run `python3 -m rtw login expertflyer` and the user will be prompted for ExpertFlyer username + password. Stored in the macOS keychain.

### 5. Check Playwright browser is installed (used by ExpertFlyer scraper)

```bash
uv run python3 -c "from playwright.sync_api import sync_playwright; p = sync_playwright().start(); b = p.chromium.launch(headless=True); b.close(); p.stop(); print('Playwright chromium OK')" 2>&1
```

If it errors with "Executable doesn't exist": run `uv run playwright install chromium`.

## Output Format

Print a final summary table:

```
RTW Environment Setup
=====================
[OK] uv installed (v0.x.x)
[OK] .venv present
[OK] SERPAPI_API_KEY set
[--] ExpertFlyer credentials NOT set    -> run: python3 -m rtw login expertflyer
[OK] Playwright chromium installed
```

Use `[OK]` for pass, `[--]` for missing-but-fixable. End with the next action the user should take, or "All set -- you're ready to run `/rtw-plan`." if everything passes.
