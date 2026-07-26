from __future__ import annotations

import platform
from datetime import datetime, timezone


def runtime_metadata() -> dict[str, str]:
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "python_version": platform.python_version(),
        "platform": platform.platform(),
    }

