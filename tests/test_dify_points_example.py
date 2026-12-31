"""Run the exact Code node without a plugin installation or live data."""

from pathlib import Path


def summary(rows):
    guide = Path(__file__).parents[1] / "examples" / "dify-watchlist.md"
    code = guide.read_text().split("```python\n")[1].split("```")[0]
    namespace = {}
    exec(code, namespace)
    return namespace["main"]([{"ok": True, "prices": rows}], "Alex Lee")["summary"]


def test_alternate_only_is_not_a_missing_player():
    row = dict(player="Alex Lee", market="player_points_alternate", point=29.5, price=225)
    assert summary([row]) == "Alex Lee: 1 priced row | player_points_alternate: 1 row, lines 29.5"
    assert summary([dict(row, price=None)]) == "Alex Lee: 0 priced rows"


def test_same_threshold_in_separate_markets_and_unknowns():
    base = dict(player="Alex Lee", market="player_points", point=24.5, price=-115)
    alt = dict(base, market="player_points_alternate")
    rows = [
        base,
        dict(alt, point=29.5),
        dict(alt, point=None),
        dict(alt, point=9.5),
        alt,
        dict(alt, price=100),
        dict(alt, point=32.5, price=None),
        dict(alt, player="Alex Leeman", point=33.5),
        dict(alt, market="player_points_1st_quarter"),
    ]
    assert summary(rows) == (
        "Alex Lee: 6 priced rows | player_points: 1 row, lines 24.5"
        " | player_points_alternate: 5 rows, lines 9.5, 24.5, 29.5, unknown"
    )
