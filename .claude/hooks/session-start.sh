#!/usr/bin/env bash
# RTW SessionStart hook — environment health check.
# Silent if everything is healthy; prints one-line fixes for missing items.
# Designed to be fast (<2s) and never block a session.

set -u

PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(pwd)}"
VENV_PY="$PROJECT_DIR/.venv/bin/python"
warnings=()

# 1. uv
if ! command -v uv >/dev/null 2>&1; then
    warnings+=("uv not installed -> brew install uv")
fi

# 2. .venv in project root
if [ ! -d "$PROJECT_DIR/.venv" ]; then
    warnings+=(".venv missing -> uv sync")
fi

# 3. SERPAPI_API_KEY
if [ -z "${SERPAPI_API_KEY:-}" ]; then
    warnings+=("SERPAPI_API_KEY not set -> add 'export SERPAPI_API_KEY=...' to ~/.zshrc")
fi

# 4. ExpertFlyer credentials (presence only; never reads or prints them).
# The scraper stores them under keyring service "expertflyer.com".
ef_found=0
if command -v security >/dev/null 2>&1; then
    security find-generic-password -s expertflyer.com >/dev/null 2>&1 && ef_found=1
elif [ -x "$VENV_PY" ]; then
    "$VENV_PY" -c "import keyring,sys; sys.exit(0 if keyring.get_password('expertflyer.com','username') else 1)" >/dev/null 2>&1 && ef_found=1
fi
if [ "$ef_found" -ne 1 ]; then
    warnings+=("ExpertFlyer credentials missing -> python3 -m rtw login expertflyer")
fi

# 5. Playwright package in the project venv, plus a downloaded Chromium
if [ -x "$VENV_PY" ]; then
    if ! "$VENV_PY" -c "import playwright" >/dev/null 2>&1; then
        warnings+=("Playwright not installed -> uv sync")
    else
        if [ -n "${PLAYWRIGHT_BROWSERS_PATH:-}" ]; then
            browser_dirs=("$PLAYWRIGHT_BROWSERS_PATH")
        else
            browser_dirs=("$HOME/Library/Caches/ms-playwright" "$HOME/.cache/ms-playwright")
        fi
        chromium_found=0
        for d in "${browser_dirs[@]}"; do
            if ls "$d"/chromium-* >/dev/null 2>&1; then
                chromium_found=1
                break
            fi
        done
        if [ "$chromium_found" -ne 1 ]; then
            warnings+=("Playwright Chromium not downloaded -> uv run playwright install chromium")
        fi
    fi
fi

# Output only if there are warnings
if [ ${#warnings[@]} -gt 0 ]; then
    echo "RTW environment check:"
    for w in "${warnings[@]}"; do
        echo "  - $w"
    done
    echo "Run /rtw-init for guided setup."
fi

exit 0
