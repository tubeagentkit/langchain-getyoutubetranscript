"""Shared API key handling for the tools and the loader."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from getyoutubetranscript import Client, to_timed_text
from pydantic import SecretStr

API_KEY_ENV = "GETYOUTUBETRANSCRIPT_API_KEY"


def make_client(api_key: SecretStr | None) -> Client:
    if api_key is None or not api_key.get_secret_value():
        raise ValueError(
            f"A GetYouTubeTranscript API key is required. Pass api_key=... or set {API_KEY_ENV}. "
            "Get one at https://getyoutubetranscript.com/dashboard"
        )
    return Client(api_key=api_key.get_secret_value())


def format_transcript(result: Mapping[str, Any], timestamps: bool) -> str:
    """Title and channel header, then the transcript (``[m:ss]`` lines when timestamps)."""
    body = to_timed_text(result) if timestamps and result.get("segments") else result.get("transcript", "")
    header = f"Title: {result.get('title', '')}\nChannel: {result.get('author_name', '')}\nLanguage: {result.get('language_code', '')}"
    return f"{header}\n\n{body}"
