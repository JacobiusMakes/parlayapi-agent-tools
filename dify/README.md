# ParlayAPI Sports Odds for Dify

Sports odds, player props, games and scores from about 30 sportsbooks, exchanges and fantasy apps, for your Dify agents and workflows. Five tools that only read. They place no bets.

## Setup

1. Get a free key at https://parlay-api.com/signup?utm_source=dify&utm_medium=marketplace&utm_campaign=dify_readme (1,000 credits a month, no card).
2. In Dify, open **Plugins**, install **ParlayAPI Sports Odds** and choose **Authorize**.
3. Paste the key and save. The check costs no credits.

## Tools

| Tool | What it returns | Credits |
|---|---|---|
| List sports | Sports and leagues with their keys | 0 |
| List games | Upcoming and current games with their ids | 0 |
| Get odds | Moneyline, spread and total prices per source, and the best price per side | 1 per market and region |
| Get player props | Over and under lines of one game | 1 per market and region |
| Get scores | Current and recent scores | 1, or 2 with days back |

Every tool returns the same result as text for a model and as JSON for a workflow. When something is refused (a wrong key, no credits left, an unknown sport) the tool says why, and `ok` is false.

## Usage

Things to ask an agent that has these tools:

- "Which source has the best moneyline on tonight's Lakers game?"
- "Compare the spread and the total of the next three NFL games."
- "Show the points lines of one player in tonight's game, by source."

In a workflow: List games, take the `id` of one game, then Get player props with `sport` = `basketball_nba` and `markets` = `player_points`.

Good to know:

- Odds are in American format. Times are UTC.
- Not every source has every game or market, and prices change. Check the source before relying on one.
- Use `bookmakers` to name sources, for example `draftkings,fanduel`. The keys are listed at https://parlay-api.com/v1/bookmakers.

## Check five players with one request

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

A player with Over and Under at three sources can have six rows. Alternate lines can add more. Zero means no matching priced row in this response. Before comparing payouts, match the game, player, market, side, line and settlement rules. Check each row's update time.

### Size the schedule by game

For a personal project running three hours on 20 days, allow one credit per billed check of one game, one market and one region.

- Every five minutes totals 720 credits. [Free includes 1,000 per month](https://parlay-api.com/signup?utm_source=dify&utm_medium=marketplace&utm_campaign=dify_props_window&utm_content=free).
- Every minute totals 3,600 credits. [Starter includes 20,000 for $5 per month](https://parlay-api.com/signup?tier=starter&utm_source=dify&utm_medium=marketplace&utm_campaign=dify_props_window&utm_content=starter).

Count other games, markets, regions, billed retries and other tools separately. Dify and model usage are separate. Existing account holders can [review usage](https://parlay-api.com/dashboard) before [changing plans](https://parlay-api.com/dashboard/billing).

## Connection

The plugin needs outgoing HTTPS to one host, `parlay-api.com`. Your key is sent in a request header, never in an address. It needs no inbound port and no storage.

## Limits

The free plan has 1,000 credits a month. Plans: https://parlay-api.com/pricing. Documentation: https://parlay-api.com/docs.

## Source and help

Source code (MIT): https://github.com/JacobiusMakes/parlayapi-agent-tools, folder `dify`. Questions: support@parlay-api.com.

For people aged 21 or over, where that is lawful. In the US, help with gambling problems is available at 1-800-MY-RESET.
