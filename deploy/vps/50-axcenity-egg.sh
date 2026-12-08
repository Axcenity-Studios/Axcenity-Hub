#!/usr/bin/env bash
# Step 5: the Axcenity egg in a nest of its own, and the two keys the Hub drives the panel
# with: an Application API key (read and write on every resource) and the administrator's
# own Client API key. The keys go to /root/pterodactyl-hub-keys.txt (root only), which
# 60-hub.sh reads. Safe to run again: it keeps the nest, updates the egg, makes keys once.
. "$(dirname "$0")/lib.sh"
need PANEL_ADMIN_USERNAME
PANEL=/var/www/pterodactyl
EGG_URL="${EGG_URL:-https://raw.githubusercontent.com/Axcenity-Studios/Axcenity-Engine/main/packaging/server/egg-axcenity-server.json}"
artisan() { sudo -u www-data HOME=/tmp php "$PANEL/artisan" "$@"; }

say "The egg, from $EGG_URL"
EGG=/tmp/egg-axcenity-server.json
curl -fsSL -o "$EGG" "$EGG_URL"
# Pterodactyl refuses variables' Pelican-only keys (older copies of the egg carry them).
python3 - "$EGG" <<'PY'
import json, sys
path = sys.argv[1]
egg = json.load(open(path))
for variable in egg.get("variables", []):
    variable.pop("sort", None)
    variable.pop("field_type", None)
json.dump(egg, open(path, "w"), indent=4)
PY
chmod 644 "$EGG"

artisan tinker --execute="
\$nest = \Pterodactyl\Models\Nest::where('name', 'Axcenity')->first()
    ?? app(\Pterodactyl\Services\Nests\NestCreationService::class)->handle(['name' => 'Axcenity', 'description' => 'Axcenity game servers']);
\$file = new \Illuminate\Http\UploadedFile('$EGG', 'egg.json', 'application/json', null, true);
\$egg = \Pterodactyl\Models\Egg::where('nest_id', \$nest->id)->where('name', 'Axcenity Dedicated Server')->first();
\$egg = \$egg
    ? app(\Pterodactyl\Services\Eggs\Sharing\EggUpdateImporterService::class)->handle(\$egg, \$file)
    : app(\Pterodactyl\Services\Eggs\Sharing\EggImporterService::class)->handle(\$file, \$nest->id);
\$egg = \Pterodactyl\Models\Egg::where('nest_id', \$nest->id)->where('name', 'Axcenity Dedicated Server')->first();
echo 'Nest '.\$nest->id.', egg '.\$egg->id.' ('.\$egg->variables()->count().' variables)'.PHP_EOL;"
rm -f "$EGG"

if [ -s /root/pterodactyl-hub-keys.txt ]; then
    say "The Hub's keys already exist (/root/pterodactyl-hub-keys.txt); keeping them"
else
    say "The Hub's keys"
    install -m 600 /dev/null /root/pterodactyl-hub-keys.txt
    KEYS="$(mktemp -p /tmp hubkeys.XXXXXX)"
    chown www-data "$KEYS"
    artisan tinker --execute="
use Pterodactyl\Models\ApiKey;
\$admin = \Pterodactyl\Models\User::where('username', '$PANEL_ADMIN_USERNAME')->firstOrFail();
\$all = [];
foreach (['servers', 'nodes', 'allocations', 'users', 'locations', 'nests', 'eggs', 'database_hosts', 'server_databases'] as \$r) { \$all['r_'.\$r] = 3; }
\$keys = app(\Pterodactyl\Services\Api\KeyCreationService::class);
\$app = \$keys->setKeyType(ApiKey::TYPE_APPLICATION)->handle(['user_id' => \$admin->id, 'memo' => 'Axcenity Hub (application)', 'allowed_ips' => []], \$all);
\$client = \$keys->setKeyType(ApiKey::TYPE_ACCOUNT)->handle(['user_id' => \$admin->id, 'memo' => 'Axcenity Hub (client)', 'allowed_ips' => []]);
file_put_contents('$KEYS', 'PTERODACTYL_APPLICATION_KEY='.\$app->identifier.decrypt(\$app->token).PHP_EOL.'PTERODACTYL_CLIENT_KEY='.\$client->identifier.decrypt(\$client->token).PHP_EOL);"
    cat "$KEYS" > /root/pterodactyl-hub-keys.txt
    rm -f "$KEYS"
    cut -c1-34 /root/pterodactyl-hub-keys.txt | sed 's/$/…/'
fi

say "Done. Next: 60-hub.sh"
