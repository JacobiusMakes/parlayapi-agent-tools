"""Estimate a proposed pregame odds request locally, before dispatching it."""

SPORTS = {"basketball_nba", "americanfootball_nfl", "icehockey_nhl"}
MARKETS = {"h2h", "spreads", "totals"}
REGIONS = {"us", "uk", "eu"}


def count_items(value, supported):
    if not isinstance(value, str):
        raise ValueError("Expected comma-separated names.")
    items = value.split(",")
    if len(items) != len(set(items)) or not set(items) <= supported:
        raise ValueError("Use distinct supported names with no spaces or empty fields.")
    return len(items)


def estimate(call, *, checks=720, credits=1000):
    """Budget one standard call per check, counting every market and region."""
    if type(checks) is not int or checks <= 0 or type(credits) is not int or credits < 0:
        raise ValueError("Use a positive check count and a nonnegative whole credit budget.")
    if not isinstance(call, dict) or set(call) != {"name", "arguments"}:
        raise ValueError("Pass a tool name and a dictionary of proposed arguments.")
    if call["name"] != "parlayapi_get_odds":
        raise ValueError("Only the standard keyed odds tool is covered.")
    args = call["arguments"]
    if not isinstance(args, dict) or set(args) - {"sport_key", "markets", "regions"}:
        raise ValueError("Use only sport_key and optional markets and regions.")
    sport = args.get("sport_key")
    if not isinstance(sport, str) or sport not in SPORTS:
        raise ValueError("Choose the NBA, NFL or NHL sport key.")
    markets = count_items(args.get("markets", "h2h"), MARKETS)
    regions = count_items(args.get("regions", "us"), REGIONS)
    cost = markets * regions
    return {
        "per_check": cost,
        "total": cost * checks,
        "fits": cost * checks <= credits,
        "max_checks": credits // cost,
    }


if __name__ == "__main__":
    # Six hours per day for 30 days. Poll at the start of each 15-minute interval.
    for markets, regions in [("h2h", "us"), ("h2h,spreads", "us"), ("h2h,spreads", "us,uk")]:
        proposed = {
            "name": "parlayapi_get_odds",
            "arguments": {"sport_key": "basketball_nba", "markets": markets, "regions": regions},
        }
        print(markets, regions, estimate(proposed))
