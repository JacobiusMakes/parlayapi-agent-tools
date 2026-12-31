"""The published rehearsal exercises the installed tool without external traffic."""

import json
import urllib.request
from pathlib import Path
from unittest.mock import patch

NOTEBOOK = Path(__file__).resolve().parents[1] / "examples" / "inspect_a_tool_call.ipynb"


def test_run_all_replays_and_skips_the_live_call(capsys):
    notebook = json.loads(NOTEBOOK.read_text())
    cells = {cell["id"]: "".join(cell["source"]) for cell in notebook["cells"]}
    namespace = {}
    with patch.object(urllib.request, "urlopen", side_effect=AssertionError("unexpected request")):
        for cell_id in ("select-tool", "fixtures", "both-markets", "optional-request"):
            exec(compile(cells[cell_id], cell_id, "exec"), namespace)
    output = capsys.readouterr().out
    assert "Practice Book: North -120, South 105" in output
    assert "market update: 2026-01-10T18:04:00Z" in output
    assert "Empty board\n0 events returned\nNo events could be parsed." in output
    assert "Unexpected response\nTool error. Event count unknown." in output
    assert "Public request skipped." in output
