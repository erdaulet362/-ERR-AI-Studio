# ERR Studio V14 — account-free guest mode

Production branch: codex/v13-pipeline, preserving V13 and main history.
The owner UI remains protected by the existing Studio password.

## Owner

After deploying V14, open the normal site → Settings → Guest mode.
Enable only after confirming the actual Google project is on Free Tier
with billing disabled. The owner can disable generation at any time.
The guest URL is /guest; share that URL rather than the owner login.
A Render free service can discard local files even on idle spin-down.
The default is disabled until the authenticated owner enables it after each
fresh filesystem. An owner who has verified billing is off can explicitly set
STUDIO_GUEST_FREE_CONFIRMED=1 in Render Environment for restart persistence.
This does not persist the quota counters across fresh filesystems. If billing
is enabled or the plan changes, remove that setting and disable guest mode.

## Guest

No registration or owner password required. The guest sends an idea (max
300 characters) and chooses KK/RU/EN. A two-scene JSON plan uses the
approved Gemini chat model, two Sana Classic images, two Gemini TTS
WAVs, timed scene subtitles, camera zoom animation and 720p vertical MP4.
This is still-image animation, no generative text-to-video model. No uploads
or owner tools exposed. Do not enter personal or private information.
The guest session is a random HttpOnly cookie with a 24-hour expiry.
Only the holder can download their own generated MP4. Guest assets
expire after 24 hours; download promptly. Free filesystem loss can
expire assets sooner. Only guest-specific expired files are cleaned.
Reopening the page can resume the last completed scene if files survive.
No hidden paid fallback, no automatic retries after failures.

Quota guard: at most 2 job reservations, 2 script requests, 4 still
requests, 4 speech requests and 2 render attempts per UTC day on the
server filesystem, including unsuccessful attempts. One session per
browser in 24 hours, and one per trusted public peer IP per UTC day when
available. IP fingerprint is HMAC'd using owner password and date; no raw
IP stored in this database. Clearing cookies or changing IP cannot
bypass the global counter while that filesystem persists. Free service
restarts reset the counters if the filesystem is lost, so provider-side
free-tier billing/limits are the final cost protection. No identity or
perfect abuse prevention is claimed. An existing guest can download
their own result after generation is disabled. API actions are restricted
to exact public routes; every other endpoint remains owner-authenticated.

Test: `python -m unittest discover -s tests -p guest_test.py -v`: real
FastAPI requests, actual FFmpeg H264/AAC 720x1280 MP4 from simulated AI
output, two users isolated, owner login and enable confirmation, quota
reservation before calls, disable handling. Real AI calls require the
deployed owner configuration and Free Tier; not verified in executor.
