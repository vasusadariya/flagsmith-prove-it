# Experiment API (via `flagsmith api`)

The CLI has no experiment commands; the scripts call the Admin API with `flagsmith api <path>`.
Source: Flagsmith's own API (`api/experimentation/` in Flagsmith/flagsmith). `{key}` = client-side environment key.

| Action | Call |
|---|---|
| list / create metric | `GET`/`POST api/v1/environments/{key}/experiment-metrics/` body `{name, aggregation: occurrence, direction: up\|down, definition: {version: 1, event}}` |
| list / create experiment | `GET`/`POST api/v1/environments/{key}/experiments/` body `{feature, name, hypothesis, metrics: [{metric, expected_direction}], experiment_rollout}` |
| experiment_rollout | `{enabled, rollout_percentage, feature_state_value: {type: string, value: control}, multivariate_feature_state_values: [{multivariate_feature_option, percentage_allocation}]}` |
| start / pause | `POST .../experiments/{id}/start/`, `.../pause/` |
| change split | `PATCH .../experiments/{id}/rollout/` (same body as experiment_rollout) |
| complete + ship | `POST .../experiments/{id}/complete/` body `{rollout_decision: control\|variant\|disable, rollout_variant}` |
| results | `POST .../results/refresh/` (max every 5 min), then `GET .../results/` |
| exposures | `GET .../exposures/` |
| warehouse set up? | `GET api/v1/environments/{key}/warehouse-connections/` (empty = not set up) |

Statuses: created → running ↔ paused → completed (final).
Results payload: `srm_p_value`, `metrics[].variants.{control,treatment}.{n,sum}`,
`metrics[].inference.treatment.{lift, ci_low, ci_high, chance_to_win}`.
Flagsmith shows results only after 50 users and 5 conversions per variant.

Events (Flagsmith Cloud): `POST https://events.api.flagsmith.com/v1/events` with header `X-Environment-Key` (self-hosted: `<api>/api/v1/events/`), body `{events: [{event, identifier, timestamp(ms), feature_name?, value?}]}`.
Exposure events are named `$flag_exposure` and carry `feature_name` and the variant as `value`.
