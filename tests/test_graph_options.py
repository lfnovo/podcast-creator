"""
Tests for num_segments, the retries and TTS_BATCH_SIZE in create_podcast
and in a run that starts at podcast_graph: an explicit value is used or
rejected, never replaced, and a wrong value raises before generation
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from podcast_creator.episodes import EpisodeProfile
from podcast_creator.graph import create_podcast, graph
from podcast_creator.retry import get_retry_config


def _create(output_dir, fake_graph, profile=None, **kwargs):
    with patch("podcast_creator.graph.graph", fake_graph), patch(
        "podcast_creator.graph.load_speaker_config", return_value=MagicMock()
    ), patch("podcast_creator.graph.load_episode_config", return_value=profile):
        asyncio.run(
            create_podcast(
                content="content",
                episode_name="episode",
                output_dir=str(output_dir),
                episode_profile="profile" if profile else None,
                speaker_config=None if profile else "speakers",
                briefing=None if profile else "briefing",
                **kwargs,
            )
        )


def _run(tmp_path, profile=None, **kwargs):
    """Run create_podcast with the graph mocked; return the state and the configurable it received."""
    fake_graph = MagicMock()
    fake_graph.ainvoke = AsyncMock(
        return_value={
            "outline": None,
            "transcript": [],
            "final_output_file_path": None,
            "audio_clips": [],
        }
    )
    _create(tmp_path, fake_graph, profile, **kwargs)
    call = fake_graph.ainvoke.call_args
    return call.args[0], call.kwargs["config"]["configurable"]


def _assert_rejected(tmp_path, name, profile=None, **kwargs):
    """create_podcast raises an error that names the option; nothing is generated or written."""
    fake_graph = MagicMock()
    fake_graph.ainvoke = AsyncMock()
    output_dir = tmp_path / "episode"

    with pytest.raises(ValueError, match=name):
        _create(output_dir, fake_graph, profile, **kwargs)

    fake_graph.ainvoke.assert_not_called()
    assert not output_dir.exists()


def _profile(**kwargs):
    return EpisodeProfile(speaker_config="speakers", default_briefing="briefing", **kwargs)


class TestNumSegments:
    def test_argument_overrides_profile(self, tmp_path):
        state, _ = _run(tmp_path, _profile(num_segments=5), num_segments=2)
        assert state["num_segments"] == 2

    def test_profile_value_used_without_argument(self, tmp_path):
        state, _ = _run(tmp_path, _profile(num_segments=5))
        assert state["num_segments"] == 5

    def test_default_is_3_without_profile(self, tmp_path):
        state, _ = _run(tmp_path)
        assert state["num_segments"] == 3

    @pytest.mark.parametrize("value", [1, 20])
    def test_limits_are_accepted(self, tmp_path, value):
        state, _ = _run(tmp_path, num_segments=value)
        assert state["num_segments"] == value

    @pytest.mark.parametrize("value", ["3", 3.0])
    def test_whole_number_is_converted_as_in_the_profile(self, tmp_path, value):
        state, _ = _run(tmp_path, num_segments=value)
        assert state["num_segments"] == 3
        assert type(state["num_segments"]) is int
        assert _profile(num_segments=value).num_segments == 3

    @pytest.mark.parametrize(
        "value", [0, -1, 21, "21", 2.5, 20.5, False, "", "abc", [], float("nan"), float("inf")]
    )
    def test_invalid_argument_rejected_before_generation(self, tmp_path, value):
        _assert_rejected(tmp_path, "num_segments", num_segments=value)

    def test_zero_argument_is_not_replaced_by_the_profile(self, tmp_path):
        _assert_rejected(
            tmp_path, "num_segments", _profile(num_segments=5), num_segments=0
        )


class TestRetryArguments:
    def test_zero_wait_is_used(self, tmp_path):
        _, configurable = _run(tmp_path, retry_wait_multiplier=0)
        assert configurable["retry_wait_multiplier"] == 0
        assert get_retry_config(configurable)["wait_multiplier"] == 0

    def test_one_attempt_is_used(self, tmp_path):
        _, configurable = _run(tmp_path, retry_max_attempts=1)
        assert get_retry_config(configurable)["max_attempts"] == 1

    def test_argument_overrides_environment(self, tmp_path, monkeypatch):
        monkeypatch.setenv("PODCAST_RETRY_MAX_ATTEMPTS", "7")
        monkeypatch.setenv("PODCAST_RETRY_WAIT_MULTIPLIER", "7")
        _, configurable = _run(tmp_path, retry_max_attempts=2, retry_wait_multiplier=0)
        retry_config = get_retry_config(configurable)
        assert retry_config["max_attempts"] == 2
        assert retry_config["wait_multiplier"] == 0

    def test_without_argument_environment_then_default_apply(self, tmp_path, monkeypatch):
        monkeypatch.setenv("PODCAST_RETRY_MAX_ATTEMPTS", "7")
        _, configurable = _run(tmp_path)
        assert "retry_max_attempts" not in configurable
        assert "retry_wait_multiplier" not in configurable
        retry_config = get_retry_config(configurable)
        assert retry_config["max_attempts"] == 7
        assert retry_config["wait_multiplier"] == 5

    @pytest.mark.parametrize(
        "option, value",
        [
            ("retry_max_attempts", 0),
            ("retry_max_attempts", -1),
            ("retry_max_attempts", False),
            ("retry_max_attempts", "0"),
            ("retry_max_attempts", 0.5),
            ("retry_max_attempts", "abc"),
            ("retry_wait_multiplier", -1),
            ("retry_wait_multiplier", "-1"),
            ("retry_wait_multiplier", ""),
            ("retry_wait_multiplier", float("inf")),
        ],
    )
    def test_invalid_argument_rejected_before_generation(self, tmp_path, option, value):
        _assert_rejected(tmp_path, option, **{option: value})


class TestEnvironment:
    @pytest.mark.parametrize(
        "variable, value",
        [
            ("PODCAST_RETRY_MAX_ATTEMPTS", "0"),
            ("PODCAST_RETRY_MAX_ATTEMPTS", "-1"),
            ("PODCAST_RETRY_MAX_ATTEMPTS", "abc"),
            ("PODCAST_RETRY_MAX_ATTEMPTS", ""),
            ("PODCAST_RETRY_WAIT_MULTIPLIER", "-1"),
            ("PODCAST_RETRY_WAIT_MULTIPLIER", "1.5"),
            ("PODCAST_RETRY_WAIT_MAX", "-1"),
            ("PODCAST_RETRY_WAIT_MAX", "abc"),
            ("TTS_BATCH_SIZE", "0"),
            ("TTS_BATCH_SIZE", "-2"),
            ("TTS_BATCH_SIZE", "abc"),
            ("TTS_BATCH_SIZE", ""),
        ],
    )
    def test_invalid_variable_rejected_before_generation(
        self, tmp_path, monkeypatch, variable, value
    ):
        monkeypatch.setenv(variable, value)
        _assert_rejected(tmp_path, variable)

    def test_valid_variables_are_accepted(self, tmp_path, monkeypatch):
        monkeypatch.setenv("PODCAST_RETRY_MAX_ATTEMPTS", "1")
        monkeypatch.setenv("PODCAST_RETRY_WAIT_MULTIPLIER", "0")
        monkeypatch.setenv("PODCAST_RETRY_WAIT_MAX", "0")
        monkeypatch.setenv("TTS_BATCH_SIZE", "1")
        _, configurable = _run(tmp_path)
        assert get_retry_config(configurable) == {
            "max_attempts": 1,
            "wait_multiplier": 0,
            "wait_max": 0,
        }


class TestDirectGraphRun:
    """A run that starts at podcast_graph skips create_podcast(), so the first step rejects what any step would"""

    @pytest.mark.parametrize(
        "env, state, configurable, name",
        [
            ({"TTS_BATCH_SIZE": "0"}, {}, {}, "TTS_BATCH_SIZE"),
            ({"TTS_BATCH_SIZE": "abc"}, {}, {}, "TTS_BATCH_SIZE"),
            ({}, {}, {"audio_gap_ms": -1}, "audio_gap_ms"),
            ({}, {"num_segments": 0}, {}, "num_segments"),
            ({}, {"num_segments": 21}, {}, "num_segments"),
            ({}, {}, {"retry_max_attempts": 0}, "retry_max_attempts"),
            ({}, {}, {"retry_wait_multiplier": -1}, "retry_wait_multiplier"),
            ({}, {}, {"retry_wait_max": -1}, "retry_wait_max"),
            ({"PODCAST_RETRY_MAX_ATTEMPTS": "0"}, {}, {}, "PODCAST_RETRY_MAX_ATTEMPTS"),
            ({"PODCAST_RETRY_WAIT_MAX": "abc"}, {}, {}, "PODCAST_RETRY_WAIT_MAX"),
        ],
    )
    def test_invalid_setting_rejected_before_a_model_is_created(
        self, tmp_path, monkeypatch, env, state, configurable, name
    ):
        for variable, value in env.items():
            monkeypatch.setenv(variable, value)

        initial_state = {
            "content": "content",
            "briefing": "briefing",
            "num_segments": 3,
            "language": None,
            "outline": None,
            "transcript": [],
            "audio_clips": [],
            "final_output_file_path": None,
            "output_dir": tmp_path,
            "episode_name": "episode",
            "speaker_profile": MagicMock(speakers=[]),
            "json_mode_models": [],
            **state,
        }
        text_model = MagicMock()
        text_model.ainvoke = AsyncMock()

        with patch("podcast_creator.nodes.AIFactory") as mock_factory:
            mock_factory.create_language.return_value.to_langchain.return_value = text_model
            with pytest.raises(ValueError, match=name):
                asyncio.run(
                    graph.ainvoke(initial_state, config={"configurable": configurable})
                )

        mock_factory.create_language.assert_not_called()
        mock_factory.create_text_to_speech.assert_not_called()
        text_model.ainvoke.assert_not_called()
        assert list(tmp_path.iterdir()) == []

    @pytest.mark.parametrize("state", [{"num_segments": None}, {}])
    def test_default_segments_without_a_value_in_the_state(self, tmp_path, state):
        """None, or no key at all, means "not given": the outline is asked for the default"""
        initial_state = {
            "content": "content",
            "briefing": "briefing",
            "language": None,
            "speaker_profile": MagicMock(speakers=[]),
            "json_mode_models": [],
            **state,
        }
        text_model = MagicMock()
        text_model.ainvoke = AsyncMock(side_effect=ValueError("stop after the outline prompt"))

        with patch("podcast_creator.nodes.AIFactory") as mock_factory, patch(
            "podcast_creator.nodes.get_outline_prompter"
        ) as mock_prompter:
            mock_factory.create_language.return_value.to_langchain.return_value = text_model
            mock_prompter.return_value.render.return_value = "prompt"
            with pytest.raises(ValueError, match="stop after the outline prompt"):
                asyncio.run(graph.ainvoke(initial_state, config={"configurable": {}}))

        assert mock_prompter.return_value.render.call_args[0][0]["num_segments"] == 3
