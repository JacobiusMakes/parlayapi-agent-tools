# Do both sportsbooks price the same games?

Two feeds can each list three games and still leave you with one usable comparison. Check for **both teams at both books** before building a price comparison.

[Try a public NBA response](https://parlay-api.com/v1/try/basketball_nba/odds) · [View the checker](skills/sportsbook-coverage/scripts/board.py) · [API documentation](https://parlay-api.com/docs)

## Ask your assistant

> Check the current NFL preview once. How many games have both moneyline prices at DraftKings and FanDuel? List any missing sides or missing books. Show the market timestamps for the first match.

This ParlayAPI plugin includes one skill and a Python 3.10+ script. The script runs without a model, third-party packages or a key. The plugin has no background jobs, hooks or bundled MCP server. A current check requests one public, rate-limited sample of at most five games. A saved file stays local to the script. Your assistant may still process its output.

### Codex CLI

```sh
codex plugin marketplace add JacobiusMakes/parlayapi-agent-tools
codex plugin add odds-check@parlayapi
```

### Claude Code

```sh
claude plugin marketplace add JacobiusMakes/parlayapi-agent-tools
claude plugin install odds-check@parlayapi
```

Start a fresh session after installing. Both commands use the marketplace maintained by ParlayAPI. Review the [skill](skills/sportsbook-coverage/SKILL.md) before running it.

## Try it offline

From the repository root, run the bundled fictional NBA example.

```sh
cd plugins/odds-check/skills/sportsbook-coverage
python3 scripts/board.py --file examples/board.json --league nba --books north south
```

| Game | North, home / away | South, home / away | Result |
| --- | --- | --- | --- |
| Comets vs Owls | −145 / +125 | −150 / +130 | Both sides at both books |
| Stars vs Falcons | −105 / −115 | Book absent | Skip |
| Hawks vs Oaks | −130 / +110 | −125 / missing | Skip |

The checker matches team names even when books order their outcomes differently. Only one of these three fictional games qualifies. You can inspect the [input JSON](skills/sportsbook-coverage/examples/board.json).

## Check a current response

Run from the same directory. Use `nba`, `nfl`, `nhl` or `mlb`. By default the two book keys are `draftkings` and `fanduel`.

```sh
python3 scripts/board.py --live --league nba
```

Look for `games_with_both_sides_at_both_books` and `events_seen`. An empty response with zero events leaves no games to compare. A failed request leaves coverage unknown. The script stops on HTTP 429. The market timestamp and local receipt time measure different things. A matched row establishes two quoted team prices at each book in this sample. Check regional availability and settlement terms separately.

[Get a free key and open the NBA moneyline builder](https://parlay-api.com/signup?next=%2Fplayground%3Fsport%3Dbasketball_nba%26markets%3Dh2h%23project&utm_source=github&utm_medium=agent_plugin&utm_campaign=sportsbook_coverage&utm_content=odds_check). Account requests can use credits. Check [current plans](https://parlay-api.com/pricing) before expanding your workload.
