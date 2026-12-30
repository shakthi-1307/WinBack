"""Test configuration.

The tests never use the network, real keys, or the developer's own database,
whatever is in their .env file.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

os.environ["WINBACK_ALLOW_FAKE_GATEWAY"] = "1"
os.environ["WINBACK_DATABASE_PATH"] = str(Path(tempfile.mkdtemp()) / "test.sqlite")
for key in ("WINBACK_API_KEY", "RAZORPAY_KEY_ID", "RAZORPAY_KEY_SECRET",
            "WINBACK_SECURE_COOKIES", "WINBACK_AI_CALLS_PER_DAY"):
    os.environ[key] = ""
