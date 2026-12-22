# Local verification checklist

Run from the repository root on an isolated machine. Do not configure paid providers or production credentials.

1. Review dependency and model terms in SOURCES.md and ROADMAP.md. Preserve third-party notices. Verify rights to bundled MP4 files.
2. Scan tracked files and all Git history using a trusted secret scanner (for example Gitleaks). Never paste detected values into issues. Rotate confirmed exposed credentials before rewriting history.
3. Create a Python 3.12 virtual environment and install reviewed requirements. Stop on unavailable versions; do not silently change pins.
4. Run:
   ```sh
   python -m unittest discover -s tests -p '*_test.py'
   python tests/test_router.py
   npm test
   ```
   Media tests require documented FFmpeg and other local dependencies.
5. Record commit SHA, environment, exit codes and failures. Historical results are not fresh test evidence.
6. Confirm copyright ownership and license scope before adding a root license.
7. Review and merge documentation only with owner approval.

Current audit: main tree returned 132 entries without truncation. The automated content scan exceeded the connector call limit; no complete secret-scan result is available. Git history and binary media remain unreviewed. No test execution or deployment was performed.
