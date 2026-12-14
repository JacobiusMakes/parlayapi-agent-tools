import io
import json
import runpy
import subprocess
import sys
from email.message import Message
from pathlib import Path
from unittest.mock import MagicMock
from urllib.error import HTTPError

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "odds-check"
SKILL = PLUGIN / "skills" / "sportsbook-coverage"
SCRIPT = SKILL / "scripts" / "board.py"
SAMPLE = SKILL / "examples" / "board.json"
PROGRAM = runpy.run_path(str(SCRIPT))
NBA = "basketball_nba"
BOOKS = ["north", "south"]


def report(data):
    return PROGRAM["inspect"](data, NBA, BOOKS)


@pytest.fixture
def board():
    return json.loads(SAMPLE.read_text())


def test_markets_package_only_one_explicit_skill():
    for base, kind in ((".agents/plugins", "codex"), (".claude-plugin", "claude")):
        catalog = json.loads((ROOT / base / "marketplace.json").read_text())
        assert catalog["name"] == "parlayapi"
        (entry,) = catalog["plugins"]
        path = entry["source"]
        plugin = ROOT / (path["path"] if kind == "codex" else path)
        assert plugin == PLUGIN
        manifest = json.loads((plugin / f".{kind}-plugin/plugin.json").read_text())
        assert entry["name"] == manifest["name"] == "odds-check"
        assert not {"hooks", "mcpServers", "apps"}.intersection(manifest)
        assert list(plugin.rglob("SKILL.md")) == [SKILL / "SKILL.md"]


def test_saved_cli_maps_by_name_and_retains_skipped_games():
    args = [
        sys.executable,
        str(SCRIPT),
        "--league",
        "nba",
        "--books",
        *BOOKS,
        "--file",
        str(SAMPLE),
    ]
    result = json.loads(subprocess.check_output(args))
    assert result["events_seen"] == 3
    assert result["games_with_both_sides_at_both_books"] == 1
    first, second, third = result["games"]
    assert first["books"]["north"]["home"] == -145
    assert first["books"]["south"]["away"] == 130
    assert second["books"]["south"] == {"status": "missing_book"}
    assert third["books"]["south"] == {"status": "need_two_outcomes"}


def test_real_mlb_preview():
    data = json.loads((ROOT / "tests/fixtures/try_baseball_mlb_odds.json").read_text())
    report = PROGRAM["inspect"](data, "baseball_mlb", ["draftkings", "fanduel"])
    assert report["games_with_both_sides_at_both_books"] == report["events_seen"] == 5


@pytest.mark.parametrize("defect", ["book", "market", "side", "line", "clock", "missing", "null"])
def test_dont_merge_quotes_or_invent_a_clock(board, defect):
    books = board["events"][0]["bookmakers"]
    markets = books[0]["markets"]
    offers = markets[0]["outcomes"]
    if defect == "clock":
        markets[0]["last_update"] = "2026-01-01T19:15:00"
        assert report(board)["games"][0]["books"]["north"]["market_time"] is None
        return
    if defect == "book":
        books.append(books[0])
    if defect == "market":
        markets.append(markets[0])
    if defect == "side":
        offers[1] = offers[0]
    if defect == "line":
        offers[0]["point"] = 3
    if defect == "missing":
        markets[0]["key"] = "spreads"
    if defect == "null":
        books[0] = None
    assert report(board)["games_with_both_sides_at_both_books"] == 0


@pytest.mark.parametrize("price", [True, None, "-110", 0, 99, -90, 1.9])
def test_invalid_price(board, price):
    board["events"][0]["bookmakers"][0]["markets"][0]["outcomes"][0]["price"] = price
    assert report(board)["games"][0]["books"]["north"] == {"status": "invalid_american_price"}


@pytest.mark.parametrize(
    "problem", ["wrong_sport", "wrong_event", "null", "count", "duplicate", "error"]
)
def test_invalid_response_is_unknown(board, problem):
    games = board["events"]
    if problem == "wrong_sport":
        board["sport_key"] = "baseball_mlb"
    if problem == "wrong_event":
        games[0]["sport_key"] = "icehockey_nhl"
    if problem == "null":
        games[0] = None
    if problem == "count":
        board["events_returned"] = 4
    if problem == "duplicate":
        games[1]["id"] = games[0]["id"]
    if problem == "error":
        board["error"] = "bad request"
    with pytest.raises(ValueError):
        report(board)


def test_valid_empty_response(board):
    board.update(events=[], events_returned=0)
    assert report(board)["events_seen"] == 0


@pytest.mark.parametrize("problem", ["http", "timeout", "short", "ok"])
def test_one_keyless_attempt(monkeypatch, capsys, problem):
    main = PROGRAM["main"]
    monkeypatch.setattr(sys, "argv", ["check", "--league", "nba", "--live", "--books", *BOOKS])
    opener = MagicMock()
    monkeypatch.setitem(main.__globals__, "build_opener", lambda *a: opener)
    body = SAMPLE.read_bytes()
    response = io.BytesIO(body)
    response.status = 200
    response.headers = Message()
    response.headers["Content-Type"] = "application/json"
    response.headers["Content-Length"] = str(len(body) + (problem == "short"))
    opener.open.return_value = response
    if problem == "http":
        opener.open.side_effect = HTTPError("test", 429, "limited", {}, None)
    elif problem == "timeout":
        opener.open.side_effect = TimeoutError()
    code = main()
    out, err = capsys.readouterr()
    assert opener.open.call_count == 1
    req = opener.open.call_args.args[0]
    assert req.full_url == "https://parlay-api.com/v1/try/basketball_nba/odds"
    assert set(req.headers) == {"Accept", "User-agent"} and req.get_method() == "GET"
    if problem == "ok":
        assert code == 0 and json.loads(out)["games_with_both_sides_at_both_books"] == 1
    else:
        assert code == 1 and out == "" and "unknown" in err


@pytest.mark.parametrize(
    "args", [[], ["--live", "--file", "input"], ["--live", "--books", "ab", "ab"]]
)
def test_require_one_source_and_distinct_books(monkeypatch, args):
    monkeypatch.setattr(sys, "argv", ["check", "--league", "nba", *args])
    with pytest.raises(SystemExit) as exc:
        PROGRAM["main"]()
    assert exc.value.code == 2
