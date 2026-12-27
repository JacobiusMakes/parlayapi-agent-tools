from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from parlayapi_client import about, answer, fetch, int_param, sport_param, title


class ListGamesTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        def body():
            sport = sport_param(tool_parameters.get("sport"))
            limit = int_param(tool_parameters.get("max_games"), 20, 1, 100)
            games = [
                g
                for g in fetch(self.runtime.credentials, f"/sports/{sport}/events")
                if about(g, tool_parameters.get("team"))
            ]
            games.sort(key=lambda g: str(g.get("commence_time")))
            out = [
                {k: g.get(k) for k in ("id", "commence_time", "away_team", "home_team")}
                for g in games[:limit]
            ]
            if not out:
                return "No games found.", {"games": [], "total": 0}
            text = "\n".join(f"{title(g)} (game id {g['id']})" for g in out)
            if len(games) > len(out):
                text += f"\n{len(games) - len(out)} more games not shown."
            return text, {"games": out, "total": len(games)}

        yield from answer(self, body)
