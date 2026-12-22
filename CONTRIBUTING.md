# Contributing

Please open an issue describing the problem, proposed change and reproducible steps. Do not include credentials, personal data or copyrighted media. Discuss code contributions before submitting them while the project license is pending.

For proposed changes, use a separate branch, keep changes small, document dependencies and their licenses, and include relevant tests. Suggested local checks after installing reviewed dependencies:

- python -m unittest discover -s tests -p '*_test.py'
- python tests/test_router.py
- npm test (requires the documented media dependencies)

Report actual results and failures. Do not claim successful execution if tests were not run. Do not deploy, publish media or use paid APIs without owner approval. See SECURITY.md for deployment constraints.
