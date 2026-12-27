# Privacy

Last updated: 2026-12-27

This plugin does not collect any user data for itself, writes nothing to disk and keeps no logs.

**What is sent, and where.** Each tool call sends one or more HTTPS requests to `parlay-api.com`, the service of the plugin's maker. A request holds your ParlayAPI key (in the `X-API-Key` header) and the choices of that call that the service needs, such as a sport, a game id, markets, regions and sources. Team and player names that you filter by stay in the plugin. No chat text is sent. No other third party receives anything from this plugin.

**What the service keeps.** ParlayAPI handles requests like any other call made with your key. What it stores and for how long is described at https://parlay-api.com/privacy.

**Your key.** Dify stores it as a secret. The plugin uses it only for the requests above and does not repeat it in its answers.

Questions: privacy@parlay-api.com
