# Check five players with one request

This example works with the five-tool [ParlayAPI Sports Odds plugin for Dify](https://marketplace.dify.ai/plugins/parlayapi/parlayapi) version 0.0.1. The [setup guide](../dify/README.md) explains where to enter a private key. Keep it out of prompts and the Code node.

For an NBA points watchlist, run **List games** with `basketball_nba`. Check both teams and the UTC start before copying the game ID. Run **Get player props** once for that ID with `markets=player_points`, `regions=us` and **Player** blank.

The Player filter runs after the request. Putting the tool inside a five-player loop can spend five credits even if some names have no match. Instead, pass its JSON output to a Python Code node as `payload`. Set a second input `watchlist` to comma-separated full names from the response. Declare `summary` as a String output.

```python
def main(payload, watchlist: str) -> dict:
    if isinstance(payload, list) and len(payload) == 1:
        payload = payload[0]
    if not isinstance(payload, dict) or payload.get("ok") is not True:
        return {"summary": "Check the tool response before trying again."}
    rows = payload.get("prices")
    if not isinstance(rows, list):
        return {"summary": "Check the JSON input. Expected a prices list."}
    names = {n.strip().casefold(): n.strip() for n in watchlist.split(",") if n.strip()}
    counts = dict.fromkeys(names, 0)
    for row in rows:
        if not isinstance(row, dict) or row.get("market") != "player_points":
            continue
        name = str(row.get("player") or "").strip().casefold()
        if name in counts and row.get("price") is not None:
            counts[name] += 1
    lines = [f"{names[n]}: {counts[n]} priced rows" for n in names]
    return {"summary": "\n".join(lines) or "Enter at least one full name."}
```

## Try the filter without a key

Run the Python function above with this small fictional input. It makes no network calls.

```python
rows = [
    {"market": "player_points", "player": "Alex Lee", "price": -110},
    {"market": "player_points", "player": "Alex Lee", "price": 105},
    {"market": "player_points", "player": "Alex Leeman", "price": -115},
    {"market": "player_rebounds", "player": "Alex Lee", "price": 110},
]
print(main([{"ok": True, "prices": rows}], "Alex Lee, B. Cruz, C. Liu, D. King, E. Park"))
```

Alex Lee has two priced rows. Each other name has zero. Matching just part of the name would pick up Alex Leeman too. A refusal gives a message asking you to check the response instead of reporting five zeroes.

A player with Over and Under at three sources can have six rows. Alternate lines can add more. Zero means no matching priced row in this response. Before comparing prices, match the game, player, market, side, line and settlement rules. Check each row's update time.

## Size the schedule by game

For a personal project running three hours on 20 days in one month, allow one credit per billed check of one game, one market and one region.

- Every five minutes totals 720 credits. [Free includes 1,000 per month](https://parlay-api.com/signup?utm_source=github&utm_medium=workflow&utm_campaign=dify_props_window&utm_content=free).
- Every minute totals 3,600 credits. [Starter includes 20,000 for $5 per month](https://parlay-api.com/signup?tier=starter&utm_source=github&utm_medium=workflow&utm_campaign=dify_props_window&utm_content=starter).

Count other games, markets, regions, billed retries and other tools separately. Dify and model usage are separate. Existing account holders can [review usage](https://parlay-api.com/dashboard) before [changing plans](https://parlay-api.com/dashboard/billing).
