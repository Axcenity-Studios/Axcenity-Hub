#!/usr/bin/env bash
# Step 2: Let's Encrypt certificates for the Hub, the panel and the node. Every name must
# already point at this VPS (DNS), and port 80 must be open (10-base.sh). certbot renews
# them by itself (its systemd timer) and reloads nginx; Wings is restarted after renewal.
. "$(dirname "$0")/lib.sh"
need HUB_DOMAIN PANEL_DOMAIN NODE_DOMAIN LETSENCRYPT_EMAIL

for name in "$HUB_DOMAIN" "$PANEL_DOMAIN" "$NODE_DOMAIN"; do
    say "Certificate for $name"
    certbot certonly --nginx --non-interactive --agree-tos -m "$LETSENCRYPT_EMAIL" \
        --keep-until-expiring -d "$name"
done

# Wings reads the node's certificate when it starts: restart it after each renewal.
mkdir -p /etc/letsencrypt/renewal-hooks/deploy
cat > /etc/letsencrypt/renewal-hooks/deploy/restart-wings.sh <<'HOOK'
#!/bin/sh
systemctl reload nginx
systemctl is-enabled --quiet wings 2>/dev/null && systemctl restart wings || true
HOOK
chmod 755 /etc/letsencrypt/renewal-hooks/deploy/restart-wings.sh
certbot renew --dry-run

say "Done. Next: 30-pterodactyl-panel.sh"
