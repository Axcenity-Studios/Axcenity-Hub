#!/usr/bin/env bash
# Step 4: Wings on this VPS as the panel's one node, over HTTPS at NODE_DOMAIN:8080, with
# the game ports as its allocations and the Hub's address allowed to open the console.
# Run after 30-pterodactyl-panel.sh. Safe to run again (it keeps the node it made).
. "$(dirname "$0")/lib.sh"
need HUB_DOMAIN NODE_DOMAIN PUBLIC_IP GAME_PORT_FIRST GAME_PORT_LAST NODE_MEMORY_MIB NODE_DISK_MIB
PANEL=/var/www/pterodactyl
artisan() { sudo -u www-data HOME=/tmp php "$PANEL/artisan" "$@"; }

if [ ! -f "/etc/letsencrypt/live/$NODE_DOMAIN/fullchain.pem" ]; then
    echo "No certificate for $NODE_DOMAIN yet: run 20-certificates.sh first." >&2
    exit 1
fi

say "The Wings binary"
mkdir -p /etc/pterodactyl /var/run/wings
curl -fsSL -o /usr/local/bin/wings \
    "https://github.com/pterodactyl/wings/releases/latest/download/wings_linux_$([ "$(uname -m)" = x86_64 ] && echo amd64 || echo arm64)"
chmod u+x /usr/local/bin/wings
wings version

NODE_ID="$(mariadb -N -e "SELECT id FROM panel.nodes WHERE fqdn = '$NODE_DOMAIN' LIMIT 1")"
if [ -z "$NODE_ID" ]; then
    say "A location and the node"
    LOCATION_ID="$(mariadb -N -e "SELECT id FROM panel.locations WHERE short = 'vps' LIMIT 1")"
    if [ -z "$LOCATION_ID" ]; then
        artisan p:location:make -n --short=vps --long="OVH VPS"
        LOCATION_ID="$(mariadb -N -e "SELECT id FROM panel.locations WHERE short = 'vps' LIMIT 1")"
    fi
    artisan p:node:make -n --name="vps" --description="This VPS" --locationId="$LOCATION_ID" \
        --fqdn="$NODE_DOMAIN" --public=1 --scheme=https --proxy=0 --maintenance=0 \
        --maxMemory="$NODE_MEMORY_MIB" --overallocateMemory=0 --maxDisk="$NODE_DISK_MIB" \
        --overallocateDisk=0 --uploadSize=100 --daemonListeningPort=8080 \
        --daemonSFTPPort=2022 --daemonBase=/var/lib/pterodactyl/volumes
    NODE_ID="$(mariadb -N -e "SELECT id FROM panel.nodes WHERE fqdn = '$NODE_DOMAIN' LIMIT 1")"
fi

say "Game ports $GAME_PORT_FIRST-$GAME_PORT_LAST on $PUBLIC_IP"
artisan tinker --execute="
\$node = \Pterodactyl\Models\Node::findOrFail($NODE_ID);
\$have = \$node->allocations()->where('ip', '$PUBLIC_IP')->pluck('port')->all();
\$want = array_diff(range($GAME_PORT_FIRST, $GAME_PORT_LAST), \$have);
if (\$want) {
    app(\Pterodactyl\Services\Allocations\AssignmentService::class)->handle(\$node, [
        'allocation_ip' => '$PUBLIC_IP',
        'allocation_ports' => array_map('strval', array_values(\$want)),
    ]);
}
echo count(\$want).' ports added'.PHP_EOL;"

say "Wings' configuration, with the Hub allowed to open the console"
artisan p:node:configuration "$NODE_ID" > /etc/pterodactyl/config.yml.new
python3 - "https://$HUB_DOMAIN" /etc/pterodactyl/config.yml.new <<'PY'
import re, sys
origin, path = sys.argv[1], sys.argv[2]
text = open(path).read()
# The node's own HTTPS (the panel writes the Let's Encrypt paths for its FQDN).
if "enabled: true" not in text.split("ssl:", 1)[1].split("cert:", 1)[0]:
    sys.exit("The node's configuration doesn't have SSL on; was it made with --scheme=https?")
block = f"allowed_origins:\n- {origin}\n"
if re.search(r"^allowed_origins:", text, re.M):
    text = re.sub(r"^allowed_origins:.*(?:\n- .*)*\n?", block, text, flags=re.M)
else:
    text = text.rstrip("\n") + "\n" + block
open(path, "w").write(text)
PY
install -m 600 /etc/pterodactyl/config.yml.new /etc/pterodactyl/config.yml
rm -f /etc/pterodactyl/config.yml.new

install -m 644 "$HERE/templates/wings.service" /etc/systemd/system/wings.service
systemctl daemon-reload
systemctl enable wings
systemctl restart wings
sleep 15
systemctl is-active wings
artisan tinker --execute="
\$node = \Pterodactyl\Models\Node::find($NODE_ID);
print_r(app(\Pterodactyl\Repositories\Wings\DaemonConfigurationRepository::class)->setNode(\$node)->getSystemInformation());" \
    || echo "The panel couldn't reach Wings yet: check 'journalctl -u wings' and the firewall."

say "Done. Next: 50-axcenity-egg.sh"
