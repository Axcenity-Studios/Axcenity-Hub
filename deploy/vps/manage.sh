#!/usr/bin/env bash
# Run a Hub management command with its production settings, as the hub user:
#   sudo deploy/vps/manage.sh createsuperuser
. "$(dirname "$0")/lib.sh"
exec sudo -u hub -H env HOME="$HUB_HOME" UV_CACHE_DIR="$HUB_HOME/.cache/uv" bash -c \
    'set -a; . /etc/axcenity-hub/hub.env; set +a; cd "$0/app"; exec "$0/.local/bin/uv" run --frozen --no-dev python manage.py "$@"' \
    "$HUB_HOME" "$@"
