"""The VPS scripts (deploy/vps/, docs/hosting.md), checked without running them: the Hub's
settings file they write names only variables the Hub reads, every template's ${NAME} is
one the scripts fill in, and every script runs under `set -euo pipefail` as root."""

import re
import stat

from django.conf import settings

VPS = settings.BASE_DIR / "deploy" / "vps"


def example_variables() -> set[str]:
    text = (settings.BASE_DIR / ".env.example").read_text(encoding="utf-8")
    return set(re.findall(r"^#?\s*([A-Z][A-Z0-9_]+)=", text, re.M))


def test_the_hub_env_the_script_writes_names_only_variables_the_hub_reads():
    script = (VPS / "60-hub.sh").read_text(encoding="utf-8")
    block = script.split('cat > "$ENV_FILE" <<ENV', 1)[1].split("\nENV\n", 1)[0]
    written = set(re.findall(r"^#?\s*([A-Z][A-Z0-9_]+)=", block, re.M))
    written |= {"PTERODACTYL_APPLICATION_KEY", "PTERODACTYL_CLIENT_KEY"}  # from the keys file
    assert written, "no variables found"
    assert written <= example_variables(), sorted(written - example_variables())
    assert "DJANGO_DEBUG=false" in block and "DJANGO_BEHIND_PROXY=true" in block
    # Read by bash and systemd alike: a value with spaces or <> is quoted.
    for line in block.splitlines():
        if "=" in line and not line.startswith("#"):
            value = line.split("=", 1)[1]
            assert not re.search(r"[\s<>]", value) or value.startswith('"'), line


def test_every_template_placeholder_is_one_the_scripts_fill_in():
    lib = (VPS / "lib.sh").read_text(encoding="utf-8")
    filled = set(re.findall(r"\$\{([A-Z_]+)\}", lib.split("vars=", 1)[1].split("\n", 1)[0]))
    for template in (VPS / "templates").iterdir():
        used = set(re.findall(r"\$\{([A-Z_]+)\}", template.read_text(encoding="utf-8")))
        assert used <= filled, (template.name, sorted(used - filled))


def test_every_script_is_executable_strict_and_root_only():
    lib = (VPS / "lib.sh").read_text(encoding="utf-8")
    assert "set -euo pipefail" in lib and 'id -u)" -ne 0' in lib
    scripts = sorted(VPS.glob("[0-9]*.sh")) + [VPS / "manage.sh"]
    assert len(scripts) >= 8
    for script in scripts:
        assert script.stat().st_mode & stat.S_IXUSR, script.name
        text = script.read_text(encoding="utf-8")
        assert text.startswith("#!/usr/bin/env bash\n"), script.name
        assert 'lib.sh"' in text or "60-hub.sh" in text, script.name


def test_static_files_are_collected_where_the_web_server_looks():
    assert settings.STATIC_ROOT
    nginx = (VPS / "templates" / "nginx-hub.conf").read_text(encoding="utf-8")
    assert "alias ${HUB_HOME}/staticfiles/;" in nginx and "alias ${HUB_HOME}/media/;" in nginx
    assert "private_media" not in nginx.split("location", 1)[1]  # never served by nginx
