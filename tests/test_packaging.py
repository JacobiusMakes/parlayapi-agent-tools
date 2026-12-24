"""Version strings live in three places. Keep them from drifting apart."""

from __future__ import annotations

import pathlib
import re

import parlayapi_tools
from parlayapi_tools.core import ParlayAPIClient

ROOT = pathlib.Path(__file__).resolve().parent.parent
PYPROJECT = (ROOT / "pyproject.toml").read_text()


def _pyproject_version() -> str:
    match = re.search(r'^version = "([^"]+)"', PYPROJECT, re.MULTILINE)
    assert match, "no version in pyproject.toml"
    return match.group(1)


def test_dunder_version_matches_pyproject():
    assert parlayapi_tools.__version__ == _pyproject_version()


def test_user_agent_reports_the_real_version():
    assert ParlayAPIClient().user_agent == (
        f"parlayapi-agent-tools/{parlayapi_tools.__version__}"
    )


def test_optional_extras_are_declared():
    for extra in ("langchain", "llamaindex", "dev"):
        assert f"{extra} = [" in PYPROJECT


def test_adapter_install_hints_use_a_source_that_exists():
    # The package is not on PyPI, so a bare `pip install parlayapi-agent-tools`
    # fails. The hints must point at the wheel on GitHub Releases.
    version = _pyproject_version()
    wheel = f"v{version}/parlayapi_agent_tools-{version}-py3-none-any.whl"
    for name in ("langchain", "llamaindex"):
        source = (ROOT / "parlayapi_tools" / f"{name}.py").read_text()
        assert f"pip install 'parlayapi-agent-tools[{name}] @ " in source
        assert wheel in source.replace('"\n            "', "")


def test_core_declares_no_runtime_dependencies():
    # The whole point of the stdlib only client. If a dependency creeps in
    # here, `pip install parlayapi-agent-tools` stops being free of side
    # effects for someone who only wants the raw JSON schemas.
    assert "dependencies = []" in PYPROJECT
