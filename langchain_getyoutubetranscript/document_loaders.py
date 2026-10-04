"""Load YouTube transcripts as LangChain Documents."""

from __future__ import annotations

from collections.abc import Iterator, Sequence

from getyoutubetranscript import to_timed_text
from langchain_core.document_loaders import BaseLoader
from langchain_core.documents import Document
from langchain_core.utils import secret_from_env
from pydantic import SecretStr

from ._client import API_KEY_ENV, make_client


class GetYouTubeTranscriptLoader(BaseLoader):
    """Load the transcripts of one or more YouTube videos, one Document per video.

    .. code-block:: python

        from langchain_getyoutubetranscript import GetYouTubeTranscriptLoader

        docs = GetYouTubeTranscriptLoader(["https://youtu.be/jNQXAC9IVRw"]).load()

    ``page_content`` is the transcript text (``[m:ss]`` lines when ``timestamps=True``).
    ``metadata`` has ``source``, ``video_id``, ``title``, ``author_name``,
    ``language_code`` and ``word_count``, plus ``segments`` when ``timestamps=True``.
    """

    def __init__(
        self,
        videos: str | Sequence[str],
        *,
        language: str | None = None,
        timestamps: bool = False,
        api_key: str | None = None,
    ) -> None:
        self.videos = [videos] if isinstance(videos, str) else list(videos)
        self.language = language
        self.timestamps = timestamps
        key = SecretStr(api_key) if api_key else secret_from_env(API_KEY_ENV, default=None)()
        self._client = make_client(key)

    def lazy_load(self) -> Iterator[Document]:
        for video in self.videos:
            result = self._client.get_transcript(video, language=self.language, timestamps=self.timestamps)
            text = to_timed_text(result) if self.timestamps and result.get("segments") else result.get("transcript", "")
            metadata = {
                "source": f"https://www.youtube.com/watch?v={result['video_id']}",
                "video_id": result["video_id"],
                "title": result.get("title", ""),
                "author_name": result.get("author_name", ""),
                "language_code": result.get("language_code", ""),
                "word_count": result.get("word_count", 0),
            }
            if self.timestamps and result.get("segments"):
                metadata["segments"] = result["segments"]
            yield Document(page_content=text, metadata=metadata)
