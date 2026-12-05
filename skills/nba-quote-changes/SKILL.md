---
name: nba-quote-changes
description: Compare two saved ParlayAPI NBA preview responses to identify American moneyline prices that changed for the same event, bookmaker and team. Use when someone asks what moved between captures or whether only the reported clocks changed.
---

Use the two successful JSON responses from the public NBA preview in capture order. If the user supplies only one, it can describe that board. A change needs a second observation. Preserve files the user supplies. If capture order is unknown, describe them as file A and file B.

Run the bundled standard-library Python helper with the user's two file paths. Resolve the script relative to this skill's directory. To try the fictional example from that directory:

```sh
python3 scripts/compare.py examples/earlier.json examples/later.json
```

Report both prices for each change, with the event ID, book and team. The example matches two prices at North. The Comets move from −110 to +105, the Owls stay at −110, and South appears only in the later file. Rows present on one side alone have no comparison price.

The helper matches full-game `h2h` prices within the same NBA event, book and team. It reports the market and book clocks separately. A newer book timestamp can accompany an unchanged price. A missing clock is unknown. Two samples establish a difference between observations. Dating the exact change or measuring delivery delay requires additional evidence.

American prices −100 and +100 both pay even money. The report includes a sign-only switch in `unchanged_prices` and identifies the row under `even_money_notation_changes`.

When there are zero matched prices, say so. When matched prices are unchanged, give the number compared. If validation fails, report the error before drawing a conclusion. A request failure gives no board to compare.
