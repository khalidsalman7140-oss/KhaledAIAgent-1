from pathlib import Path
import os

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
WORKSPACE_DIR = ROOT / "workspace"
LOG_DIR = ROOT / "logs"
for _p in (DATA_DIR, WORKSPACE_DIR, LOG_DIR):
    _p.mkdir(parents=True, exist_ok=True)


def load_env(path=ROOT / ".env"):
    """Small .env reader; existing OS environment variables take precedence."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line=line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value=line.split("=",1)
        key=key.strip(); value=value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key]=value

load_env()
