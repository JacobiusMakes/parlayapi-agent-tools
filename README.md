# parlayapi-agent-tools

[![ci](https://github.com/JacobiusMakes/parlayapi-agent-tools/actions/workflows/ci.yml/badge.svg)](https://github.com/JacobiusMakes/parlayapi-agent-tools/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://github.com/JacobiusMakes/parlayapi-agent-tools/blob/main/pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Ready made [ParlayAPI](https://parlay-api.com) sports odds tools for LangChain, LlamaIndex, and
plain OpenAI or Anthropic function calling.

Free 1,000 credits a month, no card. Starter is $5 a month for 20,000 credits ([all plans](https://parlay-api.com/pricing)). For Claude Code, the hosted [MCP server](https://github.com/JacobiusMakes/parlay-api-mcp#claude-code) is one command.

Using Dify? [Check five players with one game request](examples/dify-watchlist.md). The Player filter runs after the fetch, so a loop can spend five credits checking the same data. Try the filter offline first.

## Try it in a minute

No key (Python 3.10+; on Windows, in place of the first line, run `py -m venv .venv` and then `.venv\Scripts\activate`):

```sh
python3 -m venv .venv && . .venv/bin/activate
python -m pip install https://github.com/JacobiusMakes/parlayapi-agent-tools/releases/download/v0.1.3/parlayapi_agent_tools-0.1.3-py3-none-any.whl
python -c "from parlayapi_tools.openai_schemas import dispatch; r = dispatch('parlayapi_demo_odds', {'sport_key': 'basketball_nba'}); print(r.get('summary') or r)"
```

It prints up to five upcoming NBA games with each source's moneyline and update time (sportsbooks, exchanges and prediction markets, so expect a long output), the same summary a model receives. The list can be empty when no NBA games are coming up. The adapter below needs the [LangChain extras](#install).

Start with a public moneyline sample for one sport. Three tools run without an API key.
The keyed tools request odds, compare returned prices and read historical closing odds.
Bookmaker coverage depends on the fixture, market, filters and account plan.

[Run the tool-call notebook in Colab](https://colab.research.google.com/github/JacobiusMakes/parlayapi-agent-tools/blob/main/examples/inspect_a_tool_call.ipynb) or [read it on GitHub](examples/inspect_a_tool_call.ipynb). Replay a priced board, an empty board and a malformed reply before you connect a model. The final cell can make one public request.

```python
from parlayapi_tools.langchain import get_parlayapi_tools

tools = get_parlayapi_tools()   # reads PARLAY_API_KEY from the environment
```

**“Can you include the spread too?”** That one extra market can double the credits per call. [Check a proposed tool call before it runs](#how-many-credits-would-this-tool-call-use) with Python alone.

## Does the same game have prices at both sportsbooks?

[Install Odds Check for Codex or Claude Code](plugins/odds-check) or run the example with Python alone. Check DraftKings and FanDuel on an NBA, NFL, NHL or MLB preview. In the fictional example, three games yield one complete comparison. One game is missing a book and another is missing a team price. No account required.

## Compare two NBA boards with a coding assistant

Did the price move, or did the book just refresh its timestamp? Install the project skill from a terminal in the project where you want to use it. This example selects Codex. For Claude Code, use `--agent claude-code`.

```sh
npx skills add JacobiusMakes/parlayapi-agent-tools --skill nba-quote-changes --agent codex
```

Using the Claude web app? [Download the skill ZIP](https://github.com/JacobiusMakes/parlayapi-agent-tools/releases/download/nba-quote-changes-v1.0.1/nba-quote-changes.zip) and upload it under **Customize → Skills** if your workspace allows custom skills. The ZIP includes the fictional example. [Claude upload instructions](https://support.claude.com/en/articles/12512180-use-skills-in-claude)

Try this prompt: “Use the nba-quote-changes skill with its two fictional snapshots. Which team moved at North? What can you tell me about South?” North's price on the Comets moves from −110 to +105. South appears only in the second file, so its earlier price is unknown.

The [skill and two snapshots](skills/nba-quote-changes) also run locally with Python 3.10 or newer. For your own comparison, save JSON from the [public NBA endpoint](https://parlay-api.com/v1/try/basketball_nba/odds) at two times of your choice. Keep the capture order. Each response contains up to five events. To see the current sample before saving anything, [open the NBA preview](https://parlay-api.com/try?utm_source=github&utm_medium=agent_skill&utm_campaign=nba_quote_changes).

For a worked example with dated observations, [compare the two Atlanta moneyline quotes](https://jacobiusmakes.github.io/parlayapi-sheets/hawks-moneyline/). The market and the book each report their own clock.

## Install

Install the versioned Python 3.10+ wheel from GitHub Releases. The core client and the raw tool definitions use the standard library. Create a virtual environment in your project first (some system Pythons refuse to install outside one):

```bash
python3 -m venv .venv && source .venv/bin/activate   # Windows: py -m venv .venv, then .venv\Scripts\activate
python -m pip install https://github.com/JacobiusMakes/parlayapi-agent-tools/releases/download/v0.1.3/parlayapi_agent_tools-0.1.3-py3-none-any.whl
python -c "from parlayapi_tools.openai_schemas import OPENAI_TOOLS; print([tool['function']['name'] for tool in OPENAI_TOOLS])"
```

The second command lists the six registered tools locally. To inspect their arguments without installing Python, download the [OpenAI Chat Completions tool definitions](https://github.com/JacobiusMakes/parlayapi-agent-tools/releases/download/v0.1.3/openai-chat-tools.json) or the [Anthropic tool definitions](https://github.com/JacobiusMakes/parlayapi-agent-tools/releases/download/v0.1.3/anthropic-tools.json). These JSON files describe the tools. Your application handles execution and returns results to the model.

For the LangChain adapter, install the wheel with its optional dependencies:

```sh
python -m pip install "parlayapi-agent-tools[langchain] @ https://github.com/JacobiusMakes/parlayapi-agent-tools/releases/download/v0.1.3/parlayapi_agent_tools-0.1.3-py3-none-any.whl"
```

Use `[llamaindex]` for the LlamaIndex adapter. For a source install, clone this repository and run `python -m pip install .` from the checkout.

The core client is standard library only. Framework imports are guarded, so having just one
framework installed is fine, and having none installed still gives you `ParlayAPIClient` and the
raw function calling schemas.

Want a running example before wiring anything yourself?
[parlayapi-betting-agent-starter](https://github.com/JacobiusMakes/parlayapi-betting-agent-starter)
includes a fictional offline example. Select a public demo separately to inspect an actual response.

## Framework examples

Each example needs your model provider's key (`OPENAI_API_KEY` or `ANTHROPIC_API_KEY`), and its
model calls are billed by that provider. For the three keyed tools, supply your ParlayAPI key
through the local environment or a server-side secret store. Without it the three keyless tools
still work and the keyed ones answer with an error that says how to get a key.

The adapter extras from [Install](#install) do not include the model provider packages:

```sh
python -m pip install langchain langchain-openai    # LangChain example
python -m pip install llama-index-llms-openai       # LlamaIndex example, plus the [llamaindex] extra
python -m pip install openai                        # OpenAI example
python -m pip install anthropic                     # Anthropic example
```

### LangChain

```python
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from parlayapi_tools.langchain import get_parlayapi_tools

agent = create_agent(
    ChatOpenAI(model="gpt-4o-mini"),
    get_parlayapi_tools(),
)

result = agent.invoke({
    "messages": [("user", "Which book has the best price on the next Boston Celtics game?")]
})
print(result["messages"][-1].content)
```

### LlamaIndex

```python
import asyncio

from llama_index.llms.openai import OpenAI
from llama_index.core.agent.workflow import FunctionAgent
from parlayapi_tools.llamaindex import get_parlayapi_tools

agent = FunctionAgent(
    tools=get_parlayapi_tools(),
    llm=OpenAI(model="gpt-4o-mini"),
)


async def main():
    print(await agent.run("What are the next NHL moneylines, and where is the best price?"))

asyncio.run(main())
```

### OpenAI function calling, no framework

```python
import json

from openai import OpenAI
from parlayapi_tools.openai_schemas import OPENAI_TOOLS, dispatch

client = OpenAI()
messages = [{"role": "user", "content": "What are the NFL odds this weekend?"}]

for _ in range(5):  # a model may ask for a second tool after seeing the first result
    response = client.chat.completions.create(
        model="gpt-4o-mini", messages=messages, tools=OPENAI_TOOLS
    )
    reply = response.choices[0].message
    if not reply.tool_calls:
        break
    messages.append(reply)
    for call in reply.tool_calls:
        result = dispatch(call.function.name, json.loads(call.function.arguments))
        messages.append(
            {"role": "tool", "tool_call_id": call.id, "content": json.dumps(result)}
        )
print(response.choices[0].message.content)
```

### Anthropic tool use, no framework

```python
import json

import anthropic
from parlayapi_tools.openai_schemas import ANTHROPIC_TOOLS, dispatch

client = anthropic.Anthropic()
messages = [{"role": "user", "content": "Best moneyline price on the next Celtics game?"}]

for _ in range(5):  # a model may ask for a second tool after seeing the first result
    response = client.messages.create(
        model="claude-opus-5", max_tokens=4096, tools=ANTHROPIC_TOOLS, messages=messages
    )
    results = [
        {
            "type": "tool_result",
            "tool_use_id": block.id,
            "content": json.dumps(dispatch(block.name, block.input)),
        }
        for block in response.content
        if block.type == "tool_use"
    ]
    if not results:
        break
    messages.append({"role": "assistant", "content": response.content})
    messages.append({"role": "user", "content": results})
print("".join(block.text for block in response.content if block.type == "text"))
```

`dispatch()` returns plain JSON serialisable dicts, including for failures, so a tool error never
takes the agent loop down with it. The two examples without a framework run up to five rounds of
tool calls. Without `PARLAY_API_KEY`, the keyed tools return an error that the model can read.

## Keyless demo, nothing to sign up for

Run one tool directly to see what the agent receives. This example needs neither a model-provider
credential nor a ParlayAPI key.

```python
from parlayapi_tools.openai_schemas import dispatch

result = dispatch("parlayapi_demo_odds", {"sport_key": "basketball_nba"})
if result["ok"]:
    print(result["events_returned"], "events returned")
    print(result["summary"])
else:
    print(result)
```

If the parser finds no events, inspect the response before ruling out a malformed row. For a priced
market, read the bookmaker and selection together with its reported market update time. The event
start and the time you ran the tool describe different things.

The keyless demo is capped by the API at moneyline only, the first 5 games, and 60 requests per
hour per IP, across these eight sports: `americanfootball_ncaaf`, `americanfootball_nfl`,
`baseball_mlb`, `basketball_nba`, `basketball_ncaab`, `icehockey_nhl`, `soccer_epl`,
`mma_mixed_martial_arts`. A sport between seasons can return zero events (baseball in winter, for
example), so try `basketball_nba`, `basketball_ncaab` or `icehockey_nhl` first from October to
April.

## The tools

| Tool | Key needed | Credits | Endpoint |
| --- | --- | --- | --- |
| `parlayapi_list_sports` | no | free | `GET /v1/sports` |
| `parlayapi_get_odds` | yes | Per billable market, 1 credit per region or per group of up to 10 named books | `GET /v1/sports/{sport_key}/odds` |
| `parlayapi_get_best_line` | yes | 5 | `GET /v1/sports/{sport_key}/best-line` |
| `parlayapi_get_historical_closing_odds` | yes | 10 (0 with no rows or on a same-day repeat) | `GET /v1/historical/sports/{sport_key}/closing-odds` |
| `parlayapi_demo_odds` | no | free | `GET /v1/try/{sport_key}/odds` |
| `parlayapi_demo_positive_ev` | no | free | `GET /v1/try/{sport_key}/ev` |

For `parlayapi_get_odds`, named bookmakers override regions for both filtering and billing.
Count the accepted bookmaker keys in your request, divide by 10 and round up.
For one billable `h2h` market, 1 to 10 books cost 1 credit, 11 to 20 cost 2, and 21 to 30 cost 3.
For example, 960 billable Premier League checks with `regions=uk` alone use 960 credits.
Naming 11 accepted books instead uses 1,920 credits. Home, draw and away are outcomes of
one market. Check that each book actually quotes all three.

For personal use over eight two-hour matchdays at one check per minute, the single-region
example fits [Free](https://parlay-api.com/signup?utm_source=github&utm_medium=agent_tools&utm_campaign=agent_named_books&utm_content=uk_region).
The 11-book example fits [Starter monthly](https://parlay-api.com/signup?tier=starter&billing_interval=month&utm_source=github&utm_medium=agent_tools&utm_campaign=agent_named_books&utm_content=eleven_books).
Allow for other calls, retries and additional markets. Naming books can include prices
outside the UK even when you send `regions=uk`.

The original route and parameter reference was drawn from
[parlay-api.com/openapi.json](https://parlay-api.com/openapi.json) and
`/v1/meta/credit-costs` on 2026-09-01. A trimmed copy of that document ships in
`tests/fixtures/openapi_subset.json`, and the test suite fails if this client ever sends a
parameter it does not list.

## How many credits would this tool call use?

Since version 0.1.2, asking `parlayapi_get_odds` for `h2h,spreads` gives you a moneyline section and a spread section from the same response. Earlier versions showed only the first market in the text summary. If you already saved the full response, check it before spending credits on a second request. Set `as_text=False` in Python for the event records.

An NBA assistant checks prices every 15 minutes for six hours a day. Over 30 days that is 720 checks. The user asks for point spreads alongside the moneyline. The number of checks stays the same.

| Requested markets | Regions | Credits per check | Credits for 720 checks | Checks within 1,000 credits |
| --- | --- | ---: | ---: | ---: |
| Moneyline | US | 1 | 720 | 1,000 |
| Moneyline and spreads | US | 2 | 1,440 | 500 |
| Moneyline and spreads | US and UK | 4 | 2,880 | 250 |

Run the [local estimate](examples/tool_budget.py) from the repository root with Python 3.10 or newer. It reads no keys and makes no API or model calls.

```sh
python3 examples/tool_budget.py
```

Edit `proposed` to try your own `parlayapi_get_odds` arguments. The example takes one NBA, NFL or NHL sport key, with distinct markets from `h2h,spreads,totals` and regions from `us,uk,eu`. It counts one standard pregame request per check and rejects other filters. Count extra calls and retries separately. Check [current credit rules](https://parlay-api.com/pricing) and confirm coverage before choosing a plan. The estimate cannot enforce a spending limit.

[Try the NBA moneyline setup for free](https://parlay-api.com/signup?next=%2Fplayground%3Fsport%3Dbasketball_nba%26markets%3Dh2h%26interval%3D15%26hours%3D6%26days%3D30%26live%3D0%23project&utm_source=github&utm_medium=readme&utm_campaign=agent_tools_preview&utm_content=moneyline_schedule) to test the first row. For moneylines and spreads in the US, checking every 60 minutes would use 360 credits. To keep the 15-minute interval, [choose Starter monthly](https://parlay-api.com/signup?tier=starter&billing_interval=month&utm_source=github&utm_medium=readme&utm_campaign=agent_tools_preview&utm_content=spread_monthly_starter). The monthly link selects the plan only. Set the schedule in your own application.

## Getting a key

When the sample matches your use case, [create a free account for keyed requests](https://parlay-api.com/signup?utm_source=github&utm_medium=readme&utm_campaign=agent_tools_preview&utm_content=first_request). The free plan includes 1,000 credits per month and requires no card. Check [current route costs](https://parlay-api.com/v1/meta/credit-costs) before starting a loop.

Set it as `PARLAY_API_KEY`, or pass `api_key=` to `get_parlayapi_tools()` or `ParlayAPIClient()`.
It travels in the `X-API-Key` header and is never put in a query string.

Tier allowances and prices: [parlay-api.com/pricing](https://parlay-api.com/pricing).

## Using Dify?

The folder [`dify`](dify) holds a plugin for [Dify](https://dify.ai) with five read-only tools: sports, games,
odds, player props and scores. It uses your own ParlayAPI key. Setup and examples are in its
[README](dify/README.md).

## Already using MCP?

If your agent speaks Model Context Protocol, you may not need this package at all. ParlayAPI has a
hosted MCP endpoint, so there is nothing to install:

```
POST https://parlay-api.com/mcp/http
```

Details and client configuration: [parlay-api.com/mcp](https://parlay-api.com/mcp). There is also a
`parlayapi-mcp` package on PyPI for a local stdio server.

Use this package instead when you want the tools inside your own agent framework, want to select or
rename the tool belt, or want to post process results before they reach the model.

## Honest limits

**Not every endpoint is wrapped.** The API has around 200 paths: arbitrage, middles, player props,
injuries, live SSE feeds, parlay pricing, CLV and more. This package deliberately wraps six, the
ones that answer the majority of "what are the odds" questions without bloating an agent's tool
belt. Anything not wrapped is one `ParlayAPIClient._request` call away, or use the MCP route.

**Historical depth depends on your tier.** The historical window on the free tier is 48 hours. Paid
tiers widen it substantially. A tool call outside your window comes back as an error with an
`upgrade_url`, not as an empty result, and the tool surfaces that field rather than swallowing it.

**Response shapes.** The demo endpoints and `GET /v1/sports` are modelled as typed dataclasses, and
those models are tested against real captured responses. `best_line` and
`historical_closing_odds` return the decoded JSON exactly as the API sends it, because their
response bodies could not be verified against a live authenticated call while this package was
written. Anything the API sends that is not modelled is preserved on `.raw`, so nothing is dropped.

**Untested paths.** The keyless endpoints are covered by a live end to end smoke test. The three
key requiring endpoints have their request construction tested against the OpenAPI document and
their error handling tested against real captured error bodies, but no live authenticated call was
made. See `tests/` for exactly what runs.

**Rate limits.** The keyless demo is 60 requests per hour per IP. If your agent may loop, keep the
demo tools out of the belt once a real key is configured.

**This is data, not advice.** The positive EV tool reports an edge computed against one sharp
reference book. That is an estimate, not a guarantee, and nothing this package returns is betting
advice.

## Running the tests

```bash
pip install -e ".[dev,langchain,llamaindex]"
pytest                                # unit tests, no network
PARLAYAPI_LIVE_TESTS=1 pytest -m network   # keyless live smoke test
ruff check .
```

Every fixture under `tests/fixtures/` is a real response captured from the live API on 2026-09-01.
None of it is hand written.

## License

MIT. See [LICENSE](LICENSE).

---

Part of the [ParlayAPI](https://parlay-api.com) ecosystem: a sports odds API with a free tier of 1,000 credits per month, no card required. Explore all the tools at [github.com/JacobiusMakes](https://github.com/JacobiusMakes).
