# Local development quickstart

The project is an experimental AI-assisted media studio. The following commands are based on the existing README; this guide has not yet been validated on a clean machine.

## Requirements

Linux x86-64, Python 3.12, Node 24, npm, FFmpeg with ffprobe and libx264, and DejaVu Sans Bold. Model weights and voice assets are separate and may have additional license requirements.

```sh
git clone https://github.com/erdaulet362/-ERR-AI-Studio.git
cd -- -ERR-AI-Studio
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci --ignore-scripts
```

Review models.sh and applicable licenses before downloading models. Keep credentials outside Git. For local-only development, start `python server.py` and open `http://127.0.0.1:3000`. Do not bind to a public interface without authentication and HTTPS.

## Verification

```sh
python -m unittest discover -s tests -p '*_test.py'
python tests/test_router.py
```

See SECURITY.md, TEST_REPORT.md and CHECKPOINT.md for limits. Mock tests do not establish live provider availability. Do not configure paid providers for these checks.
