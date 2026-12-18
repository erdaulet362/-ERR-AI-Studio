"""Pass only approved provider and network settings from the process environment."""
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
PROVIDER_VARS=("FREELLMAPI_URL","FREELLMAPI_KEY","FREE_MODELS","FREE_CHAT_FALLBACKS","FREELLMAPI_EXPERIMENTS")
NETWORK_VARS = (
    "HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "NO_PROXY", "no_proxy",
    "SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE",
)
DEFAULT_URL="https://err-freellmapi.onrender.com/v1"


def build_env(incoming):
    runtime=ROOT/"runtime"
    output={"HOME":str(runtime), "PATH":incoming.get("PATH",os.defpath),
            "PYTHONDONTWRITEBYTECODE":"1","PYTHONPATH":os.pathsep.join(
                str(ROOT/p) for p in ("vendor","patch","source")),
            "STUDIO_DATA":str(runtime/"data"),"STUDIO_DB":str(runtime/"test.db")}
    for name in PROVIDER_VARS + NETWORK_VARS:
        if name in incoming:
            output[name]=incoming[name]
    output.setdefault("FREELLMAPI_URL",DEFAULT_URL)
    return output


def main():
    os.chdir(ROOT/"runtime")
    os.execve(sys.executable,[sys.executable,str(ROOT/"production.py"),*sys.argv[1:]],build_env(os.environ))


if __name__=="__main__":
    main()
