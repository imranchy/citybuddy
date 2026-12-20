# CityBuddy intent-model evaluation

Generated: 2026-08-21T23:25:35.446268+00:00

| Model | Strict cases | Field accuracy | Schema validity | Errors | Warm p95 |
|---|---:|---:|---:|---:|---:|
| `Qwen/Qwen3-4B` | 4/16 | 90.9% | 46.7% | 9 | 3.15 s |

## Qwen/Qwen3-4B

- FAIL `INT-0001` — Planner returned unsupported CityBuddy category: culture_attractions
- PASS `INT-0016` — all checks
- FAIL `INT-0046` — Planner returned unsupported CityBuddy category: places_of_worship
- PASS `INT-0049` — all checks
- FAIL `INT-0058` — Planner returned unsupported CityBuddy category: nature_recreation
- FAIL `INT-0076` — Planner returned unsupported CityBuddy category: places_of_worship
- FAIL `INT-0082` — Planner returned unsupported CityBuddy category: learning_community
- PASS `INT-0085` — all checks
- PASS `INT-0088` — all checks
- FAIL `INT-0089` — Planner returned unsupported CityBuddy category: places_of_worship
- FAIL `INT-0095` — Planner returned unsupported CityBuddy category: culture_attractions
- FAIL `INT-0096` — Planner returned unsupported CityBuddy category: places_of_worship
- FAIL `INT-0099` — Intent evaluation cases require one planner task
- FAIL `INT-0105` — nearby, radius_km
- FAIL `INT-0108` — nearby, goal, wants_transport
- FAIL `INT-0109` — goal, tool_intent
