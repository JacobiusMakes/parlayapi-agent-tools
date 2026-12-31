"""Run the watchlist Code node against actual tool output without contacting an API."""

import json

from test_tools import DATA, ROOT, GetPlayerPropsTool, run


def test_watchlist(monkeypatch):
    # Use the recorded response in memory and count calls at the HTTP boundary.
    import parlayapi_client as client
    from test_tools import Reply

    calls = []
    game = json.loads((DATA / "props.json").read_text())

    def get(url, **kwargs):
        calls.append((url, kwargs["params"]))
        return Reply(200, game)

    monkeypatch.setattr(client.requests, "get", get)
    args = dict(sport="basketball_nba", game_id=game["id"], markets="player_points")
    _, report = run(GetPlayerPropsTool, **args)
    assert len(calls) == 1
    assert calls[0][1] == {"markets": "player_points", "regions": "us", "oddsFormat": "american"}
    guide = (ROOT.parent / "examples" / "dify-watchlist.md").read_text()
    example, demo = [part.split("```")[0] for part in guide.split("```python\n")[1:]]
    namespace = {}
    exec(example, namespace)
    exec(demo, namespace)
    summarize = namespace["main"]
    assert summarize([{"ok": True, "prices": namespace["rows"]}], "Alex Lee") == {
        "summary": (
            "Alex Lee: 3 priced rows | player_points: 2 rows, lines 24.5"
            " | player_points_alternate: 1 row, lines 29.5"
        )
    }
    names = " evan mobley, AJ Dybantsa, Evan, Missing, Other "
    for data in (report, [report]):
        result = summarize(data, names)["summary"].splitlines()
        assert result == [
            "evan mobley: 6 priced rows | player_points: 6 rows, lines 17.5",
            "AJ Dybantsa: 6 priced rows | player_points: 6 rows, lines 18.5",
            "Evan: 0 priced rows",
            "Missing: 0 priced rows",
            "Other: 0 priced rows",
        ]
    for data in (None, [], [report, report], {"ok": False}, {"ok": True}):
        assert summarize(data, names)["summary"].startswith("Check")
    assert summarize({"ok": True, "prices": []}, "A")["summary"] == "A: 0 priced rows"
    assert len(calls) == 1
    for player in names.split(","):
        run(GetPlayerPropsTool, player=player, **args)
    assert calls[1:] == calls[:1] * 5
