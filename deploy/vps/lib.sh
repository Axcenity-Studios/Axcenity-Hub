# Shared by the VPS scripts: run as root, read settings.env, render templates.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ "$(id -u)" -ne 0 ]; then
    echo "Run this as root (sudo $0)." >&2
    exit 1
fi

if [ ! -f "$HERE/settings.env" ]; then
    echo "Copy settings.env.example to settings.env and fill it in first." >&2
    exit 1
fi
set -a
# shellcheck source=/dev/null
. "$HERE/settings.env"
set +a

need() {
    for name in "$@"; do
        if [ -z "${!name:-}" ] || [[ "${!name}" == *example.com* ]] || [[ "${!name}" == "203.0.113."* ]]; then
            echo "Set $name in settings.env (it's empty or still the example)." >&2
            exit 1
        fi
    done
}

# render TEMPLATE DEST: fill in ${VARS} from settings.env (and the script's exports),
# leaving nginx's own $variables alone.
render() {
    local vars
    vars='${HUB_DOMAIN} ${PANEL_DOMAIN} ${NODE_DOMAIN} ${HUB_HOME} ${HUB_SOCKET}'
    envsubst "$vars" < "$HERE/templates/$1" > "$2"
}

say() { printf '\n==> %s\n' "$*"; }

export DEBIAN_FRONTEND=noninteractive
HUB_HOME=/srv/axcenity-hub
HUB_SOCKET=/run/axcenity-hub/gunicorn.sock
export HUB_HOME HUB_SOCKET
