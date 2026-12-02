import io
import json
import urllib.request

import pytest

from parlayapi_tools.core import ParlayAPIClient, ParlayAPIError
from parlayapi_tools.openai_schemas import TOOL_SPECS


def fake_response(monkeypatch, payload):
    requests = []

    def respond(request, timeout):
        requests.append(request)
        return io.BytesIO(json.dumps(payload).encode())

    monkeypatch.setattr(urllib.request, "urlopen", respond)
    return requests


@pytest.mark.parametrize(
    ("method", "payload"),
    [
        ("list_sports", []),
        ("demo_odds", {"events": []}),
        ("demo_positive_ev", {"opportunities": []}),
    ],
)
def test_public_calls_omit_an_existing_key(monkeypatch, method, payload):
    monkeypatch.setenv("PARLAY_API_KEY", "local-fixture")
    requests = fake_response(monkeypatch, payload)
    client = ParlayAPIClient()
    if method == "list_sports":
        assert client.list_sports() == []
    elif method == "demo_odds":
        assert client.demo_odds("basketball_nba").events == ()
    else:
        assert client.demo_positive_ev("basketball_nba").opportunities == ()
    assert len(requests) == 1
    assert requests[0].get_header("X-api-key") is None


@pytest.mark.parametrize(
    ("method", "field"), [("demo_odds", "events"), ("demo_positive_ev", "opportunities")]
)
@pytest.mark.parametrize("malformed", [{}, {"unexpected": []}, None, "unavailable"])
def test_missing_or_unusable_array_is_an_error(monkeypatch, method, field, malformed):
    payload = malformed if isinstance(malformed, dict) else {field: malformed}
    fake_response(monkeypatch, payload)
    with pytest.raises(ParlayAPIError):
        getattr(ParlayAPIClient(), method)("basketball_nba")


def test_tool_descriptions_scope_book_and_ev_coverage():
    text = "\n".join(s.description + json.dumps(s.parameters) for s in TOOL_SPECS).lower()
    assert "pinnacle" not in text
    assert all(len(s.description.encode("utf-8")) <= 1024 for s in TOOL_SPECS)
    odds = next(s for s in TOOL_SPECS if s.name == "parlayapi_get_odds")
    assert "catalogue" in odds.description.lower()
    assert "fixture" in odds.description.lower()
