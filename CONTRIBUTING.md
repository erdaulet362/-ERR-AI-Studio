# Contributing to ERR AI Studio

ERR AI Studio is an experimental AI-assisted media workflow project. Contributions that improve reproducibility, accessibility, documentation and local reliability are welcome. Review the repository's licensing status before redistributing code; this document does not grant a license.

## Getting started

Read README.md, ROADMAP.md and SECURITY.md. Use a local environment and a separate branch. Do not expose the development server publicly. Never commit credentials, private media, model weights or database files.

## Reporting issues

Include the version or commit, operating system, reproduction steps, expected and actual behavior, and sanitized logs. Report security issues privately to the maintainer rather than posting secrets or exploit details publicly.

## Changes and tests

Keep changes focused. Explain the motivation, affected components and limitations. Run `python -m unittest discover -s tests -p '*_test.py'` and `python tests/test_router.py` when dependencies are available. For UI changes, run syntax checks and the relevant browser tests. Distinguish mocked provider tests from live calls. Do not make paid provider requests or publish media without explicit authorization.

In a pull request, list the commands actually run and their results. Clearly mark skipped tests and unverified claims. Include only assets and code you have permission to contribute.
