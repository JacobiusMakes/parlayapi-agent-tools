import json
import pathlib
import sys

import pytest
import requests
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DATA = ROOT / "tests" / "data"

import parlayapi_client as client  # noqa: E402
from provider.parlayapi import ParlayAPIProvider  # noqa: E402
from tools.get_odds import GetOddsTool  # noqa: E402
from tools.get_player_props import GetPlayerPropsTool  # noqa: E402
from tools.get_scores import GetScoresTool  # noqa: E402
from tools.list_games import ListGamesTool  # noqa: E402
from tools.list_sports import ListSportsTool  # noqa: E402

KEY = "test-key-123"


class Reply:
    def __init__(self, status, body):
        self.status_code, self.body = status, body

    def json(self):
        if self.body is ValueError:
            raise ValueError
        return self.body


@pytest.fixture
def web(monkeypatch):
    state = {"calls": [], "reply": None}

    def get(url, **kw):
        state["calls"].append((url, kw))
        if state["reply"] is not None:
            if isinstance(state["reply"], Exception):
                raise state["reply"]
            return state["reply"]
        name = "props" if "/events/" in url else url.rsplit("/", 1)[1]
        return Reply(200, json.loads((DATA / f"{name}.json").read_text()))

    monkeypatch.setattr(client.requests, "get", get)
    return state


def run(cls, key=KEY, **params):
    tool = cls.from_credentials({"api_key": key})
    out = list(tool.invoke(params))
    assert [m.type.value for m in out] == ["text", "json"]
    return out[0].message.text, out[1].message.json_object


def test_every_declared_file_exists_and_parses():
    provider = yaml.safe_load((ROOT / "provider/parlayapi.yaml").read_text())
    for name in provider["tools"]:
        spec = yaml.safe_load((ROOT / name).read_text())
        assert (ROOT / spec["extra"]["python"]["source"]).is_file()
        assert spec["identity"]["name"] == pathlib.Path(name).stem


def test_odds_name_the_best_price_and_send_the_key_in_a_header(web):
    text, data = run(
        GetOddsTool, sport="basketball_nba", markets="h2h, spreads,totals", max_games=2
    )
    url, kw = web["calls"][0]
    assert url == "https://parlay-api.com/v1/sports/basketball_nba/odds"
    assert kw["headers"]["X-API-Key"] == KEY and KEY not in url and KEY not in str(kw["params"])
    assert kw["params"] == {
        "markets": "h2h,spreads,totals",
        "regions": "us",
        "oddsFormat": "american",
    }
    assert data["ok"] and len(data["games"]) == 2 and data["total"] > 2
    game = data["games"][0]
    for team in (game["home_team"], game["away_team"]):
        best = max(r["price"] for r in game["prices"] if r["market"] == "h2h" and r["name"] == team)
        assert f"{team} {client.american(best)}" in text


def test_spreads_are_compared_only_at_the_same_number():
    rows = [
        dict(market="spreads", name=n, point=p, price=c, book=b)
        for n, p, c, b in (
            ("A", -3.5, -110, "x"),
            ("B", 3.5, -110, "x"),
            ("A", -3.5, -105, "y"),
            ("B", 3.5, -115, "y"),
            ("A", -2.5, 150, "z"),
        )
    ]
    assert client.best_lines(rows) == [
        "  spreads, best of 2 sources: A -3.5 -105 (y), B +3.5 -110 (x)"
    ]


def test_team_filter_and_nothing_found(web):
    text, data = run(GetOddsTool, sport="basketball_nba", team="Cavaliers")
    assert data["games"] and all(
        "Cavaliers" in g["home_team"] + g["away_team"] for g in data["games"]
    )
    text, data = run(GetOddsTool, sport="basketball_nba", team="Nobody FC")
    assert data["ok"] and data["games"] == [] and "No prices" in text


def test_player_props(web):
    text, data = run(
        GetPlayerPropsTool,
        sport="basketball_nba",
        game_id="046360837a3cbcab7153f0758a8cb503",
        markets="player_points",
        player="mobley",
    )
    assert "Evan Mobley player_points 17.5: Over -132 Sleeper" in text
    assert {r["player"] for r in data["prices"]} == {"Evan Mobley"}


def test_two_spellings_of_one_market_are_one_line(web):
    def book(name, key, *outcomes):
        return {
            "key": name,
            "title": name,
            "markets": [
                {
                    "key": key,
                    "outcomes": [
                        {
                            "name": f"{side} Joe Doe",
                            "description": "Joe Doe",
                            "price": price,
                            "point": 214.5,
                        }
                        for side, price in outcomes
                    ],
                }
            ],
        }

    web["reply"] = Reply(
        200,
        {
            "away_team": "A",
            "home_team": "B",
            "commence_time": "t",
            "bookmakers": [
                book("x", "player_pass_yds", ("Over", -110), ("Under", -110)),
                book("y", "player_passing_yards", ("Yes", -115)),
            ],
        },
    )
    text, data = run(
        GetPlayerPropsTool,
        sport="americanfootball_nfl",
        game_id="abcd1234",
        markets="player_pass_yds",
    )
    assert "Joe Doe player_pass_yds 214.5: Over -110 x, -115 y; Under -110 x" in text
    assert [r["market"] for r in data["prices"]][-1] == "player_passing_yards"


@pytest.mark.parametrize("game_id", ["", "../../usage", "a b"])
def test_a_bad_game_id_sends_nothing(web, game_id):
    _, data = run(
        GetPlayerPropsTool, sport="basketball_nba", game_id=game_id, markets="player_points"
    )
    assert not data["ok"] and web["calls"] == []


@pytest.mark.parametrize("sport", ["", "../usage", "NBA odds", "a" * 200])
def test_a_bad_sport_sends_nothing(web, sport):
    _, data = run(GetOddsTool, sport=sport)
    assert not data["ok"] and "sport key" in data["message"] and web["calls"] == []


def test_games_sports_and_scores(web):
    text, data = run(ListGamesTool, sport="basketball_nba", max_games=3)
    assert (
        len(data["games"]) == 3
        and data["games"][0]["id"] in text
        and "more games not shown" in text
    )
    text, data = run(ListSportsTool, search="nfl")
    assert "americanfootball_nfl: NFL" in text
    text, data = run(ListSportsTool)
    assert "Use the search field" in text and len(data["sports"]) > 60
    text, data = run(GetScoresTool, sport="basketball_nba", days_back=1)
    assert "Washington Wizards 123, Portland Trail Blazers 113 (final" in text
    assert web["calls"][-1][1]["params"] == {"daysFrom": 1}


@pytest.mark.parametrize(
    "reply,part",
    [
        (Reply(401, {"detail": {"message": "Invalid key"}}), "did not accept this key"),
        (Reply(429, {"detail": {"message": "Credits used up"}}), "Credits used up"),
        (Reply(400, {"detail": {"message": "Unknown sport key"}}), "Unknown sport key"),
        (Reply(500, ValueError), "status 500"),
        (Reply(200, ValueError), "could not be read"),
        (requests.ConnectionError(f"https://x/?k={KEY}"), "did not answer"),
    ],
)
def test_refusals_are_answers_and_never_repeat_the_key(web, reply, part):
    web["reply"] = reply
    text, data = run(GetOddsTool, sport="basketball_nba")
    assert part in text and data["ok"] is False and KEY not in text + json.dumps(data)


def test_key_check(web):
    provider = ParlayAPIProvider()
    web["reply"] = Reply(200, {})
    provider.validate_credentials({"api_key": f" {KEY} "})
    assert (
        web["calls"][0][0].endswith("/v1/usage")
        and web["calls"][0][1]["headers"]["X-API-Key"] == KEY
    )
    web["reply"] = Reply(429, {})
    provider.validate_credentials({"api_key": KEY})
    for reply, key in ((Reply(401, {}), KEY), (Reply(200, {}), ""), (Reply(200, {}), "bad key")):
        web["reply"] = reply
        with pytest.raises(Exception, match="key"):
            provider.validate_credentials({"api_key": key})


@pytest.mark.parametrize("cls", [GetOddsTool, GetScoresTool, ListGamesTool, ListSportsTool])
def test_an_unexpected_answer_is_said_plainly(web, cls):
    web["reply"] = Reply(200, {"message": "x"})
    text, data = run(cls, sport="basketball_nba")
    assert data["ok"] is False and "could not be read" in text
    web["reply"] = Reply(200, ["x", None])
    assert run(cls, sport="basketball_nba")[1]["ok"]


def test_an_unexpected_props_answer(web):
    web["reply"] = Reply(200, [])
    _, data = run(GetPlayerPropsTool, sport="basketball_nba", game_id="abcd1234", markets="x")
    assert data["ok"] is False


def test_a_scorer_market_keeps_the_player_name(web):
    outcomes = [{"name": "Josh Allen", "description": "Josh Allen", "price": 120}]
    web["reply"] = Reply(
        200,
        {
            "away_team": "A",
            "home_team": "B",
            "bookmakers": [
                {"title": "X", "markets": [{"key": "player_anytime_td", "outcomes": outcomes}]}
            ],
        },
    )
    text, _ = run(GetPlayerPropsTool, sport="americanfootball_nfl", game_id="abcd1234", markets="x")
    assert "Josh Allen player_anytime_td: Yes +120 X" in text


def test_opposite_spreads_are_two_lines():
    rows = [
        dict(market="spreads", name=n, point=p, price=c, book=b)
        for n, p, c, b in (
            ("H", -1.5, 150, "X"),
            ("A", 1.5, -180, "X"),
            ("H", 1.5, -200, "Y"),
            ("A", -1.5, 170, "Y"),
        )
    ]
    assert client.best_lines(rows) == [
        "  spreads, best of 1 source: H -1.5 +150 (X), A +1.5 -180 (X)"
    ]


def test_a_game_without_scores_is_not_in_progress(web):
    scores = [{"name": "A", "score": None}, {"name": "B", "score": None}]
    web["reply"] = Reply(200, [{"commence_time": "t", "completed": False, "scores": scores}])
    assert run(GetScoresTool, sport="basketball_nba")[0] == "A, B (no score yet, start t)"
