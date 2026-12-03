"""Game servers (/servers/): a member's servers on the Pterodactyl panel, driven headless.

The panel is faked with `responses` (no network). Covered: only the server's owner reaches
it, on every URL, and the panel's Client API is never called for anyone else's (TDD); the
member's panel account is made once, adopted by email but never an administrator's, and
kept in line with the member (TDD); every panel failure becomes a notice, never an error
page or a key (TDD); the pages, power, commands, the console's token, and the Integrations
page's panel settings."""

import json

import pytest
import requests
import responses
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse
from responses import matchers

from integrations import config
from integrations.models import PterodactylSettings
from servers import panel, services
from servers.models import PanelAccount
from tests.rails import rail_labels

User = get_user_model()
PASSWORD = "a-Long-pass-7731"
PANEL = "https://panel.example.test"
APP_KEY = "ptla_" + "a" * 43
CLIENT_KEY = "ptlc_" + "b" * 43
APP = f"{PANEL}/api/application"
CLIENT = f"{PANEL}/api/client"
MINE, THEIRS = "1a2b3c4d", "9f8e7d6c"
LIST = reverse("servers:list")


def make_user(username: str, *, verified: bool = True, **flags) -> User:
    user = User.objects.create_user(username, f"{username}@example.com", PASSWORD, **flags)
    EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=verified)
    return user


@pytest.fixture(autouse=True)
def panel_settings(settings):
    settings.PTERODACTYL_URL = PANEL
    settings.PTERODACTYL_APPLICATION_KEY = APP_KEY
    settings.PTERODACTYL_CLIENT_KEY = CLIENT_KEY


@pytest.fixture
def ada(db):
    return make_user("ada")


@pytest.fixture
def ada_client(client, ada):
    client.force_login(ada)
    return client


def panel_user(user_id: int, user, **extra) -> dict:
    details = services.panel_details(user)
    return {
        "id": user_id,
        "external_id": details["external_id"],
        "username": details["username"],
        "email": details["email"],
        "first_name": details["first"],
        "last_name": details["last"],
        "root_admin": False,
        **extra,
    }


def app_server(identifier: str, name: str = "Arena", **extra) -> dict:
    return {
        "object": "server",
        "attributes": {
            "id": 1,
            "identifier": identifier,
            "name": name,
            "description": "",
            "suspended": False,
            "status": None,
            "limits": {"memory": 2048, "disk": 4096, "cpu": 100},
            # Never shown: a server's environment can hold its RCON password.
            "container": {"environment": {"AXC_RCON_PASSWORD": "hunter2-secret"}},
            **extra,
        },
    }


def owns(user_id: int, user, *identifiers: str) -> None:
    """The panel says panel user `user_id` (the member's) owns `identifiers`."""
    attributes = panel_user(user_id, user)
    attributes["relationships"] = {
        "servers": {"object": "list", "data": [app_server(i) for i in identifiers]}
    }
    responses.get(f"{APP}/users/{user_id}", json={"object": "user", "attributes": attributes})


def live(identifier: str, state: str = "running", memory: int = 512 * 1024**2) -> None:
    responses.get(
        f"{CLIENT}/servers/{identifier}",
        json={
            "attributes": {
                "identifier": identifier,
                "is_suspended": False,
                "is_installing": False,
                "is_transferring": False,
                "relationships": {
                    "allocations": {
                        "data": [
                            {
                                "attributes": {
                                    "ip": "10.0.0.5",
                                    "ip_alias": "play.example.test",
                                    "port": 47800,
                                    "is_default": True,
                                }
                            },
                        ]  # fmt: skip
                    }
                },
            }
        },
    )
    responses.get(
        f"{CLIENT}/servers/{identifier}/resources",
        json={
            "attributes": {
                "current_state": state,
                "resources": {
                    "cpu_absolute": 12.5,
                    "memory_bytes": memory,
                    "disk_bytes": 40 * 1024**2,
                    "uptime": 3_723_000,
                },
            }
        },
    )


def linked(user, panel_id: int = 7) -> PanelAccount:
    return PanelAccount.objects.create(user=user, panel_user_id=panel_id)


def client_calls(identifier: str) -> list:
    return [c for c in responses.calls if f"/api/client/servers/{identifier}" in c.request.url]


# ---------- Only the owner reaches a server (TDD) ----------


@responses.activate
def test_another_members_server_is_a_404_on_every_url_and_the_panel_is_never_asked_about_it(
    ada_client, ada
):
    linked(ada)
    for _ in range(5):
        owns(7, ada, MINE)
    pages = [
        ("get", reverse("servers:detail", args=[THEIRS]), {}),
        ("post", reverse("servers:power", args=[THEIRS]), {"signal": "stop"}),
        ("post", reverse("servers:command", args=[THEIRS]), {"command": "quit"}),
        ("get", reverse("servers:console", args=[THEIRS]), {}),
        ("post", reverse("servers:power", args=[THEIRS]), {"signal": "bogus"}),
    ]
    for method, url, data in pages:
        response = getattr(ada_client, method)(url, data)
        assert response.status_code == 404, url
    assert client_calls(THEIRS) == []


@responses.activate
def test_an_identifier_that_isnt_the_panels_form_is_a_404_without_asking_the_panel(ada_client):
    for bad in ("..%2Fusers", "1A2B3C4D", "1a2b3c4", "1a2b3c4d5", "zzzzzzzz", "%00abcdef"):
        assert ada_client.get(f"/servers/{bad}/").status_code == 404, bad
    assert [c.request.url for c in responses.calls] == []


@responses.activate
def test_a_server_moved_to_someone_else_leaves_the_old_owners_reach_at_once(ada_client, ada):
    linked(ada)
    owns(7, ada, MINE)
    live(MINE)
    assert ada_client.get(reverse("servers:detail", args=[MINE])).status_code == 200
    responses.reset()
    owns(7, ada)  # the panel moved it away
    assert ada_client.get(reverse("servers:detail", args=[MINE])).status_code == 404
    assert client_calls(MINE) == []


def test_visitors_sign_in_and_unverified_members_verify_first(client, db):
    detail = reverse("servers:detail", args=[MINE])
    for url in (LIST, detail):
        assert reverse("account_login") in client.get(url)["Location"]
    client.force_login(make_user("bea", verified=False))
    response = client.get(LIST)
    assert response.status_code == 302 and reverse("accounts:verify_email") in response["Location"]
    assert not PanelAccount.objects.exists()


# ---------- The member's panel account (TDD) ----------


@responses.activate
def test_the_first_visit_makes_one_panel_user_named_after_the_member_and_later_ones_reuse_it(
    ada_client, ada
):
    responses.get(f"{APP}/users/external/hub-{ada.pk}", status=404)
    responses.get(f"{APP}/users", json={"object": "list", "data": []})
    created = responses.post(
        f"{APP}/users", json={"object": "user", "attributes": panel_user(31, ada)}
    )
    owns(31, ada)
    owns(31, ada)
    for _ in range(2):
        assert ada_client.get(LIST).status_code == 200
    assert created.call_count == 1
    sent = json.loads(created.calls[0].request.body)
    assert sent["external_id"] == f"hub-{ada.pk}"
    assert sent["username"] == f"ada-{ada.pk}" and sent["email"] == "ada@example.com"
    assert len(sent["password"]) >= 32  # random, and never shown to anyone
    assert PanelAccount.objects.get(user=ada).panel_user_id == 31


@responses.activate
def test_a_panel_user_with_the_members_email_is_adopted_but_never_an_administrators(db):
    ada, root = make_user("ada"), make_user("root")
    responses.get(f"{APP}/users/external/hub-{ada.pk}", status=404)
    responses.get(
        f"{APP}/users",
        json={"data": [{"attributes": {"id": 4, "email": "ADA@example.com", "external_id": None}}]},
        match=[matchers.query_param_matcher({"filter[email]": "ada@example.com"})],
    )
    adopted = responses.patch(f"{APP}/users/4", json={"attributes": panel_user(4, ada)})
    assert services.link(ada).panel_user_id == 4
    assert json.loads(adopted.calls[0].request.body)["external_id"] == f"hub-{ada.pk}"

    responses.get(f"{APP}/users/external/hub-{root.pk}", status=404)
    responses.get(
        f"{APP}/users",
        json={
            "data": [
                {
                    "attributes": {
                        "id": 1,
                        "email": "root@example.com",
                        "external_id": None,
                        "root_admin": True,
                    }
                }
            ]
        },  # fmt: skip
        match=[matchers.query_param_matcher({"filter[email]": "root@example.com"})],
    )
    made = responses.post(f"{APP}/users", json={"attributes": panel_user(9, root)})
    assert services.link(root).panel_user_id == 9  # a new user, not the administrator
    assert made.call_count == 1


@responses.activate
def test_usernames_the_panel_accepts_whatever_the_members_is(db):
    for name, expected in [("Ada.Lovelace", "ada.lovelace"), ("__x__", "x"), ("Zoë+1", "zo_1")]:
        user = make_user(name.replace("+", ""))
        details = services.panel_details(user)
        assert details["username"].startswith(expected.replace("+", "")[:1])
        assert details["username"].endswith(f"-{user.pk}")
        assert details["username"] == details["username"].lower()
        assert details["first"] and details["last"]


@responses.activate
def test_the_panel_user_follows_the_member_when_they_change_their_email(ada_client, ada):
    linked(ada)
    stale = panel_user(7, ada, email="old@example.com")
    stale["relationships"] = {"servers": {"data": []}}
    responses.get(f"{APP}/users/7", json={"attributes": stale})
    update = responses.patch(f"{APP}/users/7", json={"attributes": panel_user(7, ada)})
    assert ada_client.get(LIST).status_code == 200
    assert json.loads(update.calls[0].request.body)["email"] == "ada@example.com"


@responses.activate
def test_a_panel_user_deleted_on_the_panel_is_linked_afresh(ada_client, ada):
    linked(ada)
    responses.get(f"{APP}/users/7", status=404)
    assert ada_client.get(LIST).status_code == 200
    assert not PanelAccount.objects.filter(user=ada).exists()


# ---------- Panel failures (TDD) ----------


@pytest.mark.parametrize(
    ("reply", "notice"),
    [
        ({"body": requests.ConnectTimeout()}, "down"),
        ({"status": 500}, "down"),
        ({"status": 401}, "refused"),
        ({"body": "<html>not json</html>"}, "down"),
    ],
)
@responses.activate
def test_a_failing_panel_shows_a_notice_never_an_error_or_a_key(ada_client, ada, reply, notice):
    linked(ada)
    responses.get(f"{APP}/users/7", **reply)
    response = ada_client.get(LIST)
    assert response.status_code == 200
    html = response.content.decode()
    assert f'data-notice="{notice}"' in html
    assert APP_KEY not in html and CLIENT_KEY not in html
    responses.get(f"{APP}/users/7", **reply)
    detail = ada_client.get(reverse("servers:detail", args=[MINE]))
    assert detail.status_code == 503 and f'data-notice="{notice}"' in detail.content.decode()


def test_without_a_panel_the_page_says_game_servers_arent_set_up(ada_client, settings):
    settings.PTERODACTYL_CLIENT_KEY = ""
    response = ada_client.get(LIST)
    assert 'data-notice="off"' in response.content.decode()
    assert not PanelAccount.objects.exists()


@responses.activate
def test_a_server_the_panel_cant_report_on_shows_as_unknown(ada_client, ada):
    linked(ada)
    owns(7, ada, MINE)
    responses.get(f"{CLIENT}/servers/{MINE}", status=502)
    html = ada_client.get(LIST).content.decode()
    assert 'data-state="unknown"' in html and "Unknown" in html


# ---------- The pages ----------


@responses.activate
def test_the_list_shows_each_server_with_its_state_address_and_usage(ada_client, ada):
    linked(ada)
    owns(7, ada, MINE)
    live(MINE)
    response = ada_client.get(LIST)
    html = response.content.decode()
    assert response["Cache-Control"].startswith("max-age=0")
    assert reverse("servers:detail", args=[MINE]) in html
    assert 'data-state="running"' in html and "Running" in html
    assert "play.example.test:47800" in html  # the alias, not the node's own address
    assert "1 h 2 min" in html
    assert "512 MiB" in html and "2.0 GiB" in html and "40 MiB" in html
    assert "hunter2-secret" not in html  # the environment is never shown


@responses.activate
def test_the_servers_page_has_power_the_console_and_the_command_line(ada_client, ada):
    linked(ada)
    owns(7, ada, MINE)
    live(MINE)
    html = ada_client.get(reverse("servers:detail", args=[MINE])).content.decode()
    for signal in panel.POWER_SIGNALS:
        assert f'name="signal" value="{signal}"' in html
    assert reverse("servers:console", args=[MINE]) in html
    assert reverse("servers:command", args=[MINE]) in html
    assert "js/servers.js" in html
    assert html.count("csrfmiddlewaretoken") >= 5


def test_meters_say_when_theres_no_limit_and_warn_near_it():
    assert services.meter("Memory", 10, 0, services.size).limit == "No limit"
    assert services.meter("Memory", 10, 0, services.size).percent is None
    assert services.meter("CPU", 75, 100, str).level == "warn"
    assert services.meter("CPU", 95, 100, str).level == "bad"
    assert services.meter("CPU", 250, 100, str).percent == 100
    assert services.meter("CPU", None, 100, str).used == "—"
    assert services.size(1536 * 1024**2) == "1.5 GiB"
    assert services.duration(45_000) == "45 s" and services.duration(90_061_000) == "1 d 1 h"


@responses.activate
def test_game_servers_is_in_the_workspace_rail(ada_client, ada):
    linked(ada)
    owns(7, ada)
    response = ada_client.get(LIST)
    assert "Game servers" in rail_labels(response.content.decode())


# ---------- Power, commands and the console ----------


@responses.activate
def test_power_sends_the_signal_and_says_so(ada_client, ada):
    linked(ada)
    owns(7, ada, MINE)
    sent = responses.post(f"{CLIENT}/servers/{MINE}/power", status=204)
    response = ada_client.post(reverse("servers:power", args=[MINE]), {"signal": "restart"})
    assert response.status_code == 302
    assert response["Location"] == reverse("servers:detail", args=[MINE])
    assert json.loads(sent.calls[0].request.body) == {"signal": "restart"}


@responses.activate
def test_an_unknown_power_signal_is_refused_without_reaching_the_panel(ada_client, ada):
    linked(ada)
    owns(7, ada, MINE)
    response = ada_client.post(reverse("servers:power", args=[MINE]), {"signal": "explode"})
    assert response.status_code == 302
    assert client_calls(MINE) == []
    assert ada_client.get(reverse("servers:power", args=[MINE])).status_code == 405


@responses.activate
def test_commands_go_to_the_console_and_bad_ones_never_leave_the_hub(ada_client, ada):
    linked(ada)
    url = reverse("servers:command", args=[MINE])
    as_json = {"HTTP_ACCEPT": "application/json"}
    for _ in range(4):
        owns(7, ada, MINE)
    sent = responses.post(f"{CLIENT}/servers/{MINE}/command", status=204)
    assert ada_client.post(url, {"command": "  status "}, **as_json).status_code == 204
    assert json.loads(sent.calls[0].request.body) == {"command": "status"}
    for bad in ("", "x" * 201, "say hi\nquit"):
        response = ada_client.post(url, {"command": bad}, **as_json)
        assert response.status_code == 400 and response.json()["message"], repr(bad)
    assert sent.call_count == 1


@responses.activate
def test_a_command_to_a_stopped_server_says_to_start_it(ada_client, ada):
    linked(ada)
    owns(7, ada, MINE)
    responses.post(f"{CLIENT}/servers/{MINE}/command", status=422)
    response = ada_client.post(
        reverse("servers:command", args=[MINE]),
        {"command": "status"},
        HTTP_ACCEPT="application/json",
    )
    assert response.status_code == 400 and "Start the server" in response.json()["message"]


@responses.activate
def test_the_console_token_is_the_owners_alone_and_never_cached(ada_client, ada):
    linked(ada)
    owns(7, ada, MINE)
    socket = "wss://node.example.test:8080/api/servers/uuid/ws"
    responses.get(
        f"{CLIENT}/servers/{MINE}/websocket", json={"data": {"socket": socket, "token": "jwt.x.y"}}
    )
    response = ada_client.get(reverse("servers:console", args=[MINE]))
    assert response.status_code == 200
    assert response.json() == {"socket": socket, "token": "jwt.x.y"}
    assert "no-store" in response["Cache-Control"]
    assert ada_client.post(reverse("servers:console", args=[MINE])).status_code == 405


@responses.activate
def test_the_panel_is_called_with_the_right_key_for_each_api(ada):
    linked(ada)
    owns(7, ada, MINE)
    responses.post(f"{CLIENT}/servers/{MINE}/power", status=204)
    services.power(ada, MINE, "start")
    app_call, client_call = responses.calls[0].request, responses.calls[1].request
    assert app_call.headers["Authorization"] == f"Bearer {APP_KEY}"
    assert client_call.headers["Authorization"] == f"Bearer {CLIENT_KEY}"
    assert "Bearer" not in repr(config.pterodactyl())


# ---------- The Integrations page's panel settings ----------


@pytest.fixture
def superuser_client(db):
    root = make_user("root", is_superuser=True, is_staff=True)
    client = Client()
    client.force_login(root)
    assert client.post(reverse("account_reauthenticate"), {"password": PASSWORD}).status_code == 302
    return client


def test_saved_panel_settings_win_over_the_environment_and_removing_them_falls_back(
    superuser_client,
):
    url = reverse("integrations:pterodactyl")
    saved_app, saved_client = "ptla_" + "c" * 43, "ptlc_" + "d" * 43
    response = superuser_client.post(
        url,
        {"panel_url": "https://games.example.test/", "application_key": saved_app,
         "client_key": saved_client},
    )  # fmt: skip
    assert response.status_code == 302
    row = PterodactylSettings.load()
    assert saved_app not in row.secret_ciphertext and saved_client not in row.client_ciphertext
    panel_now = config.pterodactyl()
    assert (panel_now.url, panel_now.application_key, panel_now.source) == (
        "https://games.example.test",
        saved_app,
        "site",
    )
    page = superuser_client.get(reverse("integrations:index")).content.decode()
    assert saved_app not in page and saved_client not in page and APP_KEY not in page
    superuser_client.post(url, {"remove": "on"})
    assert config.pterodactyl().url == PANEL and config.pterodactyl().source == "environment"


def test_panel_settings_refuse_wrong_keys_and_addresses(superuser_client):
    url = reverse("integrations:pterodactyl")
    cases = [
        {"panel_url": "https://games.example.test", "application_key": CLIENT_KEY,
         "client_key": CLIENT_KEY},
        {"panel_url": "https://games.example.test", "application_key": APP_KEY,
         "client_key": APP_KEY},
        {"panel_url": "https://games.example.test/path", "application_key": APP_KEY,
         "client_key": CLIENT_KEY},
        {"panel_url": "", "application_key": APP_KEY, "client_key": CLIENT_KEY},
        {"panel_url": "https://games.example.test"},
    ]  # fmt: skip
    for data in cases:
        assert superuser_client.post(url, data).status_code == 400, data
    assert not PterodactylSettings.objects.exists()


def test_only_superusers_change_the_panel_settings(ada_client):
    url = reverse("integrations:pterodactyl")
    assert ada_client.post(url, {"panel_url": PANEL}).status_code == 404
