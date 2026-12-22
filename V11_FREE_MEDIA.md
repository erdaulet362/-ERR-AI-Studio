# V11 free media

The V10 Gemini chat model and existing projects remain unchanged. The editor now supports:
- Sana Classic keyless image generation through the documented image.pollinations.ai endpoint.
  One request per 46s on this server; provider shared-IP limits may reject requests.
  The prompt goes to Pollinations, never the Gemini key. No paid fallback.
- Native Google Gemini 3.8 Flash-Lite TTS using the existing Gemini key, with
  explicit free-tier/no-billing confirmation before generation. Catalog visibility
  is not a promise of account quota. KK, RU, EN, four prebuilt voices.
- Parse existing three-scene Gemini scripts (SCENE/DURATION/VISUAL/NARRATION);
  prepare a storyboard without replacing existing media; generate each image
  in order or generate all remaining images sequentially with the documented cooldown; voice each scene and pad to its timeline duration; animate stills;
  estimate subtitle timing from the individual scene audio; preview/export MP4.
  These are animated stills, not a true text-to-video diffusion model.
- 720p option recommended for Render Free. Existing 1080p/2160p are retained.
  The original private studio authentication and existing environment values stay.
- Live media calls are not made automatically on deployment. Refresh models in
  Settings if TTS is unavailable. Back up projects first.

Official docs checked 2026-12-22:
https://gen.pollinations.ai/docs/tag/image
https://aistudio.google.com/docs/speech-generation
https://aistudio.google.com/docs/pricing#gemini-3.8-flash-lite-tts

Tests: python -m unittest discover -s tests -p 'free_media_test.py'; node tests/v11.cjs.
Live API availability still needs a user-initiated test with the configured project.
