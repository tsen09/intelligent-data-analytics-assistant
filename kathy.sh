#!/usr/bin/env bash
# ============================================================================
# Kathy | Intelligent Data Analytics Assistant
# ============================================================================
set -Eeuo pipefail

PROJECT_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS_DIR="$PROJECT_ROOT/scripts"
SETUP_SCRIPT="$SCRIPTS_DIR/setup.sh"
RUN_SCRIPT="$SCRIPTS_DIR/run.sh"
UNINSTALL_SCRIPT="$SCRIPTS_DIR/uninstall.sh"

if [[ ! -r "$SCRIPTS_DIR/lib/common.sh" ]]; then
    printf 'Kathy requires %s\n' "$SCRIPTS_DIR/lib/common.sh" >&2
    exit 1
fi
source "$SCRIPTS_DIR/lib/common.sh"

show_help() {
    print_banner
    printf '%bUSAGE%b\n' "${BOLD:-}" "${RESET:-}"
    cat <<'HELP'
  ./kathy.sh <command> [options]

COMMANDS
  setup      -s, --setup                Install backend and local packages
  run        --run                      Start Kathy using ENV
  remove     -r, --remove               Uninstall Kathy
  uninstall  --uninstall                Alias for remove
  version    -v, --version              Show the backend project version
  help       -h, --help                 Show this help

OPTIONS
  -y, --yes    Skip the CLI confirmation for remove or uninstall only

EXAMPLES
  bash kathy.sh setup
  ./kathy.sh run
  ENV=testing ./kathy.sh run
  KATHY_APPLICATION__PORT=9000 ./kathy.sh run
  ./kathy.sh remove

ENV can be development, testing, staging or production.
Process variables take precedence over the root .env file.
HELP
}

usage_error() {
    printf '%s\nRun ./kathy.sh help for usage.\n' "$1" >&2
    exit 2
}

# Only touch known entry points. Explicit Bash dispatch also works on
# read-only checkouts where the execute bit cannot be restored.
prepare_permissions() {
    local file
    for file in "$@"; do
        if [[ -f "$file" && ! -L "$file" && ! -x "$file" ]]; then
            if ! chmod u+x -- "$file"; then
                printf 'Could not set execute permission on %s. Use bash to launch it.\n' "$file" >&2
            fi
        fi
    done
}

execute_script() {
    local script="$1"
    if [[ ! -f "$script" || ! -r "$script" ]]; then
        log_error "Missing or unreadable script: $script" >&2
        exit 1
    fi
    prepare_permissions "$script"
    exec bash "$script"
}

show_version() {
    local metadata="$PROJECT_ROOT/backend/pyproject.toml" python
    if [[ ! -r "$metadata" ]]; then
        log_error "Cannot read $metadata" >&2
        exit 1
    fi
    for python in "$PROJECT_ROOT/backend/.venv/bin/python" python3.13 python3 python; do
        if "$python" -c 'import tomllib' >/dev/null 2>&1; then
            "$python" - "$metadata" <<'PY'
import sys
import tomllib

try:
    with open(sys.argv[1], "rb") as stream:
        version = tomllib.load(stream)["project"]["version"]
except (OSError, ValueError, KeyError, TypeError):
    sys.exit("Cannot read a static [project].version from backend/pyproject.toml.")
print(f"Kathy v{version}")
PY
            return
        fi
    done
    log_error "Version lookup requires Python 3.11+. Run bash kathy.sh setup first." >&2
    exit 1
}

confirm_uninstallation() {
    local response
    if [[ ! -t 0 ]]; then
        log_error "Interactive confirmation required. Use remove --yes to proceed." >&2
        exit 1
    fi
    printf '%bWARNING%b\nThis will uninstall Kathy and remove its local environment.\n' \
        "${YELLOW:-}" "${RESET:-}"
    if read -r -p 'Continue? [y/N] ' response; then
        case "$response" in
            y|Y|[Yy][Ee][Ss]) return 0 ;;
        esac
    fi
    log_info "Uninstallation cancelled."
    exit 0
}

main() {
    local action="${1-help}"
    if (( $# )); then shift; fi
    case "$action" in
        remove|--remove|-r|uninstall|--uninstall)
            if (( $# == 0 )); then
                confirm_uninstallation
            elif [[ $# != 1 || ( "$1" != --yes && "$1" != -y ) ]]; then
                usage_error "Uninstall accepts only -y or --yes."
            fi
            execute_script "$UNINSTALL_SCRIPT"
            ;;
        setup|--setup|-s)
            (( $# == 0 )) || usage_error "Setup takes no additional arguments."
            prepare_permissions "$PROJECT_ROOT/kathy.sh" "$RUN_SCRIPT" "$UNINSTALL_SCRIPT"
            execute_script "$SETUP_SCRIPT"
            ;;
        run|--run)
            (( $# == 0 )) || usage_error "Run takes no arguments. Set ENV before the command."
            execute_script "$RUN_SCRIPT"
            ;;
        help|--help|-h)
            (( $# == 0 )) || usage_error "Help takes no arguments."
            show_help
            ;;
        version|--version|-v)
            (( $# == 0 )) || usage_error "Version takes no arguments."
            show_version
            ;;
        *) usage_error "Unknown command: $action" ;;
    esac
}

main "$@"
