"""
Tests for answers the outline and transcript steps cannot use (#53, #57)

A local server answers in the protocol of each provider, so Esperanto, LangChain and
the parser are the real ones: some providers' clients raise before returning an empty answer.
"""

import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

import pytest
from esperanto import EmptyCompletionError
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import AIMessage

from podcast_creator import nodes
from podcast_creator.core import Outline, Segment
from podcast_creator.nodes import generate_outline_node, generate_transcript_node
from podcast_creator.speakers import Speaker, SpeakerProfile

VALID = {
    "outline": '{"segments": [{"name": "Intro", "description": "Opening", "size": "short"}]}',
    "transcript": '{"transcript": [{"speaker": "Alice", "dialogue": "Hello"}]}',
}
UNKNOWN_SPEAKER = '{"transcript": [{"speaker": "Mallory", "dialogue": "Hello"}]}'
STEPS = ["outline", "transcript"]
EMPTY = {
    "none": None,
    "empty": "",
    "whitespace": " \n\t ",
    "think block": "<think>planning the episode</think>",
    "think block cut": "<think>planning the epis",
}


def _openai(text, reason, refusal=None):
    message = {"role": "assistant", "content": text}
    if refusal is not None:
        message["refusal"] = refusal
    return {
        "id": "1",
        "object": "chat.completion",
        "created": 1,
        "model": "test-model",
        "choices": [{"index": 0, "message": message, "finish_reason": reason}],
    }


def _anthropic(text, reason):
    return {
        "id": "1",
        "type": "message",
        "role": "assistant",
        "model": "test-model",
        "content": [{"type": "text", "text": text}] if text is not None else [],
        "stop_reason": reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }


def _ollama(text, reason):
    return {
        "model": "test-model",
        "created_at": "2026-01-01T00:00:00Z",
        "message": {"role": "assistant", "content": text or ""},
        "done": True,
        "done_reason": reason,
    }


PROTOCOLS = {"openai-compatible": _openai, "anthropic": _anthropic, "ollama": _ollama}
# How each one says that the answer is complete, and that the token budget ran out
STOP = {"openai-compatible": "stop", "anthropic": "end_turn", "ollama": "stop"}
OUT_OF_BUDGET = {"openai-compatible": "length", "anthropic": "max_tokens", "ollama": "length"}


@pytest.fixture
def server(monkeypatch):
    """Answers each request with the next of ``answers``, repeating the last one."""

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            answers = self.server.answers
            answer = answers[min(self.server.requests, len(answers) - 1)]
            self.server.requests += 1
            body = json.dumps(answer).encode() + b"\n"
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    http_server = HTTPServer(("127.0.0.1", 0), Handler)
    http_server.requests = 0
    http_server.answers = []
    for proxy in ("HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
        monkeypatch.delenv(proxy, raising=False)
    thread = threading.Thread(target=http_server.serve_forever, args=(0.01,), daemon=True)
    thread.start()
    yield http_server
    http_server.shutdown()
    http_server.server_close()
    thread.join()


def _run(step, provider="openai-compatible", base_url=None, **options):
    model_config = {"api_key": "test", "base_url": base_url}
    if provider == "anthropic":
        # The locked anthropic SDK has no output_config, which json_schema needs
        model_config["structured"] = {"type": "json"}
    config = {
        f"{step}_provider": provider,
        f"{step}_model": "test-model",
        f"{step}_config": model_config,
        "retry_wait_multiplier": 0,
        **options,
    }
    speakers = [
        Speaker(name="Alice", voice_id="a", backstory="b", personality="p"),
        Speaker(name="Bob", voice_id="b", backstory="b", personality="p"),
    ]
    state = {
        "briefing": "test",
        "num_segments": 1,
        "content": "content",
        "speaker_profile": SpeakerProfile(tts_provider="openai", tts_model="tts-1", speakers=speakers),
        "outline": Outline(segments=[Segment(name="Intro", description="Opening", size="short")]),
    }
    node = generate_outline_node if step == "outline" else generate_transcript_node
    return asyncio.run(node(state, {"configurable": config}))


def _ask(server, step, provider="openai-compatible", **options):
    url = f"http://127.0.0.1:{server.server_port}"
    return _run(step, provider, url + "/v1" if provider == "openai-compatible" else url, **options)


def _assert_valid(step, result):
    if step == "outline":
        assert [segment.name for segment in result["outline"].segments] == ["Intro"]
    else:
        assert [(d.speaker, d.dialogue) for d in result["transcript"]] == [("Alice", "Hello")]


@pytest.mark.parametrize("step", STEPS)
class TestInvalidAnswer:
    def test_broken_json_then_a_valid_answer(self, server, step):
        server.answers = [_openai('{"broken": ', "stop"), _openai(VALID[step], "stop")]
        _assert_valid(step, _ask(server, step))
        assert server.requests == 2

    @pytest.mark.parametrize("attempts", [1, 2, 3])
    def test_broken_json_every_time_raises_after_the_configured_attempts(self, server, step, attempts):
        server.answers = [_openai("not json", "stop")]
        with pytest.raises(OutputParserException, match="not json"):
            _ask(server, step, retry_max_attempts=attempts)
        assert server.requests == attempts

    def test_json_with_the_wrong_shape_is_repeated(self, server, step):
        server.answers = [_openai("{}", "stop"), _openai(VALID[step], "stop")]
        _assert_valid(step, _ask(server, step))
        assert server.requests == 2

    def test_an_ordinary_value_error_is_raised_at_once(self, server, step):
        server.answers = [_openai(VALID[step], "stop")]
        with patch.object(nodes, "extract_text_content", side_effect=ValueError("a bug")):
            with pytest.raises(ValueError, match="a bug"):
                _ask(server, step)
        assert server.requests == 1


def test_an_unknown_speaker_is_repeated(server):
    server.answers = [_openai(UNKNOWN_SPEAKER, "stop"), _openai(VALID["transcript"], "stop")]
    _assert_valid("transcript", _ask(server, "transcript"))
    assert server.requests == 2


@pytest.mark.parametrize("step", STEPS)
class TestEmptyAnswer:
    @pytest.mark.parametrize("provider", PROTOCOLS)
    @pytest.mark.parametrize("text", EMPTY.values(), ids=EMPTY.keys())
    def test_out_of_budget_makes_one_request(self, server, step, provider, text):
        reason = OUT_OF_BUDGET[provider]
        server.answers = [PROTOCOLS[provider](text, reason)]
        with pytest.raises(EmptyCompletionError) as raised:
            _ask(server, step, provider)

        assert server.requests == 1
        message = str(raised.value)
        for part in ("empty", step, f"{provider}/test-model", reason, f"max_tokens in {step}_config"):
            assert part in message
        assert raised.value.model == "test-model"
        assert raised.value.finish_reason == reason

    @pytest.mark.parametrize("provider", PROTOCOLS)
    @pytest.mark.parametrize("text", EMPTY.values(), ids=EMPTY.keys())
    def test_any_other_reason_is_repeated(self, server, step, provider, text):
        answer, stop = PROTOCOLS[provider], STOP[provider]
        server.answers = [answer(text, stop), answer(VALID[step], stop)]
        _assert_valid(step, _ask(server, step, provider))
        assert server.requests == 2

    @pytest.mark.parametrize("reason", ["stop", "content_filter"])
    def test_empty_every_time_raises_after_the_configured_attempts(self, server, step, reason):
        server.answers = [_openai("", reason)]
        with pytest.raises(EmptyCompletionError) as raised:
            _ask(server, step, retry_max_attempts=2)

        assert server.requests == 2
        message = str(raised.value)
        for part in ("empty", step, "openai-compatible/test-model", reason):
            assert part in message
        assert "max_tokens" not in message

    @pytest.mark.parametrize("reason", ["stop", "content_filter"])
    def test_a_refusal_is_named_in_the_error(self, server, step, reason):
        """OpenAI's structured outputs return a refusal instead of the content"""
        server.answers = [_openai(None, reason, refusal="I can't help with that.")]
        with pytest.raises(EmptyCompletionError) as raised:
            _ask(server, step, retry_max_attempts=2)

        assert server.requests == 2
        assert "The model refused: I can't help with that." in str(raised.value)

    @pytest.mark.parametrize("refusal", [None, ""])
    def test_no_refusal_is_not_mentioned(self, server, step, refusal):
        server.answers = [_openai("", "stop", refusal=refusal)]
        with pytest.raises(EmptyCompletionError) as raised:
            _ask(server, step, retry_max_attempts=1)
        assert "refused" not in str(raised.value)

    def test_text_cut_by_the_budget_is_not_an_empty_answer(self, server, step):
        """It follows the rule for invalid JSON, not the one for empty answers"""
        server.answers = [_openai('{"broken": ', "length"), _openai(VALID[step], "stop")]
        _assert_valid(step, _ask(server, step))
        assert server.requests == 2

    @pytest.mark.parametrize("reason, requests", [("length", 1), ("MAX_TOKENS", 1), ("stop", 3), (None, 3)])
    def test_esperantos_own_empty_error_gets_the_step_and_the_provider(self, step, reason, requests):
        """If the LangChain model raises EmptyCompletionError itself (lfnovo/esperanto#575)"""
        with patch.object(nodes, "AIFactory") as factory:
            model = factory.create_language.return_value.to_langchain.return_value
            calls = []

            async def ainvoke(prompt):
                calls.append(prompt)
                raise EmptyCompletionError("test-model", reason)

            model.ainvoke = ainvoke
            with pytest.raises(EmptyCompletionError) as raised:
                _run(step)

        assert len(calls) == requests
        message = str(raised.value)
        assert f"The {step} model openai-compatible/test-model returned an empty response" in message
        assert f"finish reason: {reason or 'not given'}" in message
        assert ("max_tokens in" in message) == (requests == 1)
        assert raised.value.finish_reason == reason
        assert isinstance(raised.value.__cause__, EmptyCompletionError)

    # The names below come from providers whose LangChain package is not a dependency
    # (Google and Cohere) and from the Responses API of OpenAI
    @pytest.mark.parametrize(
        "metadata, requests",
        [
            ({"finish_reason": "MAX_TOKENS"}, 1),
            ({"status": "incomplete", "incomplete_details": {"reason": "max_output_tokens"}}, 1),
            ({"status": "completed", "incomplete_details": None}, 3),
            ({"finish_reason": "SAFETY"}, 3),
            ({"finish_reason": None}, 3),
            ({}, 3),
        ],
    )
    def test_reason_in_the_metadata(self, step, metadata, requests):
        answer = AIMessage(content=[{"type": "thinking", "thinking": "hmm"}], response_metadata=metadata)
        with patch.object(nodes, "AIFactory") as factory:
            model = factory.create_language.return_value.to_langchain.return_value
            calls = []

            async def ainvoke(prompt):
                calls.append(prompt)
                return answer

            model.ainvoke = ainvoke
            with pytest.raises(EmptyCompletionError, match="empty") as raised:
                _run(step)
        assert len(calls) == requests
        assert ("max_tokens in" in str(raised.value)) == (requests == 1)
