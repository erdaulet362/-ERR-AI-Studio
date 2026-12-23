# ERR AI Office connector — phase 1

Branch: `codex/office-connector`

Implemented:
- authenticated Office-to-Studio video job intake;
- strict payload limits (1–12 scenes, max 300 seconds);
- 720p/1080p and KK/RU/EN validation;
- automatic publishing permanently rejected by the request model;
- SQLite status persistence;
- queue cap of four accepted/running jobs;
- status lookup and owner cancellation;
- connector disabled unless `ERR_OFFICE_CONNECTOR_TOKEN` has at least 32 characters.

Endpoints:
- `GET /api/office/status`
- `POST /api/office/jobs`
- `GET /api/office/jobs/{id}`
- `POST /api/office/jobs/{id}/cancel`

Every call requires `X-ERR-Office-Token`. Do not put the token in Git, browser JavaScript, logs or screenshots.

Current limitation: **intake only**. No worker consumes accepted jobs yet, no provider call is made, and no MP4 is returned. Do not deploy as a completed Office/Studio integration.

Local targeted tests:
`python -m unittest -v tests/office_connector_test.py tests/free_media_test.py`
`node tests/v11.cjs`
