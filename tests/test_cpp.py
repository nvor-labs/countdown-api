"""The C++ headers in cpp/countdown_api: built with the host's compiler, they write what the examples show."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from contract_helpers import check_schema

from countdown_api import fixtures

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def printed(tmp_path_factory: pytest.TempPathFactory) -> list[str]:
    """Build tests/cpp/main.cpp and return the lines it prints: a request each, then an answer."""
    compiler = shutil.which("c++")
    if compiler is None:
        pytest.skip("no C++ compiler (c++) to build the headers with")
    program = tmp_path_factory.mktemp("cpp") / "requests"
    # As strict as the firmware's own native build, and warnings fail it.
    flags = ["-std=c++17", "-Wall", "-Wextra", "-Wpedantic", "-Werror", "-I", str(ROOT / "cpp")]
    subprocess.run([compiler, *flags, str(ROOT / "tests" / "cpp" / "main.cpp"), "-o", str(program)], check=True)  # noqa: S603
    return subprocess.run([str(program)], check=True, capture_output=True, text=True).stdout.splitlines()  # noqa: S603


@pytest.fixture(scope="module")
def requests(printed: list[str]) -> list[tuple[str, str, str, object]]:
    """Return each request main.cpp prints: its method, path, auth and JSON body, None for a request with none."""
    found = []
    for line in printed:
        if line.startswith("answer "):
            continue
        method, path, auth, body = line.split(" ", 3)
        found.append((method, path, auth, json.loads(body) if body else None))
    return found


def test_registering_is_what_the_examples_send(requests: list[tuple[str, str, str, object]]) -> None:
    touchscreen = fixtures.load("touchscreen.json")
    # A field that isn't set is left out: an e-paper screen says no type, a touchscreen no format.
    assert requests[0] == ("POST", "/api/devices/register", "open", touchscreen["epaper_registration"])
    assert requests[1] == ("POST", "/api/devices/register", "open", touchscreen["registration"])
    for _, _, _, body in requests[:2]:
        check_schema("DeviceRegistration", body)


def test_polling_for_a_frame_is_what_the_example_sends(requests: list[tuple[str, str, str, object]]) -> None:
    assert requests[2] == ("POST", "/api/frame", "secret", fixtures.load("frame_poll.json")["report"])
    assert requests[3] == ("POST", "/api/frame", "secret", {})
    for _, _, _, body in requests[2:5]:
        check_schema("FrameReport", body)


def test_a_string_is_escaped_as_json(requests: list[tuple[str, str, str, object]]) -> None:
    line = {"_msg": 'C:\\path\t"quoted"\n\x01 blå', "uptime_ms": 5_000_000_000}
    assert requests[4] == ("POST", "/api/frame", "secret", {"logs": [line]})


def test_asking_for_the_oauth_client_sends_no_body_and_takes_the_bearer(
    requests: list[tuple[str, str, str, object]],
) -> None:
    assert requests[5] == ("POST", "/api/devices/oauth-client", "secret", None)
    assert len(requests) == 6


def test_the_oauth_clients_header_names_the_answers_field(printed: list[str]) -> None:
    # The one answer a device reads the JSON of: its header writes what the example shows, so names the field to read.
    answers = [line.split(" ", 2)[1:] for line in printed if line.startswith("answer ")]
    assert [name for name, _ in answers] == ["DeviceOAuthClient"]
    answer = json.loads(answers[0][1])
    assert answer == fixtures.load("device_oauth_client.json")["answers"]["created"]["answer"]
    check_schema("DeviceOAuthClient", answer)
