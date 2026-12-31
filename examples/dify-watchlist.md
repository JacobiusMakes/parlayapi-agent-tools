# Check five players with one request

This example works with the five-tool [ParlayAPI Sports Odds plugin for Dify](https://marketplace.dify.ai/plugins/parlayapi/parlayapi) version 0.0.1. The [setup guide](../dify/README.md) explains where to enter a private key. Keep it out of prompts and the Code node.

For an NBA points watchlist, run **List games** with `basketball_nba`. Check both teams and the UTC start before copying the game ID. Run **Get player props** once for that ID with `markets=player_points`, `regions=us` and **Player** blank.

Want to check alternate lines too? Set Markets to `player_points,player_points_alternate` **in that same request**. Keep the Player field blank. Budget two credits per billed check for the pair in one region, even if one market is missing. Prices for a particular game or player are never guaranteed.

The Player filter runs after the request. Putting the tool inside a five-player loop can spend five credits even if some names have no match. Instead, pass its JSON output to a Python Code node as `payload`. Set a second input `watchlist` to comma-separated full names from the response. Declare `summary` as a String output.

```python
import math

def main(payload, watchlist: str) -> dict:
    if isinstance(payload, list) and len(payload) == 1:
        payload = payload[0]
    if not isinstance(payload, dict) or payload.get("ok") is not True:
        return {"summary": "Check the tool response before trying again."}
    rows = payload.get("prices")
    if not isinstance(rows, list):
        return {"summary": "Check the JSON input. Expected a prices list."}

    names = {n.strip().casefold(): n.strip() for n in watchlist.split(",") if n.strip()}
    markets = ("player_points", "player_points_alternate")
    groups = {n: {m: [] for m in markets} for n in names}
    for row in rows:
        if not isinstance(row, dict) or row.get("market") not in markets:
            continue
        name = str(row.get("player") or "").strip().casefold()
        price = row.get("price")
        if name not in groups or type(price) not in (int, float) or not math.isfinite(price):
            continue
        point = row.get("point")
        known = type(point) in (int, float) and math.isfinite(point)
        groups[name][row["market"]].append(point if known else None)

    output = []
    for key, name in names.items():
        total = sum(len(points) for points in groups[key].values())
        parts = [f"{name}: {total} priced " + ("row" if total == 1 else "rows")]
        for market, points in groups[key].items():
            if not points:
                continue
            levels = [str(v) for v in sorted(set(points) - {None})]
            if None in points:
                levels.append("unknown")
            label = "row" if len(points) == 1 else "rows"
            parts.append(f"{market}: {len(points)} {label}, lines {', '.join(levels)}")
        output.append(" | ".join(parts))
    return {"summary": "\n".join(output) or "Enter at least one full name."}
```

## Try the filter without a key

Run the Python function above with this small fictional input. It makes no network calls.

```python
rows = [
    {"market": "player_points", "player": "Alex Lee", "point": 24.5, "price": -110},
    {"market": "player_points", "player": "Alex Lee", "point": 24.5, "price": 105},
    {"market": "player_points_alternate", "player": "Alex Lee", "point": 29.5, "price": 225},
    {"market": "player_points", "player": "Alex Leeman", "price": -115},
    {"market": "player_rebounds", "player": "Alex Lee", "point": 24.5, "price": 110},
]
print(main([{"ok": True, "prices": rows}], "Alex Lee, B. Cruz, C. Liu, D. King, E. Park"))
```

The first line shows Alex Lee’s counts and thresholds.

- **Alex Lee** has 3 priced rows.
- `player_points` has 2 rows at 24.5.
- `player_points_alternate` has 1 row at 29.5.

Three rows give us **two different scoring thresholds**. Alex needs 25 points to clear the first and 30 to clear the second. If you remove both 24.5 rows, the 29.5 line still appears under its own market. The four other names have zero matching priced rows here. A refusal gives a warning.

A line appears once per market even when several books quote it. A missing or nonnumeric threshold appears as `unknown`. Zero means no matching priced rows for that name and these two keys in the supplied response. The default response can omit Under-only offers. The list cannot establish that every available line was returned.

For price comparisons, keep the original JSON. Match the game, player, market, period, side, threshold and settlement rules. Inspect each book and its update time. A single price does not tell you the price on the other side or at the close.

## Size the schedule by game

For a personal project running three hours on 20 days in one month, allow one credit per billed check of one game, one market and one region.

- Every five minutes totals 720 credits. [Free includes 1,000 per month](https://parlay-api.com/signup?utm_source=github&utm_medium=workflow&utm_campaign=dify_props_window&utm_content=free).
- Every minute totals 3,600 credits. [Starter includes 20,000 for $5 per month](https://parlay-api.com/signup?tier=starter&utm_source=github&utm_medium=workflow&utm_campaign=dify_props_window&utm_content=starter).

**Both points markets every five minutes** use up to 1,440 credits for the same 720 scheduled checks with one region and no retries. That exceeds Free if every check bills both markets. [Choose Starter for both at $5 per month](https://parlay-api.com/signup?tier=starter&billing_interval=month&utm_source=github&utm_medium=workflow&utm_campaign=dify_props_window&utm_content=both_points_5min).

Count other games, markets, regions, billed retries and other tools separately. Dify and model usage are separate. Existing account holders can [review usage](https://parlay-api.com/dashboard) before [changing plans](https://parlay-api.com/dashboard/billing).
