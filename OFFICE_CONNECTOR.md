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
- opt-in sequential worker and private MP4/SRT/VTT/manifest download;
- connector disabled unless `ERR_OFFICE_CONNECTOR_TOKEN` has at least 32 characters.

Endpoints:
- `GET /api/office/status`
- `POST /api/office/jobs`
- `GET /api/office/jobs/{id}`
- `POST /api/office/jobs/{id}/cancel`
- `GET /api/office/jobs/{id}/result/{video.mp4|subtitles.srt|subtitles.vtt|manifest.json}`

Every call requires `X-ERR-Office-Token`. Do not put the token in Git, browser JavaScript, logs or screenshots.

Production remains disabled unless `ERR_OFFICE_CONNECTOR_WORKER=1`. The media adapters may call only providers already configured by Studio; no paid fallback is added. A real authenticated Office → deployed Studio → artifact test is still required before calling the integration complete.

Local targeted tests:
`python -m unittest -v tests/office_connector_test.py tests/free_media_test.py`
`node tests/v11.cjs`
