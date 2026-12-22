# Open-source readiness review

Status: preliminary documentation review; not a certification or grant eligibility claim.

## Evidence reviewed
README.md, SOURCES.md, SECURITY.md, TEST_REPORT.md, requirements.txt, package.json, models.sh, .gitignore, .env.example and third_party directory listing.

## Licensing
No root LICENSE was found. SOURCES.md documents FreeLLMAPI as MIT; third_party contains Agent-Reach-MIT.txt and Lemo-MIT.txt. These notices do not establish rights to all project code or assets. Qwen GGUF and ISSAI Piper voice are downloaded separately; verify exact model revisions and license terms. FFmpeg build includes libx264; review distribution obligations. Review every direct and transitive dependency, bundled asset and copied source before selecting a project license. Owner must confirm copyright ownership and intended license scope. Do not apply MIT indiscriminately.

## Security
Root .gitignore excludes environment files, models, data and SQLite files; .env.example has empty password and gateway key fields. This is not proof that secrets are absent. Full tree and history secret scanning, dependency audit and remediation remain pending. SECURITY.md documents single-user authentication and remaining isolation limitations.

## Tests
Historical results in TEST_REPORT.md include 23 unit tests plus seven router tests for 9.2 local and media/browser checks with limitations. No tests were rerun during this review. Run clean-environment checks and record commit, commands and results.

## Before applying
Confirm licensing, scan secrets, validate tests, add a reviewed English README to the default branch, and report only verified adoption metrics. No grant eligibility or approval is established.
