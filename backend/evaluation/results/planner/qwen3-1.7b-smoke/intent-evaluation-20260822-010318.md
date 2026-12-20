# CityBuddy intent-model evaluation

Generated: 2026-08-21T23:03:18.905914+00:00

| Model | Strict cases | Field accuracy | Schema validity | Errors | Warm p95 |
|---|---:|---:|---:|---:|---:|
| `Qwen/Qwen3-1.7B` | 1/16 | 100.0% | 6.7% | 15 | n/a |

## Qwen/Qwen3-1.7B

- FAIL `INT-0001` — Planner returned unsupported CityBuddy category: culture_attractions
- FAIL `INT-0016` — Planner returned unsupported CityBuddy category: food_drink
- FAIL `INT-0046` — Planner returned unsupported CityBuddy category: places_of_worship
- FAIL `INT-0049` — Planner returned unsupported CityBuddy category: culture_attractions
- FAIL `INT-0058` — Planner returned unsupported CityBuddy category: nature_recreation
- FAIL `INT-0076` — Planner returned unsupported CityBuddy category: places_of_worship
- FAIL `INT-0082` — Planner returned unsupported CityBuddy category: learning_community
- PASS `INT-0085` — all checks
- FAIL `INT-0088` — Planner returned unsupported CityBuddy category: culture_attractions
- FAIL `INT-0089` — Planner returned unsupported CityBuddy category: places_of_worship
- FAIL `INT-0095` — Planner returned unsupported CityBuddy category: places_of_worship
- FAIL `INT-0096` — Planner returned unsupported CityBuddy category: places_of_worship
- FAIL `INT-0099` — Intent evaluation cases require one planner task
- FAIL `INT-0105` — Planner returned unsupported CityBuddy category: food_drink
- FAIL `INT-0108` — Planner returned unsupported CityBuddy category: transport
- FAIL `INT-0109` — Planner returned unsupported CityBuddy category: weather
