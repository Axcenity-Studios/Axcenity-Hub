#!/usr/bin/env bash
# Optional step 6b: send email from this VPS itself, with no mail provider. Postfix listens
# on 127.0.0.1 only (nothing outside can relay through it), OpenDKIM signs mail From
# MAIL_DOMAIN, and the Hub and the panel hand their mail to it. Incoming mail is untouched:
# the domain's MX records stay wherever they point (Cloudflare Email Routing, for example).
# Safe to run again. Mail from a fresh VPS address can land in spam; a provider on the Hub's
# Integrations page (which wins over this) is the sturdier choice.
#
# DNS it needs (the script prints the exact values at the end):
#   - SPF: the domain's TXT "v=spf1 ..." gains ip4:PUBLIC_IP
#   - DKIM: TXT at <selector>._domainkey.MAIL_DOMAIN
#   - Reverse DNS (PTR) of PUBLIC_IP: MAIL_HOSTNAME, set in the VPS provider's control panel
. "$(dirname "$0")/lib.sh"
need PUBLIC_IP
MAIL_DOMAIN="${MAIL_DOMAIN:-$HUB_DOMAIN}"
MAIL_HOSTNAME="${MAIL_HOSTNAME:-$(hostname -f)}"
MAIL_FROM="${MAIL_FROM:-noreply@$MAIL_DOMAIN}"
MAIL_ADMIN="${MAIL_ADMIN:-$LETSENCRYPT_EMAIL}"
DKIM_SELECTOR="${DKIM_SELECTOR:-vps1}"
need MAIL_DOMAIN MAIL_HOSTNAME MAIL_FROM

say "Postfix (send only, 127.0.0.1) and OpenDKIM"
echo "postfix postfix/main_mailer_type select Internet Site" | debconf-set-selections
echo "postfix postfix/mailname string $MAIL_DOMAIN" | debconf-set-selections
apt-get -y -q install postfix opendkim opendkim-tools
# IPv4 only: mail servers want a matching reverse DNS name, which is set for the IPv4 address.
# No TLS on the loopback listener: the Hub and the panel connect over 127.0.0.1, and the
# snakeoil certificate would fail their checks. Outgoing mail uses TLS when the receiver has it.
postconf -e "myhostname = $MAIL_HOSTNAME" "myorigin = $MAIL_DOMAIN" "mydestination = localhost" \
    "inet_interfaces = loopback-only" "inet_protocols = ipv4" "mynetworks = 127.0.0.0/8" \
    "relayhost =" "smtpd_tls_security_level = none" \
    "smtp_tls_security_level = may" "smtp_tls_loglevel = 1" \
    "milter_default_action = accept" "milter_protocol = 6" \
    "smtpd_milters = inet:127.0.0.1:8891" "non_smtpd_milters = inet:127.0.0.1:8891" \
    "alias_maps = hash:/etc/aliases" "disable_vrfy_command = yes"
if [ -n "$MAIL_ADMIN" ] && ! grep -q '^root:' /etc/aliases; then
    echo "root: $MAIL_ADMIN" >> /etc/aliases
fi
newaliases

KEYS=/etc/opendkim/keys/$MAIL_DOMAIN
mkdir -p "$KEYS"
[ -f "$KEYS/$DKIM_SELECTOR.private" ] ||
    opendkim-genkey -b 2048 -d "$MAIL_DOMAIN" -s "$DKIM_SELECTOR" -D "$KEYS"
echo "$DKIM_SELECTOR._domainkey.$MAIL_DOMAIN $MAIL_DOMAIN:$DKIM_SELECTOR:$KEYS/$DKIM_SELECTOR.private" \
    > /etc/opendkim/KeyTable
echo "*@$MAIL_DOMAIN $DKIM_SELECTOR._domainkey.$MAIL_DOMAIN" > /etc/opendkim/SigningTable
printf '127.0.0.1\nlocalhost\n' > /etc/opendkim/TrustedHosts
chown -R opendkim:opendkim /etc/opendkim
chmod 700 "$KEYS"
cat > /etc/opendkim.conf <<CONF
Syslog yes
UMask 007
Mode s
Canonicalization relaxed/simple
OversignHeaders From
KeyTable refile:/etc/opendkim/KeyTable
SigningTable refile:/etc/opendkim/SigningTable
InternalHosts refile:/etc/opendkim/TrustedHosts
ExternalIgnoreList refile:/etc/opendkim/TrustedHosts
Socket inet:8891@127.0.0.1
PidFile /run/opendkim/opendkim.pid
UserID opendkim
CONF
systemctl enable -q opendkim postfix
systemctl restart opendkim postfix

# set_env FILE KEY VALUE: replace the line, or add it.
set_env() {
    if grep -q "^$2=" "$1"; then sed -i "s|^$2=.*|$2=$3|" "$1"; else echo "$2=$3" >> "$1"; fi
}

if [ -f /etc/axcenity-hub/hub.env ]; then
    say "The Hub's mail: the local Postfix (a provider saved on Integrations still wins)"
    set_env /etc/axcenity-hub/hub.env DJANGO_EMAIL_HOST 127.0.0.1
    set_env /etc/axcenity-hub/hub.env DJANGO_EMAIL_PORT 25
    set_env /etc/axcenity-hub/hub.env DJANGO_EMAIL_USE_TLS false
    systemctl restart axcenity-hub
fi

PANEL=/var/www/pterodactyl
if [ -f "$PANEL/.env" ]; then
    say "The panel's mail: the local Postfix"
    set_env "$PANEL/.env" MAIL_MAILER smtp
    set_env "$PANEL/.env" MAIL_HOST 127.0.0.1
    set_env "$PANEL/.env" MAIL_PORT 25
    set_env "$PANEL/.env" MAIL_ENCRYPTION null
    set_env "$PANEL/.env" MAIL_FROM_ADDRESS "$MAIL_FROM"
    (cd "$PANEL" && sudo -u www-data php artisan config:clear -q)
    systemctl restart pteroq
fi

CURRENT_SPF="$(dig +short TXT "$MAIL_DOMAIN" | tr -d '"' | grep '^v=spf1' || true)"
cat <<DONE

Postfix sends as $MAIL_HOSTNAME, signing mail From @$MAIL_DOMAIN with DKIM selector $DKIM_SELECTOR.
Add these in DNS, then test with:
  echo test | mail -s test -a "From: $MAIL_FROM" <your address>

1. DKIM, a TXT record named $DKIM_SELECTOR._domainkey.$MAIL_DOMAIN with this value (one line):
$(tr -d '\n\t' < "$KEYS/$DKIM_SELECTOR.txt" | sed -E 's/.*\( *//; s/ *\).*//; s/" *"//g; s/"//g')

2. SPF, the TXT record on $MAIL_DOMAIN: add ip4:$PUBLIC_IP. It is now:
   ${CURRENT_SPF:-(none)}

3. Reverse DNS: set $PUBLIC_IP's PTR to $MAIL_HOSTNAME in the VPS provider's control panel
   ($MAIL_HOSTNAME's A record must point back at $PUBLIC_IP).

Check the key with: opendkim-testkey -d $MAIL_DOMAIN -s $DKIM_SELECTOR -vvv
DONE
