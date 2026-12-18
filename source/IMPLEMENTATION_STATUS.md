## 9.2-local · только в приватной сборке

[Контрольная точка и ограничения](CHECKPOINT.md) · [49 разделов](MASTER_49_STATUS.md) · [Проверки](TEST_REPORT.md). Добавлены Developer Agent с изолированными тестами, метки фонем, новый микс, экспорт и профили ролей. Исходные инструкции 9.1 ниже.

# V9.1 · текущее состояние

- WORKING в Codex — проверка FreeLLMAPI через локальные Qwen и Piper, выбор модели, сценарий, WAV, анимация двух героев, монтаж, MP4, SRT, VTT, обложка, очередь с паузой и отменой.
- IMPLEMENTED — привязка списка чата к Workspace, повтор неудачного задания, возврат прерванных задач в очередь при запуске.
- PARTIAL — проверка цен по доступным полям и разрешениям, анимация по одной постановке, движение рта по громкости, техническая проверка файла, ручная проверка прав.
- BLOCKED — проверка секретных настроек и генерации на Render без авторизации, получение изображения без разрешённой модели, проверка на физическом iPhone.
- PLANNED — фонетическая синхронизация, новые постановки, полноценный аудит качества, квоты, официальные API каналов, публикация после отдельного подтверждения.

## Архив предыдущих проверок

# Master prompt implementation checkpoint V2
- WORKING (local tests): FreeLLMAPI mock fallback (6 tests), SQLite project metadata CRUD (create/list/update), planned task registration and cancellation (1 lifecycle test), vertical 1080p and 2160p image-composition export with AAC, H264 (one-second samples, ffprobe verified). 2160p is scaled composition, not native AI generation.
- IMPLEMENTED: resolution selector (JS syntax checked, browser not tested); existing script, voice, research, editing, backup, subtitles modules retained. Server metadata API not connected to existing IndexedDB UI; no media persistence on server yet.
- PARTIAL: character/series notes, planning, quality checks, model routing, audio effects. Task registry is not a worker or automatic scheduler.
- BLOCKED: live FreeLLMAPI endpoint/key/approved free models; local Qwen/Piper weights; AI video, image consistency, phonetic lip sync, cloud GPU, persistent hosting, official account integrations.
- PLANNED: authenticated production backend, worker, agent orchestration, editor improvements, analytics, publication approval, localization, clipping, full QA, 30–60 second voiced cartoon.
- Security: private local use only; existing request header is not authentication. Do not expose server publicly before authentication, authorization, quotas and secret management. No external services contacted or paid operations performed.

## V5
Local chroma key (simple green threshold), non-AI Lanczos resize, media workspace and three motion parameter presets (not rendered). No new video. Live providers, lip sync, AI upscale and AI video remain blocked. 13 unit tests passed; browser untested.

## V7 update
Opt-in one-time or recurring text-job schedules, atomic dispatch, cancellation of future runs, approved model validation and queue cap. Requires configured FreeLLMAPI and STUDIO_WORKER=1 on a running server. Missed recurring runs are skipped rather than replayed. No automatic publishing. Live provider, browser and deployment remain unverified.

## V8
Transcript-based clip suggestions via POST /api/clipper/suggest (segments with start, end in seconds and text; target 10–60 seconds). Deterministic duration and word-density heuristic, not AI virality prediction. No transcription, cutting, rendering or UI integration added. 18 unit tests passed; live providers and browser remain unverified.
