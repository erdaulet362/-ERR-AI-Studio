# ERR AI Studio

An early-stage, student-led AI-assisted media production and workflow automation project from Kazakhstan.

## Current capabilities
- Python/FastAPI service and browser workspace with SQLite project and task metadata.
- Provider routing with configurable model allowlists, local inference and optional external gateways.
- Script and storyboard planning, scheduled text jobs and developer-agent review.
- FFmpeg composition and export from supplied media, narration and subtitles; this is not native generative video.
- Local speech synthesis and transcript-based clip suggestions.

## Getting started
See [README.md](README.md), [ARCHITECTURE.md](ARCHITECTURE.md) and [PROVIDERS.md](PROVIDERS.md). Use an isolated local environment, review dependency and model licenses before installation, and never expose the service without authentication. External services may incur charges; configure only explicitly approved providers.

## Verification
[TEST_REPORT.md](TEST_REPORT.md) records historical unit, browser and media checks, including failures and limitations. These results have not been independently rerun for this documentation branch. Production readiness, adoption and external contributor counts are not established.

## Licensing and contributions
The repository is publicly visible but a project-wide open-source license is pending ownership and third-party review. See [OSS_READINESS.md](OSS_READINESS.md) and [CONTRIBUTING.md](CONTRIBUTING.md). Do not assume that public visibility grants redistribution rights.
