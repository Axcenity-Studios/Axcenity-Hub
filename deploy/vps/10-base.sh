#!/usr/bin/env bash
# Step 1: the base system. Updates, automatic security updates, the firewall, nginx,
# certbot and Docker (Wings runs game servers in it). Safe to run again.
. "$(dirname "$0")/lib.sh"
need PUBLIC_IP GAME_PORT_FIRST GAME_PORT_LAST

. /etc/os-release
if [ "$ID" != "ubuntu" ] || { [ "$VERSION_ID" != "24.04" ] && [ "$VERSION_ID" != "26.04" ]; }; then
    echo "These scripts are written for Ubuntu 24.04 or 26.04 (this is $PRETTY_NAME)." >&2
    echo "On 26.04 the panel step takes PHP 8.3 from packages.sury.org." >&2
    exit 1
fi

say "Updating the system"
apt-get update -q
apt-get -y -q upgrade
apt-get -y -q install ca-certificates curl gnupg tar unzip git gettext-base python3 \
    ufw nginx certbot python3-certbot-nginx unattended-upgrades sqlite3
dpkg-reconfigure -f noninteractive unattended-upgrades

say "Firewall: SSH, the web, Wings, SFTP and the game ports"
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw allow 8080/tcp   # Wings' API and the console's websocket (HTTPS)
ufw allow 2022/tcp   # Wings' SFTP
ufw allow "${GAME_PORT_FIRST}:${GAME_PORT_LAST}/udp"
ufw allow "${GAME_PORT_FIRST}:${GAME_PORT_LAST}/tcp"
ufw --force enable
ufw status verbose

if ! command -v docker >/dev/null; then
    say "Docker (Docker's own install script, as Pterodactyl's docs say)"
    curl -fsSL https://get.docker.com -o /tmp/get-docker.sh
    CHANNEL=stable sh /tmp/get-docker.sh
    rm -f /tmp/get-docker.sh
fi
systemctl enable --now docker

say "Done. Next: 20-certificates.sh"
