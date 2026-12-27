from collections.abc import Generator
from typing import Any
from urllib.parse import quote, unquote

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from parlayapi_client import (
    GAME_ID,
    ApiError,
    american,
    answer,
    fetch,
    list_param,
    one_name,
    rows_of,
    sport_param,
    title,
)


class GetPlayerPropsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        def body():
            p = tool_parameters
            sport = sport_param(p.get("sport"))
            game = str(p.get("game_id") or "").strip()
            if not GAME_ID.match(game):
                raise ApiError("Give the game id from List Games.")
            params = {
                "markets": list_param(p.get("markets"), "", "Markets"),
                "regions": list_param(p.get("regions"), "us", "Regions"),
                "oddsFormat": "american",
            }
            if not params["markets"]:
                raise ApiError(
                    "Give at least one market, for example player_points or player_pass_yds."
                )
            books = list_param(p.get("bookmakers"), "", "Bookmakers")
            if books:
                params["bookmakers"] = books
            data = fetch(
                self.runtime.credentials,
                f"/sports/{sport}/events/{quote(unquote(game), safe='')}/odds",
                params,
                dict,
            )
            want = str(p.get("player") or "").strip().lower()
            rows = [
                r
                for r in rows_of(data)
                if not want or want in str(r["player"] or r["name"]).lower()
            ]
            if not rows:
                return "No prices for that choice in this game right now.", {"prices": []}
            groups: dict[tuple, dict[str, list[str]]] = {}
            for r in rows:
                side = str(r["name"])
                if r["player"]:
                    first = side.split(" ", 1)[0]
                    if first in ("Over", "Under", "Yes", "No"):
                        side = first
                    elif side == r["player"]:
                        side = "Yes"
                if side == "Yes" and r["point"] is not None:
                    side = "Over"  # one-sided offers such as "215 or more yards"
                at = groups.setdefault((r["player"] or "", one_name(r["market"]), r["point"]), {})
                at.setdefault(side, []).append(f"{american(r['price'])} {r['book']}")
            text = [title(data)]
            for (player, market, line), sides in list(groups.items())[:60]:
                text.append(
                    f"{player} {market}{'' if line is None else f' {line:g}'}: "
                    + "; ".join(f"{s} {', '.join(v)}" for s, v in sides.items())
                )
            if len(groups) > 60:
                text.append(
                    f"{len(groups) - 60} more lines in the JSON output. Name a player to narrow it."
                )
            text.append("Prices change. Check the source before relying on one.")
            return "\n".join(text), {
                "game": {k: data.get(k) for k in ("id", "commence_time", "away_team", "home_team")},
                "prices": rows,
            }

        yield from answer(self, body)
