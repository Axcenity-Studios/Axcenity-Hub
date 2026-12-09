# Hosting: the Hub and the game-server panel on one VPS

Read this before putting the Hub on a server or changing `deploy/vps/`. One Ubuntu 24.04 or 26.04
VPS runs all of it. The scripts in `deploy/vps/` do the work in order; this page is the
runbook around them.

| Name | What answers | Who uses it |
|---|---|---|
| `HUB_DOMAIN` (443) | nginx → gunicorn → the Hub (Django) | Everyone |
| `PANEL_DOMAIN` (443) | nginx → PHP 8.3 → Pterodactyl's panel | Admins; the Hub's API calls; Wings |
| `NODE_DOMAIN:8080` | Wings, over HTTPS | The live console's websocket (members' browsers); the panel |
| `:2022` | Wings' SFTP | Admins uploading a game server's files |
| `GAME_PORT_FIRST`–`LAST` (UDP and TCP) | The game servers (`axcenity-server`) | Players |

Members only ever see the Hub. The panel is the admins' tool, and the Hub drives it headless
([architecture/servers.md](architecture/servers.md)).

## Before you start

1. **The VPS:** Ubuntu **24.04** or **26.04**. Pterodactyl needs PHP 8.2 or 8.3: 24.04 ships
   8.3, and on 26.04 (which ships 8.5) `30-pterodactyl-panel.sh` adds packages.sury.org for
   8.3, as on the LAN test box. Give it about 2 GiB for the Hub, the panel and the system,
   plus whatever the game servers use.
2. **SSH:** sign in with a key. Then turn off password sign-in
   (`PasswordAuthentication no` in `/etc/ssh/sshd_config`, then `systemctl restart ssh`).
   Keep a second session open while you do it.
3. **DNS:** three A records (and AAAA records if the VPS has IPv6), all pointing at the
   VPS: the Hub, the panel and the node, for example `axcenity.example.com`,
   `panel.axcenity.example.com` and `node.axcenity.example.com`. Wait until
   `dig +short <name>` shows the VPS's address for each one.
4. **OVH's own firewall:** if the Network Firewall is on in OVH's control panel, open the same
   ports there as in the table above.

## Install, in order

On the VPS, get the scripts and fill in the settings:

```bash
git clone https://github.com/Axcenity-Studios/Axcenity-Hub.git ~/hub-deploy
cd ~/hub-deploy/deploy/vps
cp settings.env.example settings.env
nano settings.env
```

`settings.env` holds the three names, the Let's Encrypt and panel admin email, the VPS's
public IP, the game port range, the node's memory and disk, and the Hub's repository and
`HUB_REF`. Until the Game servers pull request is merged, set `HUB_REF` to a branch that
has it.

Then run each step and read what it prints before the next one:

| Step | Does | Check |
|---|---|---|
| `sudo ./10-base.sh` | Updates, automatic security updates, the firewall (ufw), nginx, certbot, Docker | `ufw status` lists the ports |
| `sudo ./20-certificates.sh` | A Let's Encrypt certificate per name, renewal tested, a hook that restarts Wings after renewal | The dry renewal passes |
| `sudo ./30-pterodactyl-panel.sh` | PHP 8.3, MariaDB, Redis, the panel at `https://PANEL_DOMAIN`, the queue worker, the scheduler, the first admin (`/root/pterodactyl-admin.txt`) | Sign in to the panel |
| `sudo ./40-wings.sh` | Wings on HTTPS at `NODE_DOMAIN:8080`, the node, the game ports as allocations, the Hub's origin in `allowed_origins` | It prints the node's system information; the node shows a green heart in the panel |
| `sudo ./50-axcenity-egg.sh` | The Axcenity nest and egg (from the engine's `main`), the Hub's two API keys (`/root/pterodactyl-hub-keys.txt`) | Nest "Axcenity" with its egg |
| `sudo ./60-hub.sh` | The `hub` user, uv, the code at `HUB_REF`, `/etc/axcenity-hub/hub.env` (fresh secrets and the panel's keys), packages, the stylesheet, migrations, the cache table, static files, `check --deploy`, gunicorn under systemd, nginx | It ends with `https://HUB_DOMAIN/ answered 200` |
| `sudo ./65-local-mail.sh` (optional) | Postfix on 127.0.0.1 with DKIM signing; the Hub and the panel send through it. Skip it if you'll use a provider | It prints the DKIM, SPF and reverse DNS records to add |

Then:

1. `sudo ./manage.sh createsuperuser` makes your Hub superuser.
2. Email: sign-ups and password resets need it. Either set a provider on the Hub's
   **Integrations** page, or run `65-local-mail.sh` and add the DNS records it prints (mail
   from a new VPS address may land in spam at first). A provider saved on Integrations wins
   over the local Postfix.
3. Sign in to the panel with `/root/pterodactyl-admin.txt` and change the password under
   Account → Update Password. Then delete that file. Copy the `APP_KEY=` line of
   `/var/www/pterodactyl/.env` somewhere safe off the VPS: the panel's encrypted data needs
   it.
4. Delete `/root/pterodactyl-hub-keys.txt` too. Its keys now live in `hub.env`, and you can
   move them to the Integrations page.

## Behind Cloudflare

The Hub's name can sit behind Cloudflare's proxy (orange cloud); set SSL/TLS to **Full
(strict)**. `60-hub.sh` makes nginx take the visitor's address from `CF-Connecting-IP`, trusted
only from Cloudflare's ranges, so sign-in rate limits and logs see real visitors. The node's
name must be **DNS only** (grey cloud): Cloudflare doesn't carry ports 8080 and 2022, and
players connect to the IP directly. The panel's name is simplest DNS only too.

## A game server for a member

1. The member opens **Game servers** in the Hub once. That makes their panel user,
   `<username>-<id>`.
2. In the panel: Servers → Create New. Set the owner to that user, the nest to Axcenity, the
   egg to Axcenity Dedicated Server, a free game port, and memory, disk and CPU.
3. Upload `axcenity-server` and the game over SFTP: `sftp -P 2022 <admin>.<server id>@NODE_DOMAIN`
   with the panel admin's password. Put the game in `game/`, or a `.axgame` named in its
   Game variable. Build the server on Ubuntu 24.04 or older (an `ubuntu:24.04` container),
   because the egg's image has glibc 2.39.
4. The member's page shows the server. Start it there. Players connect to
   `PUBLIC_IP:<port>`.

## Moving from the LAN test box

Nothing on the test box (192.168.1.220) needs to move. Its panel holds one test server, and
the steps above build everything fresh. To bring that server's files, copy its volume
folder (`/var/lib/pterodactyl/volumes/<uuid>/`) over `scp`, then upload it into the new
server's folder over SFTP. To keep the local Hub's content, `manage.py dumpdata` it on
your PC and `loaddata` it on the VPS before creating any accounts there.

## Keeping it running

- **Hub updates:** set `HUB_REF`, then run `sudo ./70-update-hub.sh` (code, packages,
  stylesheet, migrations, static files, restart). Back up first.
- **Panel and Wings updates:** follow Pterodactyl's update guides. The panel is
  `/var/www/pterodactyl`, and Wings is `/usr/local/bin/wings` (stop it, replace it, start it).
- **Backups:** `sudo ./80-backup.sh` writes `/var/backups/axcenity/<date>.tar.gz` (root only;
  it keeps the last 14). It holds the Hub's database, uploads and `hub.env`, and the
  panel's database and `.env` and Wings' configuration. Run it daily from root's crontab
  (`30 3 * * * /root/hub-deploy/deploy/vps/80-backup.sh`) and copy the archives off the VPS.
  Game servers' own files (`/var/lib/pterodactyl/volumes`) are large, so copy them
  separately.
- **Logs:** `journalctl -u axcenity-hub`, `journalctl -u wings`, `journalctl -u pteroq`,
  `/var/log/nginx/`, `/var/www/pterodactyl/storage/logs/`.
- **Certificates** renew by themselves (certbot's timer). The hook restarts Wings so it
  picks up the node's new certificate.

## Security

- Secrets live only in root-owned files: `hub.env` (`root:hub`, 640), the panel's `.env`,
  `/root/.pterodactyl-db-password` and Wings' `config.yml` (600). Nothing secret is in git.
- The Hub runs as `hub`, with no shell, under systemd's protections, and private uploads
  are mode 700. nginx serves only `/static/` and `/media/`.
- To keep the panel to yourself, add `allow <your IP>; allow <VPS IP>; allow 127.0.0.1;
  deny all;` to its `location /` in `/etc/nginx/sites-available/pterodactyl.conf`. The
  Hub's calls and Wings come from the VPS itself.
- ufw allows only the table's ports, and security updates install by themselves.

## When something's wrong

| You see | Look at |
|---|---|
| 502 on the Hub | `systemctl status axcenity-hub`, `journalctl -u axcenity-hub` |
| "Game servers aren't set up" | `PTERODACTYL_*` in `hub.env`, or the Integrations page |
| "The game-server panel refused the Hub's keys" | The keys still exist in the panel (Admin → Application API; the admin's API Credentials) |
| The console never connects | `allowed_origins` in `/etc/pterodactyl/config.yml` has `https://HUB_DOMAIN`, Wings is on HTTPS with the node's certificate, and 8080 is open |
| The node is red in the panel | `journalctl -u wings`, the firewall, `NODE_DOMAIN`'s certificate |
| A game server won't start | Its console in the Hub or the panel. A binary built on a newer system fails with `GLIBC_2.xx not found` |

The scripts were dry-run as follows. `60-hub.sh` ran in a clean Ubuntu 24.04 container
(with a self-signed certificate and a stand-in `systemctl`): Home, sign-in, HSTS, static
files and the HTTP redirect all answered. `50-axcenity-egg.sh` ran against the LAN test
panel. The panel and Wings steps follow the commands already used on that box, but they
haven't run end to end on a fresh VPS yet.
