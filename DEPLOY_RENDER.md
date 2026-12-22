# ERR AI Studio · Render

The repository now includes `render.yaml`, `Dockerfile` and `/healthz`.

## Required secrets

Set these only in Render → Environment:

- `STUDIO_PASSWORD`: a long unique password for the private studio.
- `FREELLMAPI_KEY`: your Google AI Studio API key.

The blueprint supplies the Gemini endpoint, `gemini-3.5-flash-lite`, `STUDIO_HOST=0.0.0.0`, FFmpeg and DejaVu fonts. The old 2.5 Flash model was deprecated. Check your Google AI Studio project's model availability and free-tier quota; a catalog entry is not proof of free pricing. Keep billing disabled if you want free-only use.

## Deploy

1. Back up the existing studio's projects and media before switching the deployment. The existing GitHub repository can be used; never commit secrets.
2. For the existing `err-ai-studio` service, select the `codex/v13-pipeline` Git branch in its Render Settings and deploy that branch. Keep the existing service, environment variables, URL, and free plan. Do not merge into main just to deploy. For a new service choose **New → Blueprint** and select the repository. For an existing service, use its own Settings and Environment rather than creating a second service with the same name. Confirm Docker runtime support before switching.
3. Enter both secret values and create the service.
4. Open `/healthz` (V13 should report version 13.0), then sign in with username `studio` and your `STUDIO_PASSWORD`.
5. Open Settings → refresh models. Gemini must appear before script generation is enabled.

Render's free filesystem is temporary. Export `.err` backups and MP4 files before a redeploy or sleep-cycle cleanup. API keys must never be committed or entered in the browser UI.

## Optional local live check

```bash
python tests/gemini_live.py
```

The test prints only the result and model name, never the key.


## V13 production acceptance

After branch deploy and once Google's actual project billing is confirmed disabled,
run `python tests/pipeline_live.py --confirm-free-tier` with the existing
Studio password supplied through the local environment or terminal prompt.
It uses the existing server configuration, makes one short script, still,
and TTS request and verifies an actual MP4 through FFprobe and FFmpeg.
A 429 is a quota/busy stop. No retries or paid fallback. Do not paste secrets
into shared chat, source, issue, or commit. A passing local mock test does not
establish production model access.
