#!/usr/bin/env bash
# A backup of everything that can't be made again, to /var/backups/axcenity/<date>.tar.gz
# (root only; the last 14 kept): the Hub's database (a consistent SQLite copy), its uploads
# and settings, the panel's database and .env (its APP_KEY decrypts the panel's secrets),
# and Wings' configuration. Game servers' own files are in /var/lib/pterodactyl/volumes;
# they're large, so copy those separately when you need them.
# Daily: sudo crontab -e, then  30 3 * * * /path/to/deploy/vps/80-backup.sh
. "$(dirname "$0")/lib.sh"
OUT=/var/backups/axcenity
STAMP="$(date -u +%Y%m%d-%H%M%S)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
install -d -m 700 "$OUT"

if [ -f "$HUB_HOME/app/db.sqlite3" ]; then
    sqlite3 "$HUB_HOME/app/db.sqlite3" ".backup '$WORK/hub-db.sqlite3'"
    tar -C "$HUB_HOME" -cf "$WORK/hub-files.tar" media private_media
    cp /etc/axcenity-hub/hub.env "$WORK/hub.env"
fi
if [ -f /var/www/pterodactyl/.env ]; then
    mariadb-dump --single-transaction panel > "$WORK/panel.sql"
    cp /var/www/pterodactyl/.env "$WORK/panel.env"
fi
[ -f /etc/pterodactyl/config.yml ] && cp /etc/pterodactyl/config.yml "$WORK/wings-config.yml"
# The DKIM key (65-local-mail.sh): a new one would mean a new DNS record.
[ -d /etc/opendkim/keys ] && tar -C /etc/opendkim -cf "$WORK/opendkim-keys.tar" keys

tar -C "$WORK" -czf "$OUT/$STAMP.tar.gz" .
chmod 600 "$OUT/$STAMP.tar.gz"
ls -1t "$OUT"/*.tar.gz | tail -n +15 | xargs -r rm -f
echo "Backed up to $OUT/$STAMP.tar.gz ($(du -h "$OUT/$STAMP.tar.gz" | cut -f1)). Copy it off the VPS too."
