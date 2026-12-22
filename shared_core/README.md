# ERR Shared Core — V12 candidate

Dependency-free runtime guard. No models or services are started by importing it.
Both projects must explicitly use the same absolute lock path on the same host.
Separate data directories and credentials remain mandatory.
A stale lock blocks work; verify the recorded PID and absence of running jobs before manual removal.
Run from repository root: python -m unittest discover -s tests -p shared_runtime_test.py
Status: candidate; integration and live tests pending. No paid APIs.
