"""The one line scoring.py needs from a service's base module."""

import json
import time
from typing import Any


def log(**fields: Any) -> None:
    print(json.dumps({"ts": round(time.time(), 3), **fields}, default=str), flush=True)
