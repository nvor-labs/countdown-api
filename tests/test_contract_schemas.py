"""store.yaml holds together: valid schemas, every key's value a schema, every example used, and the code generated."""

import json
import re

import pytest
from contract_helpers import ROOT, contract
from pydantic import TypeAdapter

from countdown_api import fixtures, internal, keys, models

DEFS = contract()["$defs"]
KEYS = contract()["keys"]
SCRIPTS = contract()["scripts"]
PATHS = contract()["paths"]
OPERATIONS = {(path, method): operation for path, item in PATHS.items() for method, operation in item.items()}
INTERNAL = contract()["internal"]
INTERNAL_OPERATIONS = {
    (path, method): operation for path, item in INTERNAL["paths"].items() for method, operation in item.items()
}


@pytest.mark.parametrize("name", sorted(DEFS))
def test_each_schema_is_json_schema_2020_12(name: str) -> None:
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.Draft202012Validator.check_schema(DEFS[name])


@pytest.mark.parametrize("name", sorted(DEFS))
def test_each_schema_has_a_model(name: str) -> None:
    assert hasattr(models, name)


@pytest.mark.parametrize("name", sorted(KEYS))
def test_each_keys_value_is_a_schema_and_its_examples_exist(name: str) -> None:
    key = KEYS[name]
    assert key["value"] in DEFS
    assert key["redis"] in {"string", "hash", "set", "list", "channel"}
    assert key["encoding"] in {"json", "text", "bytes"}
    for example in key.get("examples", []):
        assert fixtures.path(example).is_file()


@pytest.mark.parametrize("name", sorted(SCRIPTS))
def test_each_scripts_keys_and_args_are_what_its_lua_uses(name: str) -> None:
    script = SCRIPTS[name]
    assert set(script["keys"]) <= set(KEYS)
    source = (ROOT / script["file"]).read_text(encoding="utf-8")
    for table, declared in (("KEYS", script["keys"]), ("ARGV", script["args"])):
        used = {int(index) for index in re.findall(rf"\b{table}\[(\d+)\]", source)}
        assert used == set(range(1, len(declared) + 1)), f"{name}: {table} in the Lua vs the contract"


def _refs(node: object) -> list[str]:
    """Return every `$ref` in `node`, however deep."""
    if isinstance(node, dict):
        return [node["$ref"]] if "$ref" in node else [ref for value in node.values() for ref in _refs(value)]
    if isinstance(node, list):
        return [ref for item in node for ref in _refs(item)]
    return []


@pytest.mark.parametrize(("path", "method"), sorted(OPERATIONS))
def test_each_routes_schemas_security_and_examples_exist(path: str, method: str) -> None:
    operation = OPERATIONS[path, method]
    assert method in {"get", "post", "put", "delete"}
    # The devices' API, or the settings site's pages a touchscreen opens or sends a phone to: registering through the
    # login, a device's settings, which it shows in a frame, a new Soloist key and a new location after the setup,
    # saving a Parcel key, linking NRK, and a person's Spotify sign-in on their phone, with the callback Spotify sends
    # the phone back to.
    pages = {
        "/register",
        "/device/{device_id}",
        "/device/{device_id}/soloist-key",
        "/device/{device_id}/location",
        "/account/parcel",
        "/account/nrk",
        "/spotify/sign-in",
        "/spotify/sign-in/callback",
    }
    # And what the-max-mix's phone wizard, which the settings site serves, calls there during a touchscreen's setup.
    wizard = path.startswith("/device/{device_id}/setup/")
    assert path.startswith("/api/") or path in pages or wizard
    refs = _refs(operation)
    # A page may take nothing and answer only itself; every route of the API has a schema.
    assert refs or path in pages
    assert all(ref.removeprefix("#/$defs/") in DEFS for ref in refs), refs
    for requirement in operation.get("security", []):
        assert set(requirement) <= set(contract()["securitySchemes"])
    for example in operation.get("x-examples", []):
        assert fixtures.path(example).is_file()


def test_every_example_is_some_keys_or_routes() -> None:
    used = {example for key in KEYS.values() for example in key.get("examples", [])}
    used |= {example for operation in OPERATIONS.values() for example in operation.get("x-examples", [])}
    used |= {example for operation in INTERNAL_OPERATIONS.values() for example in operation.get("x-examples", [])}
    # And what goes over MQTT, which is neither, so its schema names its examples.
    used |= {example for schema in DEFS.values() for example in schema.get("x-examples", [])}
    assert set(fixtures.names()) == used


def test_the_routes_are_what_they_were() -> None:
    # The routes the devices run on.
    assert sorted(OPERATIONS) == [
        ("/account/nrk", "get"),
        ("/account/parcel", "get"),
        ("/api/admin/devices", "get"),
        ("/api/admin/devices/{device_id}/update-channel", "put"),
        ("/api/backgrounds/{digest}", "get"),
        ("/api/devices/account", "get"),
        ("/api/devices/arrivals", "get"),
        ("/api/devices/bikes", "get"),
        ("/api/devices/bikes/map", "get"),
        ("/api/devices/claude/v1/messages", "post"),
        ("/api/devices/clips", "get"),
        ("/api/devices/clips", "post"),
        ("/api/devices/clips/recipients", "get"),
        ("/api/devices/clips/{id}", "delete"),
        ("/api/devices/clips/{id}/heard", "post"),
        ("/api/devices/clips/{id}/media", "get"),
        ("/api/devices/config", "get"),
        ("/api/devices/config", "put"),
        ("/api/devices/config/{section}", "put"),
        ("/api/devices/feed", "get"),
        ("/api/devices/health", "post"),
        ("/api/devices/notices", "get"),
        ("/api/devices/oauth-client", "post"),
        ("/api/devices/podcasts", "get"),
        ("/api/devices/podcasts/{podcast_id}/episodes/{episode_id}", "get"),
        ("/api/devices/podcasts/{podcast_id}/episodes/{episode_id}/progress", "put"),
        ("/api/devices/register", "post"),
        ("/api/devices/setup", "get"),
        ("/api/devices/setup", "put"),
        ("/api/devices/setup/stops", "get"),
        ("/api/devices/setup/stops", "put"),
        ("/api/devices/soloist", "get"),
        ("/api/devices/soloist/key", "get"),
        ("/api/devices/soloist/key", "put"),
        ("/api/devices/spotify/login-code", "get"),
        ("/api/devices/spotify/login-email", "get"),
        ("/api/devices/spotify/sign-ins", "post"),
        ("/api/devices/spotify/sign-ins/{id}", "get"),
        ("/api/devices/spotify/token", "get"),
        ("/api/devices/tailscale/key", "post"),
        ("/api/devices/weather", "get"),
        ("/api/frame", "post"),
        ("/api/places/here", "get"),
        ("/api/places/search", "get"),
        ("/api/postcodes/lookup", "get"),
        ("/api/postcodes/near", "post"),
        ("/api/stops/near", "get"),
        ("/api/stops/search", "get"),
        ("/device/{device_id}", "get"),
        ("/device/{device_id}/location", "get"),
        ("/device/{device_id}/setup/api/location", "get"),
        ("/device/{device_id}/setup/api/location/near", "post"),
        ("/device/{device_id}/setup/api/location/position", "post"),
        ("/device/{device_id}/setup/api/location/postcode", "post"),
        ("/device/{device_id}/setup/api/location/save", "post"),
        ("/device/{device_id}/setup/api/location/skip", "post"),
        ("/device/{device_id}/setup/api/soloist-key", "post"),
        ("/device/{device_id}/setup/api/spotify", "post"),
        ("/device/{device_id}/setup/api/spotify/login-code", "post"),
        ("/device/{device_id}/setup/api/spotify/login-email", "post"),
        ("/device/{device_id}/setup/wizard", "get"),
        ("/device/{device_id}/setup/wizard", "post"),
        ("/device/{device_id}/soloist-key", "get"),
        ("/register", "get"),
        ("/register", "post"),
        ("/spotify/sign-in", "get"),
        ("/spotify/sign-in/callback", "get"),
    ]


def test_a_device_proves_which_it_is_with_its_secret_or_a_token_for_its_own_client() -> None:
    schemes = contract()["securitySchemes"]
    assert set(schemes) == {"deviceSecret", "deviceOAuth"}
    for scheme in schemes.values():
        assert (scheme["type"], scheme["scheme"]) == ("http", "bearer")
    # A token is a JWT; the secret is whatever the device made up.
    assert schemes["deviceOAuth"]["bearerFormat"] == "JWT"
    assert "bearerFormat" not in schemes["deviceSecret"]
    behind = {route["operationId"]: route["security"] for route in OPERATIONS.values() if route.get("security")}
    # Every route a device proves itself on takes either, but the one its client is made on: the client's secret is
    # the secret that request carries, so a token is no use there.
    either = [{"deviceSecret": []}, {"deviceOAuth": []}]
    assert behind.pop("createDeviceOAuthClient") == [{"deviceSecret": []}]
    assert behind
    assert all(security == either for security in behind.values()), behind
    # Registering takes neither: it is where the secret comes from, and it is as it was.
    registration = DEFS["DeviceRegistration"]
    assert "security" not in OPERATIONS["/api/devices/register", "post"]
    assert "secret" in registration["required"]
    assert "pairing_token" not in registration["properties"]
    # Nor does an admin's route, though one also takes Devi's token: that is no device's bearer, so its description
    # says so, and no device's client sends anything there.
    assert "security" not in OPERATIONS["/api/admin/devices/{device_id}/update-channel", "put"]


def test_every_key_is_in_keys_py_with_its_ttl() -> None:
    for name, key in KEYS.items():
        builder = getattr(keys, name, None) or getattr(keys, name.upper())
        params = key.get("params", {})
        built = builder(*(f"<{param}>" for param in params)) if params else builder
        expected = key["pattern"]
        for param in params:
            expected = expected.replace(f"{{{param}}}", f"<{param}>")
        if not key.get("hash") and not key.get("form"):
            assert built == expected
        for unit in ("S", "MS"):
            if f"ttl_{unit.lower()}" in key:
                assert getattr(keys, f"{name.upper()}_TTL_{unit}") == key[f"ttl_{unit.lower()}"]
        assert built.startswith(f"{keys.PREFIX}:")


def test_the_keys_are_what_they_were() -> None:
    # The layout both sides run on today: a change to any of these is a new key, not an edit.
    device = "a1b2c3d4e5f6"
    assert keys.subscription(keys.TFL) == "v1:sub:tfl"
    assert keys.SUB_CHANGED == "v1:sub:changed"
    assert keys.config(device) == "v1:config:a1b2c3d4e5f6"
    assert keys.pairing(device) == "v1:pairing:a1b2c3d4e5f6"
    assert keys.RENDER_SCREENS == "v1:render:screens"
    assert keys.RENDER_JOBS == "v1:render:jobs"
    assert keys.render_queued(device) == "v1:render:queued:a1b2c3d4e5f6"
    assert keys.frame(device) == "v1:frame:a1b2c3d4e5f6"
    assert keys.energy(device) == "v1:energy:a1b2c3d4e5f6"
    assert keys.spotify(device) == "v1:spotify:a1b2c3d4e5f6"
    assert keys.spotify_top(device) == "v1:spotify-top:a1b2c3d4e5f6"
    assert keys.developer(device) == "v1:developer:a1b2c3d4e5f6"
    assert keys.parcels(device) == "v1:parcels:a1b2c3d4e5f6"
    assert keys.parcels_status(device) == "v1:parcels-status:a1b2c3d4e5f6"
    assert keys.podcasts(device) == "v1:podcasts:a1b2c3d4e5f6"
    assert keys.pace(keys.DEVELOPER, device) == "v1:pace:developer:a1b2c3d4e5f6"
    assert keys.album_art("https://i.scdn.co/image/ab01300") == "v1:art:f0c75b31e316838c7115ebf3205ef753eb4a0353"
    assert keys.SOURCES == (
        "tfl",
        "entur",
        "weather",
        "glow",
        "spotify",
        "developer",
        "parcel",
        "postcode",
        "background",
        "address",
        "nrk",
        "mta",
        "lametro",
        "bikes",
    )
    assert keys.background_place("london-gb-2643743") == "v1:background-place:london-gb-2643743"
    assert keys.CONFIG_PREFIX == "v1:config:"
    assert (keys.PAIRING_TTL_S, keys.FRAME_TTL_S, keys.RENDER_QUEUED_TTL_MS) == (600, 86_400, 60_000)
    assert (keys.ENERGY_TTL_S, keys.SPOTIFY_TTL_S, keys.SPOTIFY_TOP_TTL_S) == (86_400, 180, 7_200)
    assert (keys.ALBUM_ART_TTL_S, keys.DEVELOPER_TTL_S, keys.PACE_TTL_S) == (300, 900, 60)
    assert (keys.PARCELS_TTL_S, keys.PARCELS_STATUS_TTL_S) == (43_200, 86_400)
    assert keys.PODCASTS_TTL_S == 21_600
    # countdown's providers' data, which countdown wrote under these keys before they were the contract's.
    assert keys.departures("490000123W") == "v1:departures:490000123W"
    assert keys.departures("NSR:StopPlace:58381") == "v1:departures:NSR:StopPlace:58381"
    assert keys.weather("london-gb-2643743") == "v1:weather:london-gb-2643743"
    assert keys.tfl_line_status("940GZZLUKNG") == "v1:notices:tfl-lines:940GZZLUKNG"
    assert keys.tfl_stations("940GZZLUKNG") == "v1:notices:tfl-stations:940GZZLUKNG"
    assert keys.tfl_roads("SE17 3LL") == "v1:notices:tfl-roads:SE173LL"
    assert keys.met_office("se17 3ll") == "v1:notices:met-office:SE173LL"
    assert keys.met_office("0150") == "v1:notices:met-office:0150"
    assert keys.BANK_HOLIDAYS == "v1:notices:bank-holidays"
    assert (keys.TFL_NETWORK, keys.TFL_NETWORK_TTL_S) == ("v1:notices:tfl-network", 600)
    assert keys.entur_situations("NSR:Quay:7333") == "v1:notices:entur:NSR:Quay:7333"
    assert keys.ENTUR_SITUATIONS_TTL_S == 900
    assert (keys.DEPARTURES_TTL_S, keys.WEATHER_TTL_S, keys.TFL_LINE_STATUS_TTL_S) == (120, 1_800, 600)
    assert (keys.TFL_STATIONS_TTL_S, keys.TFL_ROADS_TTL_S, keys.MET_OFFICE_TTL_S) == (1_800, 1_800, 1_800)
    assert keys.BANK_HOLIDAYS_TTL_S == 604_800
    assert keys.location("SE17 3LL") == "v1:location:SE173LL"
    assert keys.location("0150") == "v1:location:0150"
    assert keys.location("SE17") == "v1:location:SE17"
    assert keys.floods("se17 3ll") == "v1:notices:floods:SE173LL"
    assert keys.METALERTS == "v1:notices:metalerts"
    assert (keys.LOCATION_TTL_S, keys.FLOODS_TTL_S, keys.METALERTS_TTL_S) == (604_800, 1_800, 1_800)
    assert keys.bins("Thorvald Meyers gate|10|0555|Oslo") == "v1:bins:58be698a862d2efb43a9ac0b5a1749f42cd20fee"
    assert keys.BINS_TTL_S == 129_600


def test_the_github_etag_key_is_the_digest_it_is_given() -> None:
    # The developer provider's GitHub ETag cache, which countdown wrote as github-etag:<SHA-256> before it was here.
    # countdown hashes the request itself, so the builder puts the digest in as it is.
    digest = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
    assert keys.github_etag(digest) == f"v1:github-etag:{digest}"
    assert keys.GITHUB_ETAG_PREFIX == "v1:github-etag:"
    assert keys.GITHUB_ETAG_TTL_S == 3_600


def test_the_bike_share_key_is_what_it_was() -> None:
    # A position as v1:sub:bikes has it, rounded to 4 places.
    assert keys.bikes("40.7580,-73.9855") == "v1:bikes:40.7580,-73.9855"
    assert keys.BIKES_TTL_S == 180


def test_the_new_york_keys_are_what_they_were() -> None:
    assert keys.subscription(keys.MTA) == "v1:sub:mta"
    assert keys.departures("MTA:127") == "v1:departures:MTA:127"
    assert keys.location("10036") == "v1:location:10036"
    assert keys.nws("10036") == "v1:notices:nws:10036"
    assert (keys.MTA_ALERTS, keys.MTA_ALERTS_TTL_S, keys.NWS_TTL_S) == ("v1:notices:mta-alerts", 600, 1_800)


def test_the_los_angeles_keys_are_what_they_were() -> None:
    assert keys.subscription(keys.LAMETRO) == "v1:sub:lametro"
    assert keys.departures("LAMETRO:rail:80122S") == "v1:departures:LAMETRO:rail:80122S"
    assert keys.departures("LAMETRO:bus:3") == "v1:departures:LAMETRO:bus:3"


def test_store_json_is_store_yaml() -> None:
    shipped = json.loads((ROOT / "src" / "countdown_api" / "store.json").read_text(encoding="utf-8"))
    assert shipped == contract()


TAGGED = sorted(name for name, schema in DEFS.items() if "discriminator" in schema)


@pytest.mark.parametrize("name", TAGGED)
def test_each_tagged_union_maps_each_tag_to_its_member(name: str) -> None:
    schema = DEFS[name]
    tag = schema["discriminator"]["propertyName"]
    members = [option["$ref"] for option in schema["oneOf"]]
    assert sorted(schema["discriminator"]["mapping"].values()) == sorted(members)
    for value, ref in schema["discriminator"]["mapping"].items():
        assert DEFS[ref.removeprefix("#/$defs/")]["properties"][tag]["const"] == value


@pytest.mark.parametrize("name", TAGGED)
def test_each_tagged_union_is_a_pydantic_discriminated_union(name: str) -> None:
    # openapi-codegen would write a plain union; generate.py writes these itself, picked by their tag.
    metadata = getattr(models, name).__metadata__
    assert [field.discriminator for field in metadata] == [DEFS[name]["discriminator"]["propertyName"]]


def test_a_config_with_fields_a_newer_server_adds_still_validates() -> None:
    # A render pool that predates a field must not throw the screen's config away, so a config's sections ignore it.
    config = fixtures.load("config_store.json")["value"]
    newer = config | {"brightness": 7, "weather": config["weather"] | {"units": "metric"}}
    newer["style"] = config["style"] | {"contrast": "high"}

    parsed = TypeAdapter(models.ConfigResponse).validate_python(newer)

    assert parsed == TypeAdapter(models.ConfigResponse).validate_python(config)


# --- who owns each key ---------------------------------------------------------------------------------------------

REPOSITORIES = ("countdown-server", "countdown")


@pytest.mark.parametrize("name", sorted(KEYS))
def test_each_key_is_owned_by_a_repository_or_both(name: str) -> None:
    owner = KEYS[name]["owner"]
    owners = owner if isinstance(owner, list) else [owner]
    assert owners, name
    assert len(set(owners)) == len(owners), name
    assert set(owners) <= set(REPOSITORIES), name
    assert keys.OWNERS[name] == tuple(repository for repository in REPOSITORIES if repository in owners)


def test_owners_has_every_key_and_nothing_else() -> None:
    assert list(keys.OWNERS) == list(KEYS)
    assert (keys.OWNER_COUNTDOWN_SERVER, keys.OWNER_COUNTDOWN) == REPOSITORIES


def test_the_owners_are_who_writes_each_key_today() -> None:
    # The broker's own keys are countdown-server's. The providers it used to run (glow, music, developer, parcel, NRK)
    # are countdown's now, with their keys, the developer provider's GitHub ETag cache among them. Its one provider
    # left, the bikes map, writes no key.
    both = {"render_jobs", "render_queued", "pace"}
    server = {"subscription", "sub_changed", "config", "pairing", "render_screens", "background_place"}
    assert {name for name, owners in keys.OWNERS.items() if len(owners) > 1} == both
    assert {name for name, owners in keys.OWNERS.items() if owners == (keys.OWNER_COUNTDOWN_SERVER,)} == server
    assert {name for name, owners in keys.OWNERS.items() if owners == (keys.OWNER_COUNTDOWN,)} == set(
        KEYS
    ) - both - server
    assert keys.OWNERS["github_etag"] == (keys.OWNER_COUNTDOWN,)


# --- the broker's internal API -------------------------------------------------------------------------------------


@pytest.mark.parametrize(("path", "method"), sorted(INTERNAL_OPERATIONS))
def test_each_internal_route_is_its_providers_behind_either_internal_bearer(path: str, method: str) -> None:
    operation = INTERNAL_OPERATIONS[path, method]
    assert method in {"get", "post", "delete"}
    assert path.startswith(f"{internal.PATH_PREFIX}/{operation['x-provider']}/")
    # The token every provider shares, or one from Pocket ID for the provider's own client.
    assert operation["security"] == [{"internalToken": []}, {"internalOAuth": []}]
    assert list(INTERNAL["securitySchemes"]) == ["internalToken", "internalOAuth"]
    for scheme in INTERNAL["securitySchemes"].values():
        assert (scheme["type"], scheme["scheme"]) == ("http", "bearer")
    assert INTERNAL["securitySchemes"]["internalOAuth"]["bearerFormat"] == "JWT"
    refs = _refs(operation)
    assert all(ref.removeprefix("#/$defs/") in DEFS for ref in refs), refs
    # Only the internal API's own schemas, and the store's it answers in (a device id, a show's id, the top lists).
    assert {ref.removeprefix("#/$defs/") for ref in refs} - {"DeviceId"} <= {
        name for name in DEFS if name.startswith("Internal")
    }
    responses = operation["responses"]
    # What every route refuses with: no bearer that checks out, another provider's token, and nothing to check with.
    for status in ("401", "403", "503"):
        assert responses[status]["content"]["application/json"]["schema"] == {"$ref": "#/$defs/InternalError"}
    for status, response in responses.items():
        if status.startswith("2"):
            assert response["headers"]["Cache-Control"]["schema"]["const"] == "no-store", status
        else:
            assert response["content"]["application/json"]["schema"] == {"$ref": "#/$defs/InternalError"}, status
    assert operation["x-examples"]
    for example in operation["x-examples"]:
        assert fixtures.path(example).is_file()


def test_the_internal_routes_are_what_they_were() -> None:
    # What countdown-server serves under /internal/providers, and its providers call.
    assert sorted(INTERNAL_OPERATIONS) == [
        ("/internal/providers/bikes-map/positions", "get"),
        ("/internal/providers/developer/targets", "get"),
        ("/internal/providers/glow/targets", "get"),
        ("/internal/providers/music/devices/{device_id}/spotify-token", "post"),
        ("/internal/providers/music/targets", "get"),
        ("/internal/providers/nrk/owners/{owner_id}/token", "post"),
        ("/internal/providers/nrk/targets", "get"),
        ("/internal/providers/parcel/targets", "get"),
    ]


def test_no_internal_route_reaches_a_devices_client() -> None:
    """The internal API is in no device's route list: not `paths`, so not store.d.ts's routes, client.ts or api.h."""
    ids = {operation["operationId"] for operation in INTERNAL_OPERATIONS.values()}
    assert not ids & {operation["operationId"] for operation in OPERATIONS.values()}
    assert not set(INTERNAL["paths"]) & set(PATHS)
    assert not [path for path in PATHS if path.startswith("/internal")]
    assert not set(INTERNAL["securitySchemes"]) & set(contract()["securitySchemes"])
    generated = [ROOT / "src" / "countdown_api" / name for name in ("client.ts", "store.d.ts")]
    generated += sorted((ROOT / "cpp" / "countdown_api").glob("*.h"))
    for file in generated:
        text = file.read_text(encoding="utf-8")
        assert "/internal" not in text, file.name
        # As a route (store.d.ts's `operations`) or a function (client.ts, api.h); a schema's description may name it.
        assert not [operation_id for operation_id in ids if re.search(rf"\b{operation_id}(Url)?\s*[:(]", text)], (
            file.name
        )


def test_internal_py_is_the_internal_routes() -> None:
    found = {(operation.path_template, operation.method.lower()): operation for operation in internal.OPERATIONS}
    assert list(found) == list(INTERNAL_OPERATIONS)
    for key, operation in found.items():
        spec = INTERNAL_OPERATIONS[key]
        assert operation.operation_id == spec["operationId"]
        assert operation.provider == spec["x-provider"]
        assert operation.params == tuple(re.findall(r"\{(\w+)\}", operation.path_template))
        assert sorted(operation.responses) == sorted(int(status) for status in spec["responses"])
        body = spec.get("requestBody")
        assert operation.request_required == bool(body and body.get("required"))
        assert (operation.request is None) == (body is None)


def test_an_internal_routes_path_has_its_parameters_quoted() -> None:
    assert internal.GET_NRK_TOKEN.path(owner_id="owner/1") == "/internal/providers/nrk/owners/owner%2F1/token"
    assert internal.LIST_NRK_TARGETS.path() == "/internal/providers/nrk/targets"
    with pytest.raises(TypeError):
        internal.GET_NRK_TOKEN.path()
    with pytest.raises(TypeError):
        internal.GET_NRK_TOKEN.path(owner_id="o", device_id="d")
