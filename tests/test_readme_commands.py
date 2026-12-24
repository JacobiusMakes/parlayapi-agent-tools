"""The README's ``python -c`` commands must paste into Windows shells too.

cmd.exe does not treat single quotes as quoting, and Windows PowerShell 5.1
drops double quotes inside an argument. Only a double-quoted program with no
inner double quote, and nothing a POSIX shell or PowerShell would expand,
reaches Python unchanged in all of them.
"""

import re
from pathlib import Path

README = Path(__file__).resolve().parents[1] / "README.md"


def test_python_c_commands_are_portable():
    lines = README.read_text(encoding="utf-8").splitlines()
    commands = [line.strip() for line in lines if re.match(r"\s*(python3?|py) -c ", line)]
    assert commands
    for command in commands:
        match = re.fullmatch(r'(?:python3?|py) -c "([^"$`\\!%]+)"', command)
        assert match, command
        compile(match.group(1), "README.md", "exec")
