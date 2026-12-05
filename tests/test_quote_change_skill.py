import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "nba-quote-changes"


def board(name):
    return json.loads((SKILL / "examples" / f"{name}.json").read_text())


def run(tmp_path, earlier, later):
    paths = [tmp_path / "a.json", tmp_path / "b.json"]
    for path, value in zip(paths, [earlier, later], strict=True):
        path.write_text(json.dumps(value))
    return subprocess.run(
        [sys.executable, SKILL / "scripts" / "compare.py", *paths],
        capture_output=True,
        text=True,
        check=False,
    )


def test_price_move_is_matched_by_identity(tmp_path):
    result = run(tmp_path, board("earlier"), board("later"))
    assert result.returncode == 0
    report = json.loads(result.stdout)
    assert (report["matched_prices"], report["unchanged_prices"]) == (2, 1)
    assert (report["earlier_only_prices"], report["later_only_prices"]) == (0, 2)
    (change,) = report["price_changes"]
    assert (change["event_id"], change["book"], change["team"]) == (
        "fictional-owls-comets",
        "north",
        "Comets",
    )
    assert (change["earlier"]["price"], change["later"]["price"]) == (-110, 105)
    assert change["later"]["book_last_update"] == "2026-12-04T23:00:15Z"
    assert change["later"]["market_last_update"] == "2026-12-04T23:00:12Z"


def test_empty_and_newly_visible_are_distinct(tmp_path):
    later = board("later")
    empty = {**later, "events": [], "events_returned": 0}
    resp = run(tmp_path, later, empty)
    assert resp.returncode == 0
    report = json.loads(resp.stdout)
    assert report["matched_prices"] == report["unchanged_prices"] == 0
    assert report["earlier_only_prices"] == 4
    assert report["price_changes"] == []


def test_book_clock_alone_does_not_move_a_price(tmp_path):
    a = board("earlier")
    b = deepcopy(a)
    book = b["events"][0]["bookmakers"][0]
    book["last_update"] = "2026-12-05T00:00:00Z"
    del book["markets"][0]["last_update"]
    out = run(tmp_path, a, b)
    assert out.returncode == 0
    assert json.loads(out.stdout)["unchanged_prices"] == 2


@pytest.mark.parametrize(
    "fault", ["count", "wrong sport", "duplicate", "decimal", "teams", "error"]
)
def test_invalid_or_unmatched_identity_is_not_a_result(tmp_path, fault):
    a = board("earlier")
    b = deepcopy(a)
    event = b["events"][0]
    outcomes = event["bookmakers"][0]["markets"][0]["outcomes"]
    if fault == "count":
        b["events_returned"] = 0
    elif fault == "wrong sport":
        event["sport_key"] = "baseball_mlb"
    elif fault == "duplicate":
        outcomes.append(outcomes[0])
    elif fault == "decimal":
        outcomes[0]["price"] = 1.91
    elif fault == "teams":
        event["home_team"], event["away_team"] = event["away_team"], event["home_team"]
    else:
        b = {"error": "rate_limited"}
    out = run(tmp_path, a, b)
    assert out.returncode != 0 and not out.stdout and out.stderr


@pytest.mark.parametrize(("old", "new"), [(100, -100), (-100, 100)])
def test_equal_even_money_payouts_are_separate_from_price_moves(tmp_path, old, new):
    a = board("earlier")
    b = board("earlier")
    for doc, value in ((a, old), (b, new)):
        doc["events"][0]["bookmakers"][0]["markets"][0]["outcomes"][0]["price"] = value
    b["events"][0]["bookmakers"][0]["markets"][0]["outcomes"][1]["price"] = 100
    report = json.loads(run(tmp_path, a, b).stdout)
    assert report["matched_prices"] == 2 and report["unchanged_prices"] == 1
    (move,) = report["price_changes"]
    assert (move["team"], move["earlier"]["price"], move["later"]["price"]) == ("Owls", -110, 100)
    (sign,) = report["even_money_notation_changes"]
    assert (sign["team"], sign["earlier"]["price"], sign["later"]["price"]) == ("Comets", old, new)
