from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from parlayapi_client import about, answer, fetch, int_param, sport_param


class GetScoresTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        def body():
            sport = sport_param(tool_parameters.get("sport"))
            days = int_param(tool_parameters.get("days_back"), 0, 0, 3)
            games = [
                g
                for g in fetch(
                    self.runtime.credentials,
                    f"/sports/{sport}/scores",
                    {"daysFrom": days} if days else None,
                )
                if about(g, tool_parameters.get("team")) and g.get("scores")
            ]
            games.sort(key=lambda g: str(g.get("commence_time")))
            out = [
                {
                    "id": g.get("id"),
                    "commence_time": g.get("commence_time"),
                    "completed": g.get("completed"),
                    "scores": {
                        s.get("name"): s.get("score") for s in g["scores"] if isinstance(s, dict)
                    },
                    "updated": g.get("last_update"),
                }
                for g in games
            ]
            if not out:
                return "No scores found for that choice.", {"games": []}
            text = []
            for g in out:
                known = all(score is not None for score in g["scores"].values())
                state = "final" if g["completed"] else "in progress" if known else "no score yet"
                sides = ", ".join(f"{n} {s}" if known else str(n) for n, s in g["scores"].items())
                text.append(f"{sides} ({state}, start {g['commence_time']})")
            return "\n".join(text), {"games": out}

        yield from answer(self, body)
