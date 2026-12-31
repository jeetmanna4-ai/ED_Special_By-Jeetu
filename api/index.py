import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
_BACKEND_DIR = _ROOT / "backend"
for _p in (str(_ROOT), str(_BACKEND_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.main import app  # noqa: E402, F401
