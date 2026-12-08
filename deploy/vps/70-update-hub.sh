#!/usr/bin/env bash
# Update the Hub to HUB_REF (settings.env): new code, packages, stylesheet, migrations and
# static files, then a restart. Back up first (80-backup.sh). Same steps as 60-hub.sh,
# which keeps hub.env and the database.
exec "$(dirname "$0")/60-hub.sh"
