from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest
from getyoutubetranscript import GetYouTubeTranscriptError
from langchain_tests.unit_tests import ToolsUnitTests

from langchain_getyoutubetranscript import GetYouTubeTranscriptSearchTool, GetYouTubeTranscriptTool

RESULT = {
    "video_id": "jNQXAC9IVRw",
    "language_code": "en",
    "title": "Me at the zoo",
    "author_name": "jawed",
    "transcript": "All right, so here we are",
    "word_count": 6,
    "segments": [{"start": 1.2, "duration": 2.16, "text": "All right, so here we are"}],
}


class TestTranscriptToolStandard(ToolsUnitTests):
    @property
    def tool_constructor(self) -> type[GetYouTubeTranscriptTool]:
        return GetYouTubeTranscriptTool

    @property
    def tool_constructor_params(self) -> dict:
        return {"api_key": "test-key"}

    @property
    def tool_invoke_params_example(self) -> dict:
        return {"video": "jNQXAC9IVRw", "language": "en", "timestamps": True}

    @property
    def init_from_env_params(self) -> tuple[dict, dict, dict]:
        return ({"GETYOUTUBETRANSCRIPT_API_KEY": "env-key"}, {}, {"api_key": "env-key"})


class TestSearchToolStandard(ToolsUnitTests):
    @property
    def tool_constructor(self) -> type[GetYouTubeTranscriptSearchTool]:
        return GetYouTubeTranscriptSearchTool

    @property
    def tool_constructor_params(self) -> dict:
        return {"api_key": "test-key"}

    @property
    def tool_invoke_params_example(self) -> dict:
        return {"query": "linear algebra", "type": "video"}


def _tool_with(cls, client: MagicMock):
    tool = cls(api_key="test-key")
    tool._client = client
    return tool


def test_transcript_plain_text():
    client = MagicMock()
    client.get_transcript.return_value = {k: v for k, v in RESULT.items() if k != "segments"}
    out = _tool_with(GetYouTubeTranscriptTool, client).invoke({"video": "https://youtu.be/jNQXAC9IVRw"})
    client.get_transcript.assert_called_once_with("https://youtu.be/jNQXAC9IVRw", language=None, timestamps=False)
    assert out == "Title: Me at the zoo\nChannel: jawed\nLanguage: en\n\nAll right, so here we are"


def test_transcript_timestamps():
    client = MagicMock()
    client.get_transcript.return_value = RESULT
    out = _tool_with(GetYouTubeTranscriptTool, client).invoke({"video": "jNQXAC9IVRw", "timestamps": True})
    assert out.endswith("\n\n[0:01] All right, so here we are")


def test_api_error_is_returned_to_the_agent_not_raised():
    client = MagicMock()
    client.get_transcript.side_effect = GetYouTubeTranscriptError(
        "INVALID_URL", "Not a recognizable YouTube video URL or id.", 400
    )
    out = _tool_with(GetYouTubeTranscriptTool, client).invoke({"video": "nope"})
    assert out == "Not a recognizable YouTube video URL or id."


def test_search_returns_json():
    client = MagicMock()
    client.search.return_value = {"video_results": [{"title": "x"}], "continuation_token": "t"}
    out = _tool_with(GetYouTubeTranscriptSearchTool, client).invoke(
        {"query": "q", "type": "channel", "page_token": "p"}
    )
    client.search.assert_called_once_with("q", type="channel", page_token="p")
    assert json.loads(out)["continuation_token"] == "t"


def test_missing_key_explains_how_to_get_one(monkeypatch):
    monkeypatch.delenv("GETYOUTUBETRANSCRIPT_API_KEY", raising=False)
    with pytest.raises(ValueError, match="GETYOUTUBETRANSCRIPT_API_KEY"):
        _ = GetYouTubeTranscriptTool().client
