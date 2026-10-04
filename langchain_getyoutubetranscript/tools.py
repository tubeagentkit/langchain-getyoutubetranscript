"""LangChain tools for the GetYouTubeTranscript API."""

from __future__ import annotations

import json
from typing import Literal

from getyoutubetranscript import Client, GetYouTubeTranscriptError
from langchain_core.tools import BaseTool, ToolException
from langchain_core.utils import secret_from_env
from pydantic import BaseModel, Field, PrivateAttr, SecretStr

from ._client import API_KEY_ENV, format_transcript, make_client


class _ApiKeyMixin(BaseModel):
    api_key: SecretStr | None = Field(default_factory=secret_from_env(API_KEY_ENV, default=None))
    """GetYouTubeTranscript API key. Defaults to the ``GETYOUTUBETRANSCRIPT_API_KEY`` env var."""

    _client: Client | None = PrivateAttr(default=None)

    @property
    def client(self) -> Client:
        if self._client is None:
            self._client = make_client(self.api_key)
        return self._client


class TranscriptInput(BaseModel):
    video: str = Field(description="YouTube video URL (watch, youtu.be, Shorts or live) or the 11-character video ID.")
    language: str | None = Field(default=None, description="Optional caption language code, e.g. 'en' or 'es'.")
    timestamps: bool = Field(
        default=False,
        description="Set to true to prefix each caption line with its start time, e.g. [1:05], for quoting or linking moments.",
    )


class GetYouTubeTranscriptTool(_ApiKeyMixin, BaseTool):  # type: ignore[override]
    """Get the transcript of a YouTube video.

    Setup:
        ``pip install langchain-getyoutubetranscript`` and set ``GETYOUTUBETRANSCRIPT_API_KEY``.

    Invoke:
        .. code-block:: python

            tool = GetYouTubeTranscriptTool()
            tool.invoke({"video": "https://youtu.be/jNQXAC9IVRw", "timestamps": True})
    """

    name: str = "youtube_transcript"
    description: str = (
        "Get the transcript (spoken text) of a YouTube video from its URL or video ID, with the title and channel. "
        "Use it to summarize, quote or answer questions about a video."
    )
    args_schema: type[BaseModel] = TranscriptInput
    handle_tool_error: bool = True

    def _run(self, video: str, language: str | None = None, timestamps: bool = False, **kwargs: object) -> str:
        try:
            result = self.client.get_transcript(video, language=language, timestamps=timestamps)
        except GetYouTubeTranscriptError as e:
            raise ToolException(e.message) from e
        return format_transcript(result, timestamps)


class SearchInput(BaseModel):
    query: str = Field(description="What to search YouTube for.")
    type: Literal["video", "channel"] = Field(default="video", description="Search for videos or channels.")
    page_token: str | None = Field(
        default=None, description="continuation_token from a previous search result, to get the next page."
    )


class GetYouTubeTranscriptSearchTool(_ApiKeyMixin, BaseTool):  # type: ignore[override]
    """Search YouTube for videos or channels.

    Invoke:
        .. code-block:: python

            GetYouTubeTranscriptSearchTool().invoke({"query": "linear algebra lecture"})
    """

    name: str = "youtube_search"
    description: str = (
        "Search YouTube for videos or channels. Returns JSON with titles, video or channel IDs, links, channel, "
        "views, length and upload date, plus a continuation_token for the next page."
    )
    args_schema: type[BaseModel] = SearchInput
    handle_tool_error: bool = True

    def _run(self, query: str, type: str = "video", page_token: str | None = None, **kwargs: object) -> str:
        try:
            result = self.client.search(query, type=type, page_token=page_token)
        except GetYouTubeTranscriptError as e:
            raise ToolException(e.message) from e
        return json.dumps(result, ensure_ascii=False)
