#!/usr/bin/env bash
# RTW SessionStart hook — environment health check.
# Silent if everything is healthy; prints one-line fixes for missing items.
# Designed to be fast (<2s) and never block a session.

set -u

PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(pwd)}"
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

# 4. ExpertFlyer keyring entry
if command -v python3 >/dev/null 2>&1; then
    ef_check=$(python3 -c "import keyring; v=keyring.get_password('expertflyer','user'); print('ok' if v else 'missing')" 2>/dev/null)
    if [ "$ef_check" != "ok" ]; then
        warnings+=("ExpertFlyer credentials missing -> python3 -m rtw login expertflyer")
    fi
fi

# 5. Playwright
if command -v python3 >/dev/null 2>&1; then
    if ! python3 -c "import playwright" >/dev/null 2>&1; then
        warnings+=("Playwright not installed -> uv run playwright install chromium")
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
