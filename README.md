## 9.2-local · только в приватной сборке

[Контрольная точка и ограничения](CHECKPOINT.md) · [49 разделов](MASTER_49_STATUS.md) · [Проверки](TEST_REPORT.md). Добавлены Developer Agent с изолированными тестами, метки фонем, новый микс, экспорт и профили ролей. Исходные инструкции 9.1 ниже.

# ERR AI Studio · V9.1

## V10 Codex update

Gemini OpenAI-compatible routing, stronger three-scene script/storyboard prompts, provider status in the UI, refreshed visual design, Render Docker deployment, `/healthz`, FFmpeg MP4 export and Gemini regression/live checks are included. See [DEPLOY_RENDER.md](DEPLOY_RENDER.md). Google Veo is not bundled: the included video workflow creates MP4 from the user's images/video, narration, music and subtitles without pretending the text API is a video model.

В Safari откройте студию → Настройки → Обновить модели → выберите проверенный ID → Сценарий → Создать текст. Для мультфильма нажмите «Мультфильм» → «Көлдегі жұлдыз». Готовый пример находится в /star.html. Для очереди необходимы FFmpeg с ffprobe, DejaVu Sans Bold, Piper и голос ISSAI. Внешний чат работает отдельно от локальных весов.

Настройка Render описана в [PROVIDERS.md](PROVIDERS.md) и [SECURITY.md](SECURITY.md). Сохраните существующие значения STUDIO_PASSWORD, PORT и команду запуска. Шаблон .env.example не загружается автоматически. Для запуска через python3 server.py на Render требуется STUDIO_HOST=0.0.0.0 и STUDIO_PASSWORD. Маркер сборки X-Studio-Version равен 9.1 даже при ответе 401. Установка зависимостей и моделей ниже относится к локальной полной сборке.

## Предыдущие инструкции и история V1–V8


Инструкции для iPhone, ограничения, лицензии и проверки — в ROADMAP.md.

Для текущего приватного облака запуск уже настроен на порт 3000 с восстановлением после пробуждения. Бесплатный вариант вне этой сессии — приватный Docker Space на Hugging Face с бесплатным CPU Basic при доступности тарифа, без платного ускорителя. Потребуется сборка контейнера и настройка доступа, возможен сон при простое. Публичный сервер без авторизации небезопасен. Постоянный хостинг не развёрнут.

Восстановление из исходников в Linux x86-64 с Python 3.12, Node 24, npm, FFmpeg 7 с libx264 и DejaVu Sans Bold в /usr/share/fonts/truetype/dejavu/. Выполнять из корня распакованного проекта на приватном сервере.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
npm ci --ignore-scripts
sh models.sh
python3 server.py
```

Модели загружаются отдельно, около 1,4 ГБ. Сверка SHA256 с проверенной сборкой. По умолчанию сервер слушает 127.0.0.1:3000, нужен закрытый доступ. Проверка во втором терминале — python3 tests/smoke.py. Для tests/mobile.py дополнительно нужен Playwright с WebKit и библиотеками системы. Не запускать тест одновременно с экспортом.

FreeLLMAPI опционален. Для отдельного доверенного сервера задать только в окружении процесса FREELLMAPI_URL с окончанием /v1, FREELLMAPI_KEY и FREE_MODELS со списком бесплатных ID через запятую. Не использовать auto без проверки всей цепочки. Лаунчер облачного предпросмотра не наследует секреты оболочки. В интерфейс вводить только ID моделей и голоса. Локальным моделям ключи не нужны.

## V2 checkpoint
See IMPLEMENTATION_STATUS.md. New `/api/studio/projects`, `/api/studio/projects/{id}/tasks`, `/api/studio/tasks/{id}/cancel` endpoints store metadata in SQLite (`STUDIO_DB`, default `data/studio.sqlite3`). These are private local APIs, not authenticated production services. Existing browser projects remain separate. 2160p export is image composition/upscale, not native AI video. HEIF requires pillow-heif. Run `PYTHONPATH=. python tests/foundation_test.py` and `PYTHONPATH=. python tests/router_test.py`.

## V3 workspace
Run locally with `python server.py`, open `/workspace.html`. Existing browser projects remain separate from server projects; no automatic migration. Workspace stores structured planning records and queues approved text tasks. Set `STUDIO_WORKER=1` in the process environment to enable a single worker. Configure FreeLLMAPI first and enforce free-only limits upstream. No live provider was tested. Do not expose publicly: authentication is not implemented. Backups contain metadata, not media. No new video rendered in V3.

## V4
Set STUDIO_PASSWORD in server environment for single-user HTTP Basic authentication (username studio). Use HTTPS for remote access; do not expose plain HTTP. The direct server entry point refuses non-loopback binding without a password. This is not multi-user authentication. Workspace now supports ten-stage planning and manual median-based view comparisons. Full mode is a planning label only. No automatic publication or provider setup. Run `python -m unittest discover -s tests -p '*_test.py'`.

## V5
Local chroma key (simple green threshold), non-AI Lanczos resize, media workspace and three motion parameter presets (not rendered). No new video. Live providers, lip sync, AI upscale and AI video remain blocked. 13 unit tests passed; browser untested.

### V6 local utilities
Workspace supports SRT download from JSON cues, manual publication readiness checklist, and dated calendar entries. Due listing does not execute jobs. Review is user-declared, not media inspection. No new external provider or deployment configured.

## V7 update
Opt-in one-time or recurring text-job schedules, atomic dispatch, cancellation of future runs, approved model validation and queue cap. Requires configured FreeLLMAPI and STUDIO_WORKER=1 on a running server. Missed recurring runs are skipped rather than replayed. No automatic publishing. Live provider, browser and deployment remain unverified.

## V8
Transcript-based clip suggestions via POST /api/clipper/suggest (segments with start, end in seconds and text; target 10–60 seconds). Deterministic duration and word-density heuristic, not AI virality prediction. No transcription, cutting, rendering or UI integration added. 18 unit tests passed; live providers and browser remain unverified.
