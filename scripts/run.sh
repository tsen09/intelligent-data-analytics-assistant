#!/usr/bin/env bash

set -Eeuo pipefail

# ============================================================================
# Kathy - Intelligent Data Analytics Assistant
# Application Startup Script
# ============================================================================

# ----------------------------------------------------------------------------
# Project Paths
# ----------------------------------------------------------------------------

PROJECT_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"

SCRIPTS_DIR="$PROJECT_ROOT/scripts"
export KATHY_CONFIG_DIR="${KATHY_CONFIG_DIR:-$PROJECT_ROOT/backend/config}"

export KATHY_ENV_FILE="${KATHY_ENV_FILE:-$PROJECT_ROOT/.env}"
SETUP_SCRIPT="$SCRIPTS_DIR/setup.sh"

VENV_DIR="$PROJECT_ROOT/backend/.venv"
VENV_PYTHON="$VENV_DIR/bin/python"

# ----------------------------------------------------------------------------
# Shared Terminal Utilities
# ----------------------------------------------------------------------------

source "$SCRIPTS_DIR/lib/common.sh"

# ============================================================================
# Environment Validation & Setup
# ============================================================================

is_setup_complete() {
    [[ -x "$VENV_PYTHON" ]] || return 1
    "$VENV_PYTHON" - >/dev/null 2>&1 <<'PYTHON'
import sys
from importlib.metadata import version
from importlib.util import find_spec

for name in ("kathy-shared", "kathy-harness"):
    version(name)
if sys.version_info < (3, 13) or not all(find_spec(m) for m in ("dotenv", "uvicorn", "kathy.shared.config")):
    sys.exit(1)
PYTHON
}

confirm_setup() {

    printf '\n'
    printf '%bSETUP REQUIRED%b\n' "${YELLOW:-}" "${RESET:-}"
    printf '  Kathy has not been set up yet.\n'
    printf '  You need to configure the project environment before launching it.\n\n'

    if [[ ! -t 0 ]]; then
        log_error "Setup required. Run './kathy.sh setup' first."
        exit 1
    fi

    read -r -p "  Would you like to set up Kathy now? [y/N]: " response

    case "$response" in
        [yY]|[yY][eE][sS])
            printf '\n'
            log_info "Starting Kathy setup..."
            ;;

        *)
            printf '\n'
            log_info "Startup cancelled. Run './kathy.sh setup' when ready."
            exit 0
            ;;
    esac
}

ensure_setup() {

    if is_setup_complete; then
        log_success "Project environment is ready."
        return 0
    fi

    confirm_setup

    if [[ ! -f "$SETUP_SCRIPT" ]]; then
        log_error "Setup script not found: $SETUP_SCRIPT"
        exit 1
    fi

    bash "$SETUP_SCRIPT"

    printf '\n'

    if ! is_setup_complete; then
        log_error "Kathy setup did not complete successfully."
        log_error "Please check the setup logs and try again."
        exit 1
    fi

    log_success "Project environment is ready."
}

# ============================================================================
# Application startup
# ============================================================================

print_banner
ensure_setup

# Resolve explicit relative paths from the caller's directory before changing it.
[[ "$KATHY_CONFIG_DIR" == /* ]] || export KATHY_CONFIG_DIR="$PWD/$KATHY_CONFIG_DIR"
[[ "$KATHY_ENV_FILE" == /* ]] || export KATHY_ENV_FILE="$PWD/$KATHY_ENV_FILE"
cd "$PROJECT_ROOT/backend"

# Replace the shell and then re-exec Python as a normal Uvicorn CLI process.
# This keeps reload workers independent of stdin and preserves signal delivery.
exec "$VENV_PYTHON" - <<'PY'
import os
import sys
import tomllib
from pathlib import Path

from dotenv import load_dotenv

env = os.environ
dotenv = Path(env["KATHY_ENV_FILE"])
if dotenv.is_file():
    load_dotenv(dotenv, override=False, interpolate=False)
elif dotenv != Path.cwd().parent / ".env":
    sys.exit(f"Missing KATHY_ENV_FILE at {dotenv}")

stage = env.get("ENV")
if stage not in {"development", "testing", "staging", "production"}:
    sys.exit("Set ENV to development, testing, staging or production.")

directory = Path(env["KATHY_CONFIG_DIR"])
files = [directory / "base.toml", directory / f"{stage}.toml"]
for path in files:
    if not path.is_file():
        sys.exit(f"Missing Kathy configuration file at {path}")

def bootstrap_options():
    """Read only server options until kathy.shared.config exposes get_settings."""
    options = {}
    for path in files:
        try:
            with path.open("rb") as stream:
                section = tomllib.load(stream).get("application", {})
        except (OSError, ValueError):
            sys.exit(f"Cannot read valid TOML from {path}")
        if not isinstance(section, dict):
            sys.exit(f"Expected [application] in {path}")
        options.update(section)

    def option(key):
        return env.get(f"KATHY_APPLICATION__{key.upper()}", options.get(key))

    host, port, reload = option("host"), option("port"), option("reload")
    if isinstance(port, str) and port.isdecimal():
        port = int(port)
    if isinstance(reload, str):
        reload = {"true": True, "false": False, "1": True, "0": False}.get(reload.lower())
    return host, port, reload

from kathy.shared import config

if hasattr(config, "get_settings"):
    app = config.get_settings().application
    host, port, reload = app.host, app.port, app.reload
else:
    host, port, reload = bootstrap_options()

if not isinstance(host, str) or not host.strip():
    sys.exit("Invalid application.host")
if type(port) is not int or not 1 <= port <= 65535:
    sys.exit("Invalid application.port (expected 1–65535)")
if type(reload) is not bool:
    sys.exit("Invalid application.reload (expected true or false)")

module = env.get("KATHY_APP_MODULE")
if not module:
    module = "app.main:app" if Path("app/main.py").is_file() else "src.main:app"
args = [sys.executable, "-m", "uvicorn", module, "--host", host, "--port", str(port)]
if reload:
    args.append("--reload")
print(f"Starting Kathy | {stage} | {module} | {host}:{port} | reload={reload}", flush=True)
os.execv(sys.executable, args)
PY
