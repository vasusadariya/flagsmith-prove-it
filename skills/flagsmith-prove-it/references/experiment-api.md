# Experiment API (via `flagsmith api`)

The CLI has no experiment commands, so the skill calls the Admin API through `flagsmith api <path>`,
which applies the CLI's credentials.

TODO (Day 1 risk check): fill in the real endpoints. Find them by creating an experiment in the
dashboard with the browser Network tab open, and by reading the MCP server code in Flagsmith/flagsmith (mcp/).

| Action | Method + path | Body / notes |
|---|---|---|
| create experiment | TODO | flag, environment, traffic %, split, primary metric |
| start / stop | TODO | |
| get results | TODO | per variant: users, conversions, win probability, lift |
| list metrics | TODO | |
