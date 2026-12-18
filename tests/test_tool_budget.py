"""Compare offline estimates with the actual function-calling request shape."""

from pathlib import Path
from runpy import run_path

import pytest

from parlayapi_tools import ParlayAPIClient
from parlayapi_tools.openai_schemas import dispatch

estimate = run_path(str(Path(__file__).resolve().parents[1] / "examples" / "tool_budget.py"))[
    "estimate"
]


def call(**overrides):
    args = {"sport_key": "basketball_nba", **overrides}
    return {"name": "parlayapi_get_odds", "arguments": args}


@pytest.mark.parametrize(
    ("args", "markets", "regions", "cost"),
    [
        ({}, "h2h", "us", 1),
        (
            {"sport_key": "americanfootball_nfl", "markets": "spreads,totals"},
            "spreads,totals",
            "us",
            2,
        ),
        ({"sport_key": "icehockey_nhl", "regions": "uk,eu"}, "h2h", "uk,eu", 2),
        (
            {"markets": "h2h,totals,spreads", "regions": "uk,eu,us"},
            "h2h,totals,spreads",
            "uk,eu,us",
            9,
        ),
    ],
)
def test_estimate_matches_dispatched_odds_request(monkeypatch, args, markets, regions, cost):
    requests = []

    def capture(path, params, *, needs_key):
        requests.append((path, {k: v for k, v in params.items() if v is not None}, needs_key))
        return []

    client = ParlayAPIClient(api_key="dummy-offline-only")
    monkeypatch.setattr(client, "_request", capture)
    request = call(**args)
    assert estimate(request)["per_check"] == cost
    result = dispatch(request["name"], request["arguments"], client=client)
    assert result["ok"]
    query = {"markets": markets, "regions": regions, "oddsFormat": "american"}
    sport = args.get("sport_key", "basketball_nba")
    assert requests == [(f"/v1/sports/{sport}/odds", query, True)]


def test_budget_boundaries_and_whole_checks():
    assert estimate(call()) == {"per_check": 1, "total": 720, "fits": True, "max_checks": 1000}
    request = call(markets="h2h,spreads", regions="us")
    assert estimate(request) == {"per_check": 2, "total": 1440, "fits": False, "max_checks": 500}
    assert estimate(request, checks=500)["fits"] is True
    assert estimate(request, checks=501, credits=1001)["fits"] is False
    assert estimate(request, credits=1001)["max_checks"] == 500
    assert estimate(request, credits=0)["max_checks"] == 0
    assert estimate(call(markets="h2h,spreads", regions="us,uk"))["total"] == 2880


@pytest.mark.parametrize(
    "invalid",
    [
        None,
        [],
        {},
        {"name": "parlayapi_get_odds"},
        {"arguments": {}},
        dict(call(), name="parlayapi_demo_odds"),
        dict(call(), api_key="unexpected"),
        dict(call(), arguments=[]),
        dict(call(), arguments={}),
        call(api_key="unexpected"),
        call(include_live=False),
        call(sport_key="nba"),
        call(sport_key=["basketball_nba"]),
        call(markets=None),
        call(regions=["us"]),
        call(markets="h2h,h2h"),
        call(markets="props"),
        call(markets=""),
        call(markets="h2h,"),
        call(markets="h2h, spreads"),
        call(regions=" us"),
        call(regions="uk,uk"),
        call(regions="au"),
        call(regions=""),
        call(regions="uk,,eu"),
    ],
)
def test_rejects_unpriced_or_ambiguous_call(invalid):
    with pytest.raises(ValueError):
        estimate(invalid)


@pytest.mark.parametrize("field", ["checks", "credits"])
@pytest.mark.parametrize("value", [True, False, -1, 1.5, "5", None])
def test_rejects_invalid_counts(field, value):
    with pytest.raises(ValueError):
        estimate(call(), **{field: value})


def test_checks_must_be_positive():
    with pytest.raises(ValueError):
        estimate(call(), checks=0)
