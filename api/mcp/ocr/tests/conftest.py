"""Pytest configuration for OCR tests.

Sets GOOGLE_APPLICATION_CREDENTIALS to a dummy value at collection time so the
module-level EnvironmentError guard in api.mcp.ocr.app.main doesn't block test
collection. Individual tests that verify the missing-credential behaviour must
clear the env var AND remove the cached module before importing.
"""

import os

# Set before any test module is imported so the guard passes during collection.
if not os.getenv("GOOGLE_APPLICATION_CREDENTIALS"):
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "/fake/credentials.json"
