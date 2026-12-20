# Test results

| Test | Result |
|---|---|
| Backend test suite | 195 passed, 11 skipped (these need a test database, see the next row) |
| Importer tests on PostgreSQL 16 and on 18 | 11 passed on each |
| Great Expectations, 2026.12.2 | 47 of 57 pass, no blocking failure |
| Migration on a copy of the live database and on new PostgreSQL 18 databases | passed |
| Import, repeated import (0 changes), rollback | passed |
| Synchronisation script on a temporary PostgreSQL 18, with 1 and with 2 original places | passed; second run changes nothing |
| Verification SQL on live Docker and both test copies | runs; same fingerprints |
| Live API: places, categories, nearby, paging, mosque and museum filters | passed |
| Assistant place search tool (MCP) on live data | passed |
| Semantic search interface | runs, returns 0 rows because no embeddings exist |
| Frontend type check; start page in the browser | passed; page loads |
| Category labels | all 85 in English, Italian, French, Spanish and German. Portuguese and Bengali labels are missing for categories |

Not tested: a production build of the frontend (the development server was running), a full assistant conversation (needs the language model server), the real local PostgreSQL 18 (needs the password).

Known and older than this work: one lint error in `frontend/src/app/page.tsx:40`.
The test row with 1 original place came from a console encoding problem in the test setup, not from the script.
