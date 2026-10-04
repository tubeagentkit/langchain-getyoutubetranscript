from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from langchain_getyoutubetranscript import GetYouTubeTranscriptLoader

RESULT = {
    "video_id": "jNQXAC9IVRw",
    "language_code": "en",
    "title": "Me at the zoo",
    "author_name": "jawed",
    "transcript": "All right, so here we are",
    "word_count": 6,
    "segments": [{"start": 61.0, "duration": 2.0, "text": "All right, so here we are"}],
}


def _loader(**kwargs) -> tuple[GetYouTubeTranscriptLoader, MagicMock]:
    loader = GetYouTubeTranscriptLoader(api_key="test-key", **kwargs)
    client = MagicMock()
    client.get_transcript.return_value = RESULT
    loader._client = client
    return loader, client


def test_one_document_per_video_with_metadata():
    loader, client = _loader(videos=["a", "b"], language="en")
    docs = loader.load()
    assert len(docs) == 2
    assert client.get_transcript.call_args.kwargs == {"language": "en", "timestamps": False}
    assert docs[0].page_content == "All right, so here we are"
    assert docs[0].metadata == {
        "source": "https://www.youtube.com/watch?v=jNQXAC9IVRw",
        "video_id": "jNQXAC9IVRw",
        "title": "Me at the zoo",
        "author_name": "jawed",
        "language_code": "en",
        "word_count": 6,
    }


def test_timestamps_give_timed_text_and_segments():
    loader, _ = _loader(videos="a", timestamps=True)
    doc = loader.load()[0]
    assert doc.page_content == "[1:01] All right, so here we are"
    assert doc.metadata["segments"] == RESULT["segments"]


def test_missing_key(monkeypatch):
    monkeypatch.delenv("GETYOUTUBETRANSCRIPT_API_KEY", raising=False)
    with pytest.raises(ValueError, match="API key is required"):
        GetYouTubeTranscriptLoader("a")
