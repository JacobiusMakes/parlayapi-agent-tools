from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage
from parlayapi_client import answer, fetch


class ListSportsTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        def body():
            want = str(tool_parameters.get("search") or "").strip().lower()
            sports = [
                {k: s.get(k) for k in ("key", "title", "group")}
                for s in fetch(self.runtime.credentials, "/sports")
                if s.get("active", True)
            ]
            if want:
                sports = [s for s in sports if want in " ".join(str(v) for v in s.values()).lower()]
            if not sports:
                return "No sport found for that search.", {"sports": []}
            shown = sports if want else sports[:60]
            text = "\n".join(f"{s['key']}: {s['title']}" for s in shown)
            if len(shown) < len(sports):
                text += (
                    f"\n{len(sports) - len(shown)} more. Use the search field, for example soccer."
                )
            return text, {"sports": sports}

        yield from answer(self, body)
