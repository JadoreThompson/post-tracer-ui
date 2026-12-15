from __future__ import annotations

import os

DEFAULT_API_URL = "http://localhost:8000"
API_URL_ENV_VAR = "POST_TRACER_API_URL"


def resolve_api_url(explicit: str | None = None) -> str:
    """Resolve the API base URL from CLI args, environment, or the default."""
    url = explicit or os.environ.get(API_URL_ENV_VAR) or DEFAULT_API_URL
    return url.rstrip("/")
