"""Compare two saved ParlayAPI NBA preview responses using only local files."""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path


def object_rows(parent, field):
    rows = parent.get(field)
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError(f"Expected {field} to be an array of objects")
    return rows


def label(row, field):
    value = row.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing {field}")
    return value


def reported_clock(row):
    value = row.get("last_update")
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("Invalid last_update timestamp")
    instant = datetime.fromisoformat(
        value.removesuffix("Z") + ("+00:00" if value.endswith("Z") else "")
    )
    if instant.utcoffset() is None:
        raise ValueError("Expected an offset in last_update")
    return value


def quotes(board):
    if (
        not isinstance(board, dict)
        or board.get("sport_key") != "basketball_nba"
        or "error" in board
    ):
        raise ValueError("Expected a successful basketball_nba preview object")
    events = object_rows(board, "events")
    count = board.get("events_returned")
    if type(count) is not int or count != len(events):
        raise ValueError("events_returned must match the events array")
    index = {}
    teams = {}
    for event in events:
        if event.get("sport_key") != "basketball_nba":
            raise ValueError("Unexpected event sport")
        game = label(event, "id")
        home, away = label(event, "home_team"), label(event, "away_team")
        if game in teams or home == away:
            raise ValueError("Ambiguous event or team identity")
        teams[game] = (home, away)
        for book in object_rows(event, "bookmakers"):
            source = label(book, "key")
            for market in object_rows(book, "markets"):
                if label(market, "key") != "h2h":
                    continue
                for outcome in object_rows(market, "outcomes"):
                    side = label(outcome, "name")
                    key = (game, source, side)
                    price = outcome.get("price")
                    if side not in (home, away) or key in index:
                        raise ValueError("Ambiguous moneyline selection")
                    if type(price) is not int or abs(price) < 100:
                        raise ValueError("Expected an integer American moneyline price")
                    index[key] = {
                        "price": price,
                        "market_last_update": reported_clock(market),
                        "book_last_update": reported_clock(book),
                    }
    return index, teams


def compare(earlier, later):
    before, first_teams = quotes(earlier)
    after, last_teams = quotes(later)
    for game in first_teams.keys() & last_teams.keys():
        if first_teams[game] != last_teams[game]:
            raise ValueError("Event teams disagree between files")
    shared = before.keys() & after.keys()
    changes = []
    even_money = []
    for key in sorted(shared):
        old_price, new_price = before[key]["price"], after[key]["price"]
        if old_price == new_price:
            continue
        game, book, side = key
        row = {
            "event_id": game,
            "book": book,
            "market": "h2h",
            "team": side,
            "earlier": before[key],
            "later": after[key],
        }
        if {old_price, new_price} == {-100, 100}:
            even_money.append(row)
        else:
            changes.append(row)
    return {
        "matched_prices": len(shared),
        "unchanged_prices": len(shared) - len(changes),
        "earlier_only_prices": len(before.keys() - after.keys()),
        "later_only_prices": len(after.keys() - before.keys()),
        "price_changes": changes,
        "even_money_notation_changes": even_money,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("earlier", type=Path)
    parser.add_argument("later", type=Path)
    args = parser.parse_args()
    try:
        boards = [
            json.loads(path.read_text(encoding="utf-8-sig")) for path in (args.earlier, args.later)
        ]
        report = compare(*boards)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Cannot compare the saved previews: {exc}\n")
    json.dump(report, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
