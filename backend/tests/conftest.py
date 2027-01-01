import sys
from pathlib import Path

import pytest

# Ensure `backend/` is importable when invoking plain `pytest` directly from backend/ or repo root.
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.security import RATE_LIMITER, SECURITY_MONITOR  # noqa: E402


@pytest.fixture(autouse=True)
def _isolate_rate_limiter_per_test():
    """Keep tests isolated from cumulative request counts on the shared TestClient IP."""
    RATE_LIMITER.reset()
    SECURITY_MONITOR.unblock_all()
    yield
    RATE_LIMITER.reset()
    SECURITY_MONITOR.unblock_all()
