#!/usr/bin/env bash
# Step 3: Pterodactyl's panel at https://PANEL_DOMAIN, following its install guide for
# Ubuntu 24.04 or 26.04: PHP 8.3, MariaDB, Redis, Composer, the queue worker and the scheduler.
# Makes the first administrator with a random password in /root/pterodactyl-admin.txt.
# Run once; to update the panel later, follow Pterodactyl's own update guide.
. "$(dirname "$0")/lib.sh"
need PANEL_DOMAIN PANEL_ADMIN_EMAIL PANEL_ADMIN_USERNAME
PANEL=/var/www/pterodactyl

if [ -f "$PANEL/.env" ]; then
    echo "The panel is already installed in $PANEL; nothing to do." >&2
    exit 0
fi
if [ ! -f "/etc/letsencrypt/live/$PANEL_DOMAIN/fullchain.pem" ]; then
    echo "No certificate for $PANEL_DOMAIN yet: run 20-certificates.sh first." >&2
    exit 1
fi

. /etc/os-release
if [ "$VERSION_ID" != "24.04" ] && [ ! -f /etc/apt/sources.list.d/php.sources ]; then
    # Pterodactyl needs PHP 8.2 or 8.3; Ubuntu 26.04 ships 8.5. Sury's repository builds 8.3
    # for it (the LAN test box runs this way).
    say "PHP 8.3 from packages.sury.org (Ubuntu $VERSION_ID ships a newer PHP)"
    curl -fsSL https://packages.sury.org/debsuryorg-archive-keyring.deb -o /tmp/debsuryorg.deb
    dpkg -i /tmp/debsuryorg.deb
    rm -f /tmp/debsuryorg.deb
    cat > /etc/apt/sources.list.d/php.sources <<SRC
Types: deb
URIs: https://packages.sury.org/php/
Suites: $VERSION_CODENAME
Components: main
Signed-By: /usr/share/keyrings/debsuryorg-archive-keyring.gpg
SRC
    apt-get update -q
fi

say "PHP 8.3, MariaDB and Redis"
apt-get -y -q install php8.3 php8.3-common php8.3-cli php8.3-gd php8.3-mysql php8.3-mbstring \
    php8.3-bcmath php8.3-xml php8.3-fpm php8.3-curl php8.3-zip mariadb-server redis-server
systemctl enable --now mariadb redis-server php8.3-fpm
if ! command -v composer >/dev/null; then
    curl -fsSL https://getcomposer.org/installer -o /tmp/composer-setup.php
    php /tmp/composer-setup.php --install-dir=/usr/local/bin --filename=composer
    rm -f /tmp/composer-setup.php
fi

say "The database"
install -m 600 /dev/null /root/.pterodactyl-db-password
DB_PASSWORD="$(openssl rand -hex 24)"
echo "$DB_PASSWORD" > /root/.pterodactyl-db-password
mariadb <<SQL
CREATE USER IF NOT EXISTS 'pterodactyl'@'127.0.0.1' IDENTIFIED BY '$DB_PASSWORD';
ALTER USER 'pterodactyl'@'127.0.0.1' IDENTIFIED BY '$DB_PASSWORD';
CREATE DATABASE IF NOT EXISTS panel;
GRANT ALL PRIVILEGES ON panel.* TO 'pterodactyl'@'127.0.0.1' WITH GRANT OPTION;
FLUSH PRIVILEGES;
SQL

say "The panel's files"
mkdir -p "$PANEL"
cd "$PANEL"
curl -fsSL -o panel.tar.gz https://github.com/pterodactyl/panel/releases/latest/download/panel.tar.gz
tar -xzf panel.tar.gz && rm panel.tar.gz
chmod -R 755 storage/* bootstrap/cache/
cp .env.example .env
COMPOSER_ALLOW_SUPERUSER=1 composer install --no-dev --optimize-autoloader --no-interaction
php artisan key:generate --force

say "Its settings: HTTPS address, Redis, the database; telemetry off, mail to the log for now"
php artisan p:environment:setup -n --new-salt --author="$PANEL_ADMIN_EMAIL" \
    --url="https://$PANEL_DOMAIN" --timezone=UTC --cache=redis --session=redis --queue=redis \
    --redis-host=127.0.0.1 --redis-pass= --redis-port=6379 --settings-ui=true --telemetry=false
php artisan p:environment:database -n --host=127.0.0.1 --port=3306 --database=panel \
    --username=pterodactyl --password="$DB_PASSWORD"
# The setup command doesn't always write the telemetry answer; say it plainly.
sed -i 's/^PTERODACTYL_TELEMETRY_ENABLED=.*/PTERODACTYL_TELEMETRY_ENABLED=false/' .env
grep -q '^PTERODACTYL_TELEMETRY_ENABLED=' .env || echo 'PTERODACTYL_TELEMETRY_ENABLED=false' >> .env
sed -i 's/^MAIL_MAILER=.*/MAIL_MAILER=log/' .env
php artisan migrate --seed --force

say "The first administrator"
ADMIN_PASSWORD="Ax$(openssl rand -base64 24 | tr -d '/+=' | cut -c1-18)9"
php artisan p:user:make -n --email="$PANEL_ADMIN_EMAIL" --username="$PANEL_ADMIN_USERNAME" \
    --name-first=Axcenity --name-last=Admin --password="$ADMIN_PASSWORD" --admin=1
install -m 600 /dev/null /root/pterodactyl-admin.txt
printf 'Pterodactyl panel https://%s\nusername: %s\nemail: %s\npassword: %s\n' \
    "$PANEL_DOMAIN" "$PANEL_ADMIN_USERNAME" "$PANEL_ADMIN_EMAIL" "$ADMIN_PASSWORD" \
    > /root/pterodactyl-admin.txt
chown -R www-data:www-data "$PANEL"

say "The scheduler (cron) and the queue worker"
( crontab -l 2>/dev/null | grep -v 'pterodactyl/artisan schedule:run' || true
  echo "* * * * * php $PANEL/artisan schedule:run >> /dev/null 2>&1" ) | crontab -
install -m 644 "$HERE/templates/pteroq.service" /etc/systemd/system/pteroq.service
systemctl daemon-reload
systemctl enable --now pteroq

say "nginx for https://$PANEL_DOMAIN"
render nginx-panel.conf /etc/nginx/sites-available/pterodactyl.conf
ln -sf /etc/nginx/sites-available/pterodactyl.conf /etc/nginx/sites-enabled/pterodactyl.conf
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx

cat <<DONE

Panel: https://$PANEL_DOMAIN
Admin login: /root/pterodactyl-admin.txt (root only). Change the password after signing in.
APP_KEY backup: copy the APP_KEY line of $PANEL/.env somewhere safe off this server;
without it the panel's encrypted data can't be read.

Next: 40-wings.sh
DONE
