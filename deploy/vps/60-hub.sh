#!/usr/bin/env bash
# Step 6: the Axcenity Hub at https://HUB_DOMAIN: its code in /srv/axcenity-hub/app, run by
# the `hub` user under gunicorn (systemd unit axcenity-hub), behind nginx. Writes its
# settings once to /etc/axcenity-hub/hub.env (fresh secret keys; the game-server panel's
# address and keys from 50-axcenity-egg.sh). Safe to run again: it keeps hub.env and the
# database, and brings the code to HUB_REF (as 70-update-hub.sh does).
. "$(dirname "$0")/lib.sh"
need HUB_DOMAIN PANEL_DOMAIN HUB_REPO HUB_REF
ENV_FILE=/etc/axcenity-hub/hub.env
APP="$HUB_HOME/app"
UV="$HUB_HOME/.local/bin/uv"

if [ ! -f "/etc/letsencrypt/live/$HUB_DOMAIN/fullchain.pem" ]; then
    echo "No certificate for $HUB_DOMAIN yet: run 20-certificates.sh first." >&2
    exit 1
fi

say "The hub user and its folders"
id hub >/dev/null 2>&1 || useradd --system --home-dir "$HUB_HOME" --create-home --shell /usr/sbin/nologin hub
install -d -o hub -g hub -m 755 "$HUB_HOME" "$HUB_HOME/media" "$HUB_HOME/staticfiles"
install -d -o hub -g hub -m 700 "$HUB_HOME/private_media"
# nginx serves media/ and staticfiles/ from here: it needs to pass through the home folder.
chmod 755 "$HUB_HOME"

as_hub() { sudo -u hub -H env HOME="$HUB_HOME" UV_CACHE_DIR="$HUB_HOME/.cache/uv" "$@"; }

if [ ! -x "$UV" ]; then
    say "uv (Astral's installer, into the hub user's home)"
    curl -LsSf https://astral.sh/uv/install.sh -o /tmp/uv-install.sh
    as_hub env UV_INSTALL_DIR="$HUB_HOME/.local/bin" UV_NO_MODIFY_PATH=1 sh /tmp/uv-install.sh
    rm -f /tmp/uv-install.sh
fi

say "The code ($HUB_REF from $HUB_REPO)"
if [ ! -d "$APP/.git" ]; then
    as_hub git clone --quiet "$HUB_REPO" "$APP"
fi
as_hub git -C "$APP" fetch --quiet origin "$HUB_REF"
as_hub git -C "$APP" checkout --quiet --detach FETCH_HEAD
as_hub git -C "$APP" log --oneline -1

if [ ! -f "$ENV_FILE" ]; then
    say "The Hub's settings ($ENV_FILE)"
    install -d -m 750 -o root -g hub /etc/axcenity-hub
    install -m 640 -o root -g hub /dev/null "$ENV_FILE"
    SECRET="$(python3 -c 'import secrets; print(secrets.token_urlsafe(64))')"
    FERNET="$(python3 -c 'import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())')"
    PANEL_KEYS=""
    if [ -s /root/pterodactyl-hub-keys.txt ]; then
        PANEL_KEYS="$(cat /root/pterodactyl-hub-keys.txt)"
    else
        echo "No /root/pterodactyl-hub-keys.txt: Game servers stay off until the keys are set." >&2
        PANEL_KEYS=$'PTERODACTYL_APPLICATION_KEY=\nPTERODACTYL_CLIENT_KEY='
    fi
    cat > "$ENV_FILE" <<ENV
# The Axcenity Hub's settings in production (docs/hosting.md; every variable is in
# .env.example and docs/ARCHITECTURE.md#settings). Written by 60-hub.sh; edit, then
# systemctl restart axcenity-hub. Keep this file root:hub 640: it holds secrets.
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=$SECRET
DJANGO_ALLOWED_HOSTS=$HUB_DOMAIN
HUB_PUBLIC_URL=https://$HUB_DOMAIN
DJANGO_BEHIND_PROXY=true
DJANGO_TRUSTED_PROXY_COUNT=1
# Encrypts the keys saved on the Integrations page. Back it up with the database.
SITE_SECRET_KEYS=$FERNET
DJANGO_MEDIA_ROOT=$HUB_HOME/media
DJANGO_PRIVATE_MEDIA_ROOT=$HUB_HOME/private_media
DJANGO_STATIC_ROOT=$HUB_HOME/staticfiles
DJANGO_DEFAULT_FROM_EMAIL="Axcenity Hub <noreply@$HUB_DOMAIN>"
# Email: set a provider on the Integrations page (it wins), or SMTP here.
# DJANGO_EMAIL_HOST=
# DJANGO_EMAIL_PORT=587
# DJANGO_EMAIL_HOST_USER=
# DJANGO_EMAIL_HOST_PASSWORD=
# Quote any value with spaces or < > in it (both bash and systemd read this file).
# Game servers: the Pterodactyl panel on this VPS and its administrator's two keys.
PTERODACTYL_URL=https://$PANEL_DOMAIN
$PANEL_KEYS
ENV
fi

hub_manage() {
    as_hub bash -c 'set -a; . "$1"; set +a; cd "$2"; uv="$3"; shift 3
        exec "$uv" run --frozen --no-dev python manage.py "$@"' _ "$ENV_FILE" "$APP" "$UV" "$@"
}

say "Python and the Hub's packages (uv sync, without the dev tools)"
as_hub bash -c 'cd "$1" && "$2" sync --frozen --no-dev --quiet' _ "$APP" "$UV"

say "The stylesheet, the database, the cache table and the static files"
hub_manage tailwind build
hub_manage migrate --noinput
hub_manage createcachetable
hub_manage collectstatic --noinput --clear -v 0
hub_manage check --deploy --fail-level WARNING
chmod 600 "$APP"/db.sqlite3

say "gunicorn under systemd"
as_hub bash -c 'cd "$1" && "$2" run --frozen --no-dev --with gunicorn==27.0.1 gunicorn --version' _ "$APP" "$UV"
render axcenity-hub.service /etc/systemd/system/axcenity-hub.service
systemctl daemon-reload
systemctl enable axcenity-hub
systemctl restart axcenity-hub

say "nginx for https://$HUB_DOMAIN"
usermod -a -G hub www-data  # to reach gunicorn's socket
render nginx-hub.conf /etc/nginx/sites-available/axcenity-hub.conf
ln -sf /etc/nginx/sites-available/axcenity-hub.conf /etc/nginx/sites-enabled/axcenity-hub.conf
rm -f /etc/nginx/sites-enabled/default
# Behind Cloudflare's proxy, nginx and the Hub see Cloudflare's address unless nginx takes the
# visitor's from CF-Connecting-IP. It trusts that header only from Cloudflare's own ranges, so
# it changes nothing for a name that isn't proxied.
{
    echo "# Visitor addresses behind Cloudflare (https://www.cloudflare.com/ips/). By 60-hub.sh."
    for list in ips-v4 ips-v6; do
        curl -fsS "https://www.cloudflare.com/$list" | grep -v '^$' | sed 's/^/set_real_ip_from /; s/$/;/'
    done
    echo "real_ip_header CF-Connecting-IP;"
} > /etc/nginx/conf.d/cloudflare-real-ip.conf
nginx -t
systemctl restart nginx
sleep 3
# Ask this box's nginx directly: through Cloudflare, a request from a data centre can be
# challenged (403) by Cloudflare's bot protection.
curl -fsS -o /dev/null --resolve "$HUB_DOMAIN:443:127.0.0.1" \
    -w "https://$HUB_DOMAIN/ answered %{http_code}\n" "https://$HUB_DOMAIN/"

cat <<DONE

The Hub: https://$HUB_DOMAIN
Make your superuser (it signs in to the Hub and the admin):
  sudo $HERE/manage.sh createsuperuser
Then sign in, open Integrations, and set the email provider: sign-ups need it to send
their verification email.
DONE
