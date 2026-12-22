# V13 · connected media pipeline

Based on codex/v12-v20 at bf8f1c9e7d1e72a69182bf1dadaff0a9539c3211.
Main, credentials, published content and existing project assets are unchanged.

## Use

Open a new/empty editor project. Enter an idea or paste an existing structured
script (SCENE / DURATION / VISUAL / NARRATION). Press Automatic video. With
a script present, the chat model is skipped. Without a script, the selected
approved chat model creates one. The existing Sana Classic, Gemini TTS and
FFmpeg endpoints run sequentially. Each image and WAV is saved in IndexedDB.
The final MP4 is stored separately as the last generated output. The .err
backup/restore includes these assets. If quota, provider or storage fails,
the process stops; Resume repeats only missing stages. Completion requires
the browser page to stay open. After reopening the project, resume manually.
Timing uses measured WAV length and approximate subtitle splits; the generated
stills are animated using camera zoom, not a diffusion video model. Review
the narration, pronunciation and subtitle timing before publishing.

A new run requires an empty project so existing media is never destroyed;
manual stills may be inserted into missing slots after an image provider
failure. Do not alter the script, aspect ratio or voice midway. Full
existing-media editing remains available in the original workspace.

Free-tier pricing is documented for Gemini chat/TTS, and Sana Classic is
keyless with a shared-IP rate limit. The owner must confirm billing is off.
No paid fallback is added. A live account/quota check remains necessary.
No API keys are stored in IndexedDB, backups or Git.
Sources (checked 2026-12-23):
- https://aistudio.google.com/docs/pricing
- https://aistudio.google.com/docs/speech-generation
- https://gen.pollinations.ai/docs/tag/account

## Runtime

Both browser inference/render and the existing cartoon renderer use the V12
heavy-work lock at ~/.err-shared-core/heavy.lock (override with a common
absolute ERR_HEAVY_LOCK path). This requires 1 GiB free on STUDIO_DATA storage.
On contention direct API returns 429; cartoon queue waits. A stale lock from
a crash requires checking the recorded PID and absence of active work before
removal. Render auto-download/selftest is opt-in via STUDIO_MEDIA_SELFTEST=1.
It is disabled by default. 720p/24 fps, bounded to 12 scenes, 5 minutes, 95 MB
input and 64 MiB retained output per generated project. Browser assets use
existing project-scoped IndexedDB. No background generation continues after
the editor closes. Existing optional worker endpoints outside this browser
pipeline are not globally serialized.

## Verification

- `python -m unittest discover -s tests -p 'pipeline_test.py' -v`: real
  FastAPI request handlers and ffmpeg / ffprobe, mocked Gemini and Sana
  responses, authenticated/free tier guards, correct 720x1280 H264/AAC.
- `node tests/pipeline.cjs`: complete flow, quota failure and resume, no
  duplicate image/chat requests, changed-input block, disk-save failure.
- `node tests/pipeline_backup.cjs`: .err backup and restore preserves the still, WAV, combined audio and MP4.
- `node tests/v11.cjs`: storyboard and timing passed.
- `python -m unittest discover -s tests -p '*_test.py'`: 34/35 passed;
  pre-existing Bubblewrap isolation test blocked by executor restrictions.
- `python tests/test_router.py`: 7/7 passed separately.
- Live inference blocked in this executor: no project credentials; Render
  health URL unavailable from web lookup. No paid inference was attempted.
  The browser state-machine test uses a simulated DOM/storage, not Safari.
