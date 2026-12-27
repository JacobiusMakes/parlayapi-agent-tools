"""Requests to one fixed host, and short answers a model can read."""

import re
from collections import Counter
from typing import Any

import requests

BASE = "https://parlay-api.com/v1"
SIGNUP = "https://parlay-api.com/signup"
PRICING = "https://parlay-api.com/pricing"
SPORT = re.compile(r"^[a-z0-9_]{2,80}$")
GAME_ID = re.compile(r"^[A-Za-z0-9_.:@%+-]{4,200}$")
# Some sources spell a prop market in full. The text output shows one name for both.
SAME_MARKET = (
    ("passing_yards", "pass_yds"),
    ("rushing_yards", "rush_yds"),
    ("receiving_yards", "reception_yds"),
    ("passing_tds", "pass_tds"),
    ("rushing_tds", "rush_tds"),
)
LIST = re.compile(r"^[a-z0-9_]+(,[a-z0-9_]+)*$")


class ApiError(Exception):
    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.status = status


def fetch(
    credentials: dict[str, Any],
    path: str,
    params: dict[str, Any] | None = None,
    kind: type = list,
) -> Any:
    """Return the answer. It is a list of objects, or one object with kind=dict."""
    key = str(credentials.get("api_key") or "").strip()
    if not key:
        raise ApiError(f"A ParlayAPI key is needed. A free key needs no card: {SIGNUP}", 401)
    if not key.isascii() or any(c.isspace() for c in key):
        raise ApiError(
            "The ParlayAPI key contains a space or a special character. Copy it again.", 401
        )
    try:
        r = requests.get(
            BASE + path,
            params=params,
            timeout=30,
            allow_redirects=False,
            headers={"X-API-Key": key, "User-Agent": "parlayapi-dify/0.0.1"},
        )
    except requests.RequestException as exc:
        # The exception text is left out on purpose: it can repeat the request.
        raise ApiError("ParlayAPI did not answer in time. Try again in a moment.") from exc
    if r.status_code == 200:
        try:
            data = r.json()
        except ValueError:
            data = None
        if not isinstance(data, kind):
            raise ApiError(
                "ParlayAPI sent an answer that could not be read. Try again in a moment."
            )
        return [row for row in data if isinstance(row, dict)] if kind is list else data
    detail: Any = None
    try:
        detail = r.json().get("detail")
    except (ValueError, AttributeError):
        pass
    said = (
        detail.get("message")
        if isinstance(detail, dict)
        else detail
        if isinstance(detail, str)
        else ""
    )
    said = str(said or "").replace(key, "[key]")[:400]
    if r.status_code == 401:
        raise ApiError(
            f"ParlayAPI did not accept this key. Copy it again from your dashboard, "
            f"or get a free one: {SIGNUP}",
            401,
        )
    if r.status_code in (402, 429):
        raise ApiError(
            said or f"The plan's credits or its request rate are used up. Plans: {PRICING}",
            r.status_code,
        )
    raise ApiError(said or f"ParlayAPI answered with status {r.status_code}.", r.status_code)


def sport_param(value: Any) -> str:
    sport = str(value or "").strip().lower()
    if not SPORT.match(sport):
        raise ApiError(
            "Give a sport key such as americanfootball_nfl or basketball_nba. List "
            "Sports shows all of them."
        )
    return sport


def list_param(value: Any, default: str, what: str) -> str:
    text = re.sub(r"\s+", "", str(value or "")).lower().strip(",") or default
    if text and not LIST.match(text):
        raise ApiError(
            f"{what} must be keys separated by commas, "
            f"for example {default or 'draftkings,fanduel'}."
        )
    return text


def int_param(value: Any, default: int, low: int, high: int) -> int:
    try:
        return max(low, min(high, int(float(value))))
    except (TypeError, ValueError, OverflowError):
        return default


def about(game: dict[str, Any], team: Any) -> bool:
    want = str(team or "").strip().lower()
    return not want or want in f"{game.get('away_team')} {game.get('home_team')}".lower()


def american(price: Any) -> str:
    return f"+{price}" if isinstance(price, (int, float)) and price > 0 else str(price)


def point(value: Any, signed: bool) -> str:
    return "" if value is None else f" {value:+g}" if signed and value else f" {value:g}"


def one_name(market: Any) -> str:
    text = str(market or "")
    for long, short in SAME_MARKET:
        text = text.replace(long, short)
    return text


def rows_of(game: dict[str, Any]) -> list[dict[str, Any]]:
    """One row per price, flat, so that a workflow can filter it."""
    out = []
    for book in game.get("bookmakers") or []:
        for market in book.get("markets") or []:
            for o in market.get("outcomes") or []:
                if o.get("price") is None:
                    continue
                out.append(
                    {
                        "market": market.get("key"),
                        "name": o.get("name"),
                        "player": o.get("description"),
                        "point": o.get("point"),
                        "price": o["price"],
                        "book": book.get("title") or book.get("key"),
                        "updated": market.get("last_update") or book.get("last_update"),
                    }
                )
    return out


def best_lines(rows: list[dict[str, Any]]) -> list[str]:
    """The highest price per outcome. Spreads and totals are only compared at the same number."""
    lines = []
    for market in dict.fromkeys(r["market"] for r in rows):
        mine = [r for r in rows if r["market"] == market]
        spread = "spread" in str(market)
        first = min((str(r["name"]) for r in mine), default="")

        def line(r: dict[str, Any], spread: bool = spread, first: str = first) -> float:
            # -3.5 on one team and +3.5 on the other are one line. +3.5 on the first is another.
            return -r["point"] if spread and str(r["name"]) != first else r["point"]

        common = Counter(line(r) for r in mine if r["point"] is not None).most_common(1)
        if common:
            mine = [r for r in mine if r["point"] is not None and line(r) == common[0][0]]
        best: dict[tuple, dict] = {}
        for r in mine:
            k = (r["name"], r["point"])
            if k not in best or r["price"] > best[k]["price"]:
                best[k] = r
        books = len({r["book"] for r in mine})
        text = ", ".join(
            f"{r['name']}{point(r['point'], spread)} {american(r['price'])} ({r['book']})"
            for r in best.values()
        )
        lines.append(f"  {market}, best of {books} source{'s' if books != 1 else ''}: {text}")
    return lines


def title(game: dict[str, Any]) -> str:
    return f"{game.get('away_team')} at {game.get('home_team')}, {game.get('commence_time')}"


def answer(tool: Any, body: Any) -> Any:
    """Run body() and give its result as text and as JSON. A refusal is an answer, not a crash."""
    try:
        text, data = body()
        ok = True
    except ApiError as exc:
        text, data, ok = str(exc), {}, False
    yield tool.create_text_message(text)
    yield tool.create_json_message({"ok": ok, "message": text, **data})
