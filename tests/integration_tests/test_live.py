"""Live tests against the real API. Skipped unless GETYOUTUBETRANSCRIPT_API_KEY is set; each run spends credits."""

from __future__ import annotations

import json
import os

import pytest

from langchain_getyoutubetranscript import (
    GetYouTubeTranscriptLoader,
    GetYouTubeTranscriptSearchTool,
    GetYouTubeTranscriptTool,
)

pytestmark = pytest.mark.skipif(not os.environ.get("GETYOUTUBETRANSCRIPT_API_KEY"), reason="no API key")
VIDEO = "https://youtu.be/5e37ZT3SQbk"


def test_tool_timestamps():
    out = GetYouTubeTranscriptTool().invoke({"video": VIDEO, "timestamps": True})
    lines = [line for line in out.splitlines() if line.startswith("[")]
    assert out.startswith("Title: ")
    assert len(lines) > 400


def test_tool_bad_video_returns_message():
    out = GetYouTubeTranscriptTool().invoke({"video": "notavalidvideo"})
    assert "YouTube video" in out


def test_search_tool():
    data = json.loads(GetYouTubeTranscriptSearchTool().invoke({"query": "linear algebra lecture"}))
    assert data["video_results"]


def test_loader():
    doc = GetYouTubeTranscriptLoader(VIDEO).load()[0]
    assert doc.metadata["video_id"] == "5e37ZT3SQbk"
    assert len(doc.page_content) > 10_000
