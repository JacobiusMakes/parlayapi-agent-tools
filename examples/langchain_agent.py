"""A LangChain agent with the ParlayAPI tool belt.

    pip install -e ".[langchain]" langchain langchain-openai   # from the checkout
    export PARLAY_API_KEY=...        # https://parlay-api.com/signup
    export OPENAI_API_KEY=...
    python examples/langchain_agent.py "Who is favored in the next NHL games?"

Without PARLAY_API_KEY set, this still runs: it hands the model only the
keyless tools, so the agent answers from the free demo feed instead of
refusing.
"""

from __future__ import annotations

import os
import sys

from parlayapi_tools.langchain import get_keyless_tools, get_parlayapi_tools


def build_tools():
    if os.environ.get("PARLAY_API_KEY"):
        return get_parlayapi_tools(), "full tool belt"
    return get_keyless_tools(), "keyless demo tools only (PARLAY_API_KEY is unset)"


def main() -> int:
    question = " ".join(sys.argv[1:]) or "What are the next NBA moneylines?"
    tools, mode = build_tools()
    print(f"[{mode}: {', '.join(t.name for t in tools)}]\n")

    try:
        from langchain.agents import create_agent
        from langchain_openai import ChatOpenAI
    except ImportError:
        # No LLM configured. Still show that the tools work on their own.
        print("langchain / langchain-openai not installed, calling a tool directly.\n")
        demo = next(t for t in tools if t.name == "parlayapi_demo_odds")
        result = demo.invoke({"sport_key": "basketball_nba"})
        print(result["summary"] if result["ok"] else result["error"])
        return 0

    if not os.environ.get("OPENAI_API_KEY"):
        print("Set OPENAI_API_KEY to run the agent. The tools themselves work without it.")
        return 2

    agent = create_agent(ChatOpenAI(model="gpt-4o-mini"), tools)
    result = agent.invoke({"messages": [("user", question)]})
    print(result["messages"][-1].content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
