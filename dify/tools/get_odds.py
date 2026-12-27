from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from parlayapi_client import (
    about,
    answer,
    best_lines,
    fetch,
    int_param,
    list_param,
    rows_of,
    sport_param,
    title,
)


class GetOddsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        def body():
            p = tool_parameters
            sport = sport_param(p.get("sport"))
            limit = int_param(p.get("max_games"), 5, 1, 20)
            params = {
                "markets": list_param(p.get("markets"), "h2h", "Markets"),
                "regions": list_param(p.get("regions"), "us", "Regions"),
                "oddsFormat": "american",
            }
            books = list_param(p.get("bookmakers"), "", "Bookmakers")
            if books:
                params["bookmakers"] = books
            games = [
                g
                for g in fetch(self.runtime.credentials, f"/sports/{sport}/odds", params)
                if g.get("bookmakers") and about(g, p.get("team"))
            ]
            games.sort(key=lambda g: str(g.get("commence_time")))
            out, text = [], []
            for g in games[:limit]:
                rows = [{k: v for k, v in r.items() if k != "player"} for r in rows_of(g)]
                out.append(
                    {
                        "id": g.get("id"),
                        "commence_time": g.get("commence_time"),
                        "away_team": g.get("away_team"),
                        "home_team": g.get("home_team"),
                        "prices": rows,
                    }
                )
                text.append("\n".join([title(g), *best_lines(rows)]))
            if not out:
                return "No prices found for that choice right now.", {"games": [], "total": 0}
            if len(games) > len(out):
                text.append(
                    f"{len(games) - len(out)} more games not shown. Raise max_games or name a team."
                )
            text.append("Prices change. Check the source before relying on one.")
            return "\n".join(text), {"games": out, "total": len(games)}

        yield from answer(self, body)
