"""
Tests for node config merging logic
"""
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path

from podcast_creator.nodes import (
    DEFAULT_OUTLINE_MAX_TOKENS,
    DEFAULT_TRANSCRIPT_MAX_TOKENS,
    generate_outline_node,
    generate_transcript_node,
    generate_single_audio_clip,
)


def _setup_language_mocks(mock_factory, mock_prompter, mock_parser):
    """Helper to wire up common mocks for LLM node tests."""
    mock_lc = MagicMock()
    mock_lc.ainvoke = AsyncMock(return_value=MagicMock(content='{"segments": []}'))
    mock_model = MagicMock()
    mock_model.to_langchain.return_value = mock_lc
    mock_factory.create_language.return_value = mock_model
    mock_prompter.return_value.render.return_value = "prompt"
    mock_parser.invoke.return_value = MagicMock(segments=[])


class TestOutlineConfigMerging:
    """Tests for outline config merging in generate_outline_node"""

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_outline_prompter")
    @patch("podcast_creator.nodes.outline_parser")
    def test_empty_config_preserves_defaults(
        self, mock_parser, mock_prompter, mock_factory
    ):
        """Test that empty outline_config preserves default max_tokens and structured"""
        _setup_language_mocks(mock_factory, mock_prompter, mock_parser)

        state = {
            "briefing": "test",
            "num_segments": 3,
            "content": "content",
            "speaker_profile": MagicMock(speakers=[]),
        }
        config = {"configurable": {"outline_config": {}}}

        asyncio.run(generate_outline_node(state, config))

        mock_factory.create_language.assert_called_once_with(
            "openai",
            "gpt-4o-mini",
            config={
                "max_tokens": DEFAULT_OUTLINE_MAX_TOKENS,
                "structured": {
                    "type": "json_schema",
                    "schema": mock_parser.pydantic_object,
                },
            },
        )

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_outline_prompter")
    @patch("podcast_creator.nodes.outline_parser")
    def test_user_config_overrides_defaults(
        self, mock_parser, mock_prompter, mock_factory
    ):
        """Test that user config overrides default max_tokens"""
        _setup_language_mocks(mock_factory, mock_prompter, mock_parser)

        state = {
            "briefing": "test",
            "num_segments": 3,
            "content": "content",
            "speaker_profile": MagicMock(speakers=[]),
        }
        config = {"configurable": {"outline_config": {"max_tokens": 6000}}}

        asyncio.run(generate_outline_node(state, config))

        mock_factory.create_language.assert_called_once_with(
            "openai",
            "gpt-4o-mini",
            config={
                "max_tokens": 6000,
                "structured": {
                    "type": "json_schema",
                    "schema": mock_parser.pydantic_object,
                },
            },
        )

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_outline_prompter")
    @patch("podcast_creator.nodes.outline_parser")
    def test_user_config_adds_new_keys(
        self, mock_parser, mock_prompter, mock_factory
    ):
        """Test that user config can add new keys like temperature"""
        _setup_language_mocks(mock_factory, mock_prompter, mock_parser)

        state = {
            "briefing": "test",
            "num_segments": 3,
            "content": "content",
            "speaker_profile": MagicMock(speakers=[]),
        }
        config = {"configurable": {"outline_config": {"temperature": 0.7}}}

        asyncio.run(generate_outline_node(state, config))

        mock_factory.create_language.assert_called_once_with(
            "openai",
            "gpt-4o-mini",
            config={
                "max_tokens": DEFAULT_OUTLINE_MAX_TOKENS,
                "structured": {
                    "type": "json_schema",
                    "schema": mock_parser.pydantic_object,
                },
                "temperature": 0.7,
            },
        )

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_outline_prompter")
    @patch("podcast_creator.nodes.outline_parser")
    def test_none_config_preserves_defaults(
        self, mock_parser, mock_prompter, mock_factory
    ):
        """Test that None outline_config preserves defaults"""
        _setup_language_mocks(mock_factory, mock_prompter, mock_parser)

        state = {
            "briefing": "test",
            "num_segments": 3,
            "content": "content",
            "speaker_profile": MagicMock(speakers=[]),
        }
        config = {"configurable": {}}

        asyncio.run(generate_outline_node(state, config))

        mock_factory.create_language.assert_called_once_with(
            "openai",
            "gpt-4o-mini",
            config={
                "max_tokens": DEFAULT_OUTLINE_MAX_TOKENS,
                "structured": {
                    "type": "json_schema",
                    "schema": mock_parser.pydantic_object,
                },
            },
        )


class TestTranscriptConfigMerging:
    """Tests for transcript config merging in generate_transcript_node"""

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_transcript_prompter")
    @patch("podcast_creator.nodes.create_validated_transcript_parser")
    def test_user_config_overrides_transcript_defaults(
        self, mock_parser_factory, mock_prompter, mock_factory
    ):
        """Test that user config overrides default transcript max_tokens"""
        mock_lc = MagicMock()
        mock_lc.ainvoke = AsyncMock(
            return_value=MagicMock(content='{"transcript": []}')
        )
        mock_model = MagicMock()
        mock_model.to_langchain.return_value = mock_lc
        mock_factory.create_language.return_value = mock_model

        mock_prompter.return_value.render.return_value = "prompt"
        mock_parser = MagicMock()
        mock_parser.invoke.return_value = MagicMock(transcript=[])
        mock_parser_factory.return_value = mock_parser

        outline = MagicMock()
        outline.segments = []
        speaker_profile = MagicMock()
        speaker_profile.get_speaker_names.return_value = ["Alice", "Bob"]

        state = {
            "briefing": "test",
            "content": "content",
            "outline": outline,
            "speaker_profile": speaker_profile,
        }
        config = {
            "configurable": {
                "transcript_config": {"max_tokens": 10000, "temperature": 0.8}
            }
        }

        asyncio.run(generate_transcript_node(state, config))

        mock_factory.create_language.assert_called_once_with(
            "openai",
            "gpt-4o-mini",
            config={
                "max_tokens": 10000,
                "structured": {
                    "type": "json_schema",
                    "schema": mock_parser.pydantic_object,
                },
                "temperature": 0.8,
            },
        )


class TestDefaultMaxTokens:
    """Tests for the default output token limits"""

    def test_default_values(self):
        assert DEFAULT_OUTLINE_MAX_TOKENS == 8192
        assert DEFAULT_TRANSCRIPT_MAX_TOKENS == 8192

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_transcript_prompter")
    @patch("podcast_creator.nodes.create_validated_transcript_parser")
    def test_transcript_uses_default_max_tokens(
        self, mock_parser_factory, mock_prompter, mock_factory
    ):
        """Test that transcript generation uses the default max_tokens without config"""
        mock_lc = MagicMock()
        mock_lc.ainvoke = AsyncMock(
            return_value=MagicMock(content='{"transcript": []}')
        )
        mock_model = MagicMock()
        mock_model.to_langchain.return_value = mock_lc
        mock_factory.create_language.return_value = mock_model
        mock_prompter.return_value.render.return_value = "prompt"
        mock_parser = MagicMock()
        mock_parser_factory.return_value = mock_parser

        outline = MagicMock()
        outline.segments = []
        speaker_profile = MagicMock()
        speaker_profile.get_speaker_names.return_value = ["Alice", "Bob"]

        state = {
            "briefing": "test",
            "content": "content",
            "outline": outline,
            "speaker_profile": speaker_profile,
        }

        asyncio.run(generate_transcript_node(state, {"configurable": {}}))

        mock_factory.create_language.assert_called_once_with(
            "openai",
            "gpt-4o-mini",
            config={
                "max_tokens": DEFAULT_TRANSCRIPT_MAX_TOKENS,
                "structured": {
                    "type": "json_schema",
                    "schema": mock_parser.pydantic_object,
                },
            },
        )


class TestStructuredOutputOverride:
    """Users can fall back to generic JSON mode for models without json_schema support"""

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_outline_prompter")
    @patch("podcast_creator.nodes.outline_parser")
    def test_outline_config_can_restore_json_mode(
        self, mock_parser, mock_prompter, mock_factory
    ):
        _setup_language_mocks(mock_factory, mock_prompter, mock_parser)
        state = {
            "briefing": "test",
            "num_segments": 3,
            "content": "content",
            "speaker_profile": MagicMock(speakers=[]),
        }
        config = {"configurable": {"outline_config": {"structured": {"type": "json"}}}}

        asyncio.run(generate_outline_node(state, config))

        _, kwargs = mock_factory.create_language.call_args
        assert kwargs["config"]["structured"] == {"type": "json"}

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_transcript_prompter")
    @patch("podcast_creator.nodes.create_validated_transcript_parser")
    def test_transcript_config_can_restore_json_mode(
        self, mock_parser_factory, mock_prompter, mock_factory
    ):
        mock_lc = MagicMock()
        mock_lc.ainvoke = AsyncMock(return_value=MagicMock(content='{"transcript": []}'))
        mock_model = MagicMock()
        mock_model.to_langchain.return_value = mock_lc
        mock_factory.create_language.return_value = mock_model
        mock_prompter.return_value.render.return_value = "prompt"
        mock_parser_factory.return_value = MagicMock()
        outline = MagicMock()
        outline.segments = []
        speaker_profile = MagicMock()
        speaker_profile.get_speaker_names.return_value = ["Alice", "Bob"]
        state = {
            "briefing": "test",
            "content": "content",
            "outline": outline,
            "speaker_profile": speaker_profile,
        }
        config = {
            "configurable": {"transcript_config": {"structured": {"type": "json"}}}
        }

        asyncio.run(generate_transcript_node(state, config))

        _, kwargs = mock_factory.create_language.call_args
        assert kwargs["config"]["structured"] == {"type": "json"}


class TestLanguagePassthrough:
    """Tests for language passthrough to template rendering"""

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_outline_prompter")
    @patch("podcast_creator.nodes.outline_parser")
    def test_outline_passes_language_to_template(
        self, mock_parser, mock_prompter, mock_factory
    ):
        """Test that language is passed to outline template render"""
        _setup_language_mocks(mock_factory, mock_prompter, mock_parser)

        state = {
            "briefing": "test",
            "num_segments": 3,
            "content": "content",
            "speaker_profile": MagicMock(speakers=[]),
            "language": "Portuguese",
        }
        config = {"configurable": {}}

        asyncio.run(generate_outline_node(state, config))

        render_call = mock_prompter.return_value.render.call_args[0][0]
        assert render_call["language"] == "Portuguese"

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_outline_prompter")
    @patch("podcast_creator.nodes.outline_parser")
    def test_outline_passes_none_when_no_language(
        self, mock_parser, mock_prompter, mock_factory
    ):
        """Test that language is None when not set in state"""
        _setup_language_mocks(mock_factory, mock_prompter, mock_parser)

        state = {
            "briefing": "test",
            "num_segments": 3,
            "content": "content",
            "speaker_profile": MagicMock(speakers=[]),
        }
        config = {"configurable": {}}

        asyncio.run(generate_outline_node(state, config))

        render_call = mock_prompter.return_value.render.call_args[0][0]
        assert render_call["language"] is None

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_transcript_prompter")
    @patch("podcast_creator.nodes.create_validated_transcript_parser")
    def test_transcript_passes_language_to_template(
        self, mock_parser_factory, mock_prompter, mock_factory
    ):
        """Test that language is passed to transcript template render"""
        mock_lc = MagicMock()
        mock_lc.ainvoke = AsyncMock(
            return_value=MagicMock(content='{"transcript": []}')
        )
        mock_model = MagicMock()
        mock_model.to_langchain.return_value = mock_lc
        mock_factory.create_language.return_value = mock_model

        mock_prompter.return_value.render.return_value = "prompt"
        mock_parser = MagicMock()
        mock_parser.invoke.return_value = MagicMock(transcript=[])
        mock_parser_factory.return_value = mock_parser

        outline = MagicMock()
        segment = MagicMock()
        segment.size = "medium"
        outline.segments = [segment]
        speaker_profile = MagicMock()
        speaker_profile.get_speaker_names.return_value = ["Alice", "Bob"]

        state = {
            "briefing": "test",
            "content": "content",
            "outline": outline,
            "speaker_profile": speaker_profile,
            "language": "Spanish",
        }
        config = {"configurable": {}}

        asyncio.run(generate_transcript_node(state, config))

        render_call = mock_prompter.return_value.render.call_args[0][0]
        assert render_call["language"] == "Spanish"

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_transcript_prompter")
    @patch("podcast_creator.nodes.create_validated_transcript_parser")
    def test_transcript_passes_none_when_no_language(
        self, mock_parser_factory, mock_prompter, mock_factory
    ):
        """Test that language is None when not set in state for transcript"""
        mock_lc = MagicMock()
        mock_lc.ainvoke = AsyncMock(
            return_value=MagicMock(content='{"transcript": []}')
        )
        mock_model = MagicMock()
        mock_model.to_langchain.return_value = mock_lc
        mock_factory.create_language.return_value = mock_model

        mock_prompter.return_value.render.return_value = "prompt"
        mock_parser = MagicMock()
        mock_parser.invoke.return_value = MagicMock(transcript=[])
        mock_parser_factory.return_value = mock_parser

        outline = MagicMock()
        outline.segments = []
        speaker_profile = MagicMock()
        speaker_profile.get_speaker_names.return_value = ["Alice", "Bob"]

        state = {
            "briefing": "test",
            "content": "content",
            "outline": outline,
            "speaker_profile": speaker_profile,
        }
        config = {"configurable": {}}

        asyncio.run(generate_transcript_node(state, config))

        # No segments so render is not called; just verify no error


class TestTtsConfigPassthrough:
    """Tests for TTS config passthrough in generate_single_audio_clip"""

    @patch("podcast_creator.nodes.AIFactory")
    def test_tts_config_extracts_api_key_and_base_url(self, mock_factory):
        """Test that api_key and base_url are extracted from tts_config"""
        mock_tts = MagicMock()
        mock_tts.agenerate_speech = AsyncMock()
        mock_factory.create_text_to_speech.return_value = mock_tts

        dialogue = MagicMock()
        dialogue.speaker = "Alice"
        dialogue.dialogue = "Hello world"

        dialogue_info = {
            "dialogue": dialogue,
            "index": 0,
            "output_dir": Path("/tmp/test_output"),
            "tts_provider": "elevenlabs",
            "tts_model": "eleven_multilingual_v2",
            "voices": {"Alice": "voice_alice"},
            "tts_config": {
                "api_key": "sk-custom",
                "base_url": "https://custom.api.com",
                "voice_settings": {"stability": 0.8},
            },
        }

        with patch("pathlib.Path.mkdir"):
            asyncio.run(generate_single_audio_clip(dialogue_info))

        mock_factory.create_text_to_speech.assert_called_once_with(
            "elevenlabs",
            "eleven_multilingual_v2",
            api_key="sk-custom",
            base_url="https://custom.api.com",
            voice_settings={"stability": 0.8},
        )

    @patch("podcast_creator.nodes.AIFactory")
    def test_tts_config_empty_passes_none_for_named_params(self, mock_factory):
        """Test that empty tts_config passes None for api_key and base_url"""
        mock_tts = MagicMock()
        mock_tts.agenerate_speech = AsyncMock()
        mock_factory.create_text_to_speech.return_value = mock_tts

        dialogue = MagicMock()
        dialogue.speaker = "Alice"
        dialogue.dialogue = "Hello"

        dialogue_info = {
            "dialogue": dialogue,
            "index": 0,
            "output_dir": Path("/tmp/test_output"),
            "tts_provider": "openai",
            "tts_model": "tts-1",
            "voices": {"Alice": "shimmer"},
            "tts_config": {},
        }

        with patch("pathlib.Path.mkdir"):
            asyncio.run(generate_single_audio_clip(dialogue_info))

        mock_factory.create_text_to_speech.assert_called_once_with(
            "openai", "tts-1", api_key=None, base_url=None
        )

    @patch("podcast_creator.nodes.AIFactory")
    def test_tts_config_missing_defaults_to_empty(self, mock_factory):
        """Test that missing tts_config key defaults to empty dict behavior"""
        mock_tts = MagicMock()
        mock_tts.agenerate_speech = AsyncMock()
        mock_factory.create_text_to_speech.return_value = mock_tts

        dialogue = MagicMock()
        dialogue.speaker = "Alice"
        dialogue.dialogue = "Hello"

        dialogue_info = {
            "dialogue": dialogue,
            "index": 0,
            "output_dir": Path("/tmp/test_output"),
            "tts_provider": "openai",
            "tts_model": "tts-1",
            "voices": {"Alice": "shimmer"},
        }

        with patch("pathlib.Path.mkdir"):
            asyncio.run(generate_single_audio_clip(dialogue_info))

        mock_factory.create_text_to_speech.assert_called_once_with(
            "openai", "tts-1", api_key=None, base_url=None
        )

    @patch("podcast_creator.nodes.AIFactory")
    def test_tts_config_does_not_mutate_original(self, mock_factory):
        """Test that extracting api_key/base_url doesn't mutate the original dict"""
        mock_tts = MagicMock()
        mock_tts.agenerate_speech = AsyncMock()
        mock_factory.create_text_to_speech.return_value = mock_tts

        dialogue = MagicMock()
        dialogue.speaker = "Alice"
        dialogue.dialogue = "Hello"

        original_config = {"api_key": "sk-test", "timeout": 120.0}
        dialogue_info = {
            "dialogue": dialogue,
            "index": 0,
            "output_dir": Path("/tmp/test_output"),
            "tts_provider": "openai",
            "tts_model": "tts-1",
            "voices": {"Alice": "shimmer"},
            "tts_config": original_config,
        }

        with patch("pathlib.Path.mkdir"):
            asyncio.run(generate_single_audio_clip(dialogue_info))

        # Original dict should not be mutated
        assert "api_key" in original_config


class TestPerSpeakerTtsOverride:
    """Tests for per-speaker TTS override resolution in generate_all_audio_node"""

    def _make_state(self, speakers, transcript_speakers):
        """Helper to build a minimal state for generate_all_audio_node."""
        from podcast_creator.speakers import Speaker, SpeakerProfile

        speaker_objs = []
        for s in speakers:
            speaker_objs.append(Speaker(**s))

        profile = SpeakerProfile(
            tts_provider="openai",
            tts_model="tts-1",
            speakers=speaker_objs,
            tts_config={"api_key": "sk-profile", "stability": 0.5},
        )

        transcript = []
        for name in transcript_speakers:
            d = MagicMock()
            d.speaker = name
            d.dialogue = f"Hello from {name}"
            transcript.append(d)

        return {
            "transcript": transcript,
            "output_dir": Path("/tmp/test_output"),
            "speaker_profile": profile,
        }

    @patch("podcast_creator.nodes.generate_single_audio_clip", new_callable=AsyncMock)
    @patch("podcast_creator.nodes.asyncio.sleep", new_callable=AsyncMock)
    def test_speaker_tts_provider_override(self, mock_sleep, mock_gen_clip):
        """Speaker with tts_provider override uses speaker's provider"""
        mock_gen_clip.return_value = Path("/tmp/clip.mp3")

        state = self._make_state(
            speakers=[
                {
                    "name": "Alice",
                    "voice_id": "v1",
                    "backstory": "b",
                    "personality": "p",
                    "tts_provider": "elevenlabs",
                },
                {
                    "name": "Bob",
                    "voice_id": "v2",
                    "backstory": "b",
                    "personality": "p",
                },
            ],
            transcript_speakers=["Alice", "Bob"],
        )

        from podcast_creator.nodes import generate_all_audio_node

        asyncio.run(generate_all_audio_node(state, {"configurable": {}}))

        calls = mock_gen_clip.call_args_list
        alice_info = calls[0][0][0]
        bob_info = calls[1][0][0]

        assert alice_info["tts_provider"] == "elevenlabs"
        assert bob_info["tts_provider"] == "openai"

    @patch("podcast_creator.nodes.generate_single_audio_clip", new_callable=AsyncMock)
    @patch("podcast_creator.nodes.asyncio.sleep", new_callable=AsyncMock)
    def test_speaker_tts_model_override(self, mock_sleep, mock_gen_clip):
        """Speaker with tts_model override uses speaker's model"""
        mock_gen_clip.return_value = Path("/tmp/clip.mp3")

        state = self._make_state(
            speakers=[
                {
                    "name": "Alice",
                    "voice_id": "v1",
                    "backstory": "b",
                    "personality": "p",
                    "tts_model": "eleven_multilingual_v2",
                },
                {
                    "name": "Bob",
                    "voice_id": "v2",
                    "backstory": "b",
                    "personality": "p",
                },
            ],
            transcript_speakers=["Alice", "Bob"],
        )

        from podcast_creator.nodes import generate_all_audio_node

        asyncio.run(generate_all_audio_node(state, {"configurable": {}}))

        calls = mock_gen_clip.call_args_list
        alice_info = calls[0][0][0]
        bob_info = calls[1][0][0]

        assert alice_info["tts_model"] == "eleven_multilingual_v2"
        assert bob_info["tts_model"] == "tts-1"

    @patch("podcast_creator.nodes.generate_single_audio_clip", new_callable=AsyncMock)
    @patch("podcast_creator.nodes.asyncio.sleep", new_callable=AsyncMock)
    def test_speaker_tts_config_override_replaces_profile(self, mock_sleep, mock_gen_clip):
        """Speaker with tts_config replaces profile config entirely (no merge)"""
        mock_gen_clip.return_value = Path("/tmp/clip.mp3")

        state = self._make_state(
            speakers=[
                {
                    "name": "Alice",
                    "voice_id": "v1",
                    "backstory": "b",
                    "personality": "p",
                    "tts_config": {"api_key": "sk-alice", "speed": 1.2},
                },
                {
                    "name": "Bob",
                    "voice_id": "v2",
                    "backstory": "b",
                    "personality": "p",
                },
            ],
            transcript_speakers=["Alice", "Bob"],
        )

        from podcast_creator.nodes import generate_all_audio_node

        asyncio.run(generate_all_audio_node(state, {"configurable": {}}))

        calls = mock_gen_clip.call_args_list
        alice_info = calls[0][0][0]
        bob_info = calls[1][0][0]

        # Alice gets her own config (no profile keys merged in)
        assert alice_info["tts_config"] == {"api_key": "sk-alice", "speed": 1.2}
        # Bob falls back to profile config
        assert bob_info["tts_config"] == {"api_key": "sk-profile", "stability": 0.5}

    @patch("podcast_creator.nodes.generate_single_audio_clip", new_callable=AsyncMock)
    @patch("podcast_creator.nodes.asyncio.sleep", new_callable=AsyncMock)
    def test_speaker_empty_tts_config_does_not_fallthrough(self, mock_sleep, mock_gen_clip):
        """Speaker with tts_config={} does NOT fall through to profile config"""
        mock_gen_clip.return_value = Path("/tmp/clip.mp3")

        state = self._make_state(
            speakers=[
                {
                    "name": "Alice",
                    "voice_id": "v1",
                    "backstory": "b",
                    "personality": "p",
                    "tts_config": {},
                },
                {
                    "name": "Bob",
                    "voice_id": "v2",
                    "backstory": "b",
                    "personality": "p",
                },
            ],
            transcript_speakers=["Alice"],
        )

        from podcast_creator.nodes import generate_all_audio_node

        asyncio.run(generate_all_audio_node(state, {"configurable": {}}))

        calls = mock_gen_clip.call_args_list
        alice_info = calls[0][0][0]

        # Empty dict is respected, not replaced by profile config
        assert alice_info["tts_config"] == {}

    @patch("podcast_creator.nodes.generate_single_audio_clip", new_callable=AsyncMock)
    @patch("podcast_creator.nodes.asyncio.sleep", new_callable=AsyncMock)
    def test_speaker_without_overrides_uses_profile(self, mock_sleep, mock_gen_clip):
        """Speaker without any TTS overrides falls back to profile-level values"""
        mock_gen_clip.return_value = Path("/tmp/clip.mp3")

        state = self._make_state(
            speakers=[
                {
                    "name": "Alice",
                    "voice_id": "v1",
                    "backstory": "b",
                    "personality": "p",
                },
            ],
            transcript_speakers=["Alice"],
        )

        from podcast_creator.nodes import generate_all_audio_node

        asyncio.run(generate_all_audio_node(state, {"configurable": {}}))

        calls = mock_gen_clip.call_args_list
        alice_info = calls[0][0][0]

        assert alice_info["tts_provider"] == "openai"
        assert alice_info["tts_model"] == "tts-1"
        assert alice_info["tts_config"] == {"api_key": "sk-profile", "stability": 0.5}


class TestTtsRetry:
    """Tests for retry behavior on TTS calls via generate_all_audio_node"""

    def _make_state(self, transcript_speakers):
        """Helper to build a minimal state for generate_all_audio_node."""
        from podcast_creator.speakers import Speaker, SpeakerProfile

        speaker_objs = [
            Speaker(name=name, voice_id=f"v_{name}", backstory="b", personality="p")
            for name in transcript_speakers
        ]

        profile = SpeakerProfile(
            tts_provider="openai",
            tts_model="tts-1",
            speakers=speaker_objs,
        )

        transcript = []
        for name in transcript_speakers:
            d = MagicMock()
            d.speaker = name
            d.dialogue = f"Hello from {name}"
            transcript.append(d)

        return {
            "transcript": transcript,
            "output_dir": Path("/tmp/test_output"),
            "speaker_profile": profile,
        }

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.asyncio.sleep", new_callable=AsyncMock)
    def test_retries_on_transient_tts_error(self, mock_sleep, mock_factory):
        """generate_all_audio_node retries TTS calls on transient errors"""
        mock_tts = MagicMock()
        # Fail twice, then succeed on third call
        mock_tts.agenerate_speech = AsyncMock(
            side_effect=[
                RuntimeError("connection reset"),
                RuntimeError("timeout"),
                None,
            ]
        )
        mock_factory.create_text_to_speech.return_value = mock_tts

        state = self._make_state(["Alice"])
        config = {"configurable": {}}

        from podcast_creator.nodes import generate_all_audio_node

        with patch("pathlib.Path.mkdir"):
            asyncio.run(generate_all_audio_node(state, config))

        assert mock_tts.agenerate_speech.call_count == 3

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.asyncio.sleep", new_callable=AsyncMock)
    def test_no_retry_on_value_error(self, mock_sleep, mock_factory):
        """generate_all_audio_node does not retry ValueError from TTS"""
        mock_tts = MagicMock()
        mock_tts.agenerate_speech = AsyncMock(
            side_effect=ValueError("invalid voice")
        )
        mock_factory.create_text_to_speech.return_value = mock_tts

        state = self._make_state(["Alice"])
        config = {"configurable": {}}

        import pytest

        from podcast_creator.nodes import generate_all_audio_node

        with patch("pathlib.Path.mkdir"):
            with pytest.raises(ValueError, match="invalid voice"):
                asyncio.run(generate_all_audio_node(state, config))

        assert mock_tts.agenerate_speech.call_count == 1

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.asyncio.sleep", new_callable=AsyncMock)
    def test_respects_configurable_retry_settings(self, mock_sleep, mock_factory):
        """Retry config from configurable dict is respected for TTS"""
        mock_tts = MagicMock()
        # Always fails — with max_attempts=2 we expect exactly 2 calls
        mock_tts.agenerate_speech = AsyncMock(
            side_effect=RuntimeError("always fails")
        )
        mock_factory.create_text_to_speech.return_value = mock_tts

        state = self._make_state(["Alice"])
        config = {"configurable": {"retry_max_attempts": 2}}

        import pytest

        from podcast_creator.nodes import generate_all_audio_node

        with patch("pathlib.Path.mkdir"):
            with pytest.raises(RuntimeError, match="always fails"):
                asyncio.run(generate_all_audio_node(state, config))

        assert mock_tts.agenerate_speech.call_count == 2


class TestOptionsCheckedInTheSteps:
    """A run that starts at podcast_graph skips create_podcast(), so each step checks what it reads"""

    def _make_audio_state(self, clips):
        from podcast_creator.speakers import Speaker, SpeakerProfile

        profile = SpeakerProfile(
            tts_provider="openai",
            tts_model="tts-1",
            speakers=[
                Speaker(name="Alice", voice_id="v1", backstory="b", personality="p")
            ],
        )

        transcript = []
        for _ in range(clips):
            d = MagicMock()
            d.speaker = "Alice"
            d.dialogue = "Hello"
            transcript.append(d)

        return {
            "transcript": transcript,
            "output_dir": Path("/tmp/test_output"),
            "speaker_profile": profile,
        }

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_outline_prompter")
    @patch("podcast_creator.nodes.outline_parser")
    def test_outline_rejects_invalid_num_segments(
        self, mock_parser, mock_prompter, mock_factory
    ):
        """A number of segments outside 1 to 20 raises before the model is created"""
        import pytest

        _setup_language_mocks(mock_factory, mock_prompter, mock_parser)

        for value in (0, -1, 21, 1.5, "abc"):
            state = {
                "briefing": "test",
                "num_segments": value,
                "content": "content",
                "speaker_profile": MagicMock(speakers=[]),
            }

            with pytest.raises(ValueError, match="num_segments"):
                asyncio.run(generate_outline_node(state, {"configurable": {}}))

        mock_factory.create_language.assert_not_called()

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_outline_prompter")
    @patch("podcast_creator.nodes.outline_parser")
    def test_outline_accepts_the_limits_of_num_segments(
        self, mock_parser, mock_prompter, mock_factory
    ):
        """1 and 20 segments reach the prompt, and a numeric text as an integer"""
        _setup_language_mocks(mock_factory, mock_prompter, mock_parser)

        for value, expected in ((1, 1), (20, 20), ("3", 3)):
            state = {
                "briefing": "test",
                "num_segments": value,
                "content": "content",
                "speaker_profile": MagicMock(speakers=[]),
            }

            asyncio.run(generate_outline_node(state, {"configurable": {}}))

            render_data = mock_prompter.return_value.render.call_args[0][0]
            assert render_data["num_segments"] == expected

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_outline_prompter")
    @patch("podcast_creator.nodes.outline_parser")
    def test_outline_uses_the_default_without_num_segments(
        self, mock_parser, mock_prompter, mock_factory
    ):
        """None, or no key at all, means "not given": the prompt gets the default of 3"""
        _setup_language_mocks(mock_factory, mock_prompter, mock_parser)

        for num_segments in ({"num_segments": None}, {}):
            state = {
                "briefing": "test",
                "content": "content",
                "speaker_profile": MagicMock(speakers=[]),
                **num_segments,
            }

            asyncio.run(generate_outline_node(state, {"configurable": {}}))

            render_data = mock_prompter.return_value.render.call_args[0][0]
            assert render_data["num_segments"] == 3

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_outline_prompter")
    @patch("podcast_creator.nodes.outline_parser")
    def test_outline_rejects_invalid_retry_settings_before_the_model(
        self, mock_parser, mock_prompter, mock_factory
    ):
        """The retry settings are checked before the model is created, not only before it is called"""
        import os

        import pytest

        _setup_language_mocks(mock_factory, mock_prompter, mock_parser)

        state = {
            "briefing": "test",
            "num_segments": 3,
            "content": "content",
            "speaker_profile": MagicMock(speakers=[]),
        }

        for option, value in (
            ("retry_max_attempts", 0),
            ("retry_wait_multiplier", -1),
            ("retry_wait_max", "abc"),
        ):
            with pytest.raises(ValueError, match=option):
                asyncio.run(generate_outline_node(state, {"configurable": {option: value}}))

        with patch.dict(os.environ, {"PODCAST_RETRY_MAX_ATTEMPTS": "0"}):
            with pytest.raises(ValueError, match="PODCAST_RETRY_MAX_ATTEMPTS"):
                asyncio.run(generate_outline_node(state, {"configurable": {}}))

        mock_factory.create_language.assert_not_called()

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_outline_prompter")
    @patch("podcast_creator.nodes.outline_parser")
    def test_outline_rejects_invalid_batch_size(
        self, mock_parser, mock_prompter, mock_factory
    ):
        """The first step rejects a TTS_BATCH_SIZE that the audio step would reject after the paid calls"""
        import os

        import pytest

        _setup_language_mocks(mock_factory, mock_prompter, mock_parser)

        state = {
            "briefing": "test",
            "num_segments": 3,
            "content": "content",
            "speaker_profile": MagicMock(speakers=[]),
        }

        for value in ("0", "-2", "abc", "", "1.5"):
            with patch.dict(os.environ, {"TTS_BATCH_SIZE": value}):
                with pytest.raises(ValueError, match="TTS_BATCH_SIZE"):
                    asyncio.run(generate_outline_node(state, {"configurable": {}}))

        mock_factory.create_language.assert_not_called()

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_outline_prompter")
    @patch("podcast_creator.nodes.outline_parser")
    def test_outline_rejects_invalid_audio_gap(
        self, mock_parser, mock_prompter, mock_factory
    ):
        """The first step rejects an audio_gap_ms that the last step would reject after the paid calls"""
        import pytest

        _setup_language_mocks(mock_factory, mock_prompter, mock_parser)

        state = {
            "briefing": "test",
            "num_segments": 3,
            "content": "content",
            "speaker_profile": MagicMock(speakers=[]),
        }

        for value in (-1, 1.5, True, "400"):
            config = {"configurable": {"audio_gap_ms": value}}
            with pytest.raises(ValueError, match="audio_gap_ms"):
                asyncio.run(generate_outline_node(state, config))

        mock_factory.create_language.assert_not_called()

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.get_outline_prompter")
    @patch("podcast_creator.nodes.outline_parser")
    def test_outline_accepts_valid_settings_of_later_steps(
        self, mock_parser, mock_prompter, mock_factory
    ):
        """A pause of 0, no pause at all and a batch size of 1 do not stop the first step"""
        import os

        _setup_language_mocks(mock_factory, mock_prompter, mock_parser)

        state = {
            "briefing": "test",
            "num_segments": 3,
            "content": "content",
            "speaker_profile": MagicMock(speakers=[]),
        }

        with patch.dict(os.environ, {"TTS_BATCH_SIZE": "1"}):
            for configurable in ({"audio_gap_ms": 0}, {"audio_gap_ms": None}, {}):
                result = asyncio.run(
                    generate_outline_node(state, {"configurable": configurable})
                )
                assert "outline" in result

        assert mock_factory.create_language.call_count == 3

    @patch("podcast_creator.nodes.generate_single_audio_clip", new_callable=AsyncMock)
    @patch("podcast_creator.nodes.asyncio.sleep", new_callable=AsyncMock)
    def test_audio_rejects_invalid_batch_size(self, mock_sleep, mock_gen_clip):
        """A TTS_BATCH_SIZE that is not an integer of at least 1 raises before the first clip"""
        import os

        import pytest

        from podcast_creator.nodes import generate_all_audio_node

        for value in ("0", "-2", "abc", "", "1.5"):
            with patch.dict(os.environ, {"TTS_BATCH_SIZE": value}):
                with pytest.raises(ValueError, match="TTS_BATCH_SIZE"):
                    asyncio.run(
                        generate_all_audio_node(
                            self._make_audio_state(3), {"configurable": {}}
                        )
                    )

        mock_gen_clip.assert_not_called()

    @patch("podcast_creator.nodes.generate_single_audio_clip", new_callable=AsyncMock)
    @patch("podcast_creator.nodes.asyncio.sleep", new_callable=AsyncMock)
    def test_audio_uses_the_batch_size(self, mock_sleep, mock_gen_clip):
        """3 clips in batches of 2 are two batches, with one pause between them"""
        import os

        from podcast_creator.nodes import generate_all_audio_node

        mock_gen_clip.return_value = Path("/tmp/clip.mp3")

        with patch.dict(os.environ, {"TTS_BATCH_SIZE": "2"}):
            result = asyncio.run(
                generate_all_audio_node(self._make_audio_state(3), {"configurable": {}})
            )

        assert len(result["audio_clips"]) == 3
        assert mock_sleep.await_count == 1

    @patch("podcast_creator.nodes.AIFactory")
    @patch("podcast_creator.nodes.asyncio.sleep", new_callable=AsyncMock)
    def test_audio_uses_a_zero_wait_between_attempts(self, mock_sleep, mock_factory):
        """retry_wait_multiplier=0 in configurable is used, not replaced by the default"""
        from podcast_creator.nodes import generate_all_audio_node

        mock_tts = MagicMock()
        mock_tts.agenerate_speech = AsyncMock(
            side_effect=[RuntimeError("connection reset"), RuntimeError("timeout"), None]
        )
        mock_factory.create_text_to_speech.return_value = mock_tts

        config = {"configurable": {"retry_wait_multiplier": 0}}

        with patch("pathlib.Path.mkdir"):
            asyncio.run(generate_all_audio_node(self._make_audio_state(1), config))

        assert mock_tts.agenerate_speech.call_count == 3
        assert [call.args[0] for call in mock_sleep.await_args_list] == [0, 0]

    @patch("podcast_creator.nodes.generate_single_audio_clip", new_callable=AsyncMock)
    @patch("podcast_creator.nodes.asyncio.sleep", new_callable=AsyncMock)
    def test_audio_rejects_invalid_retry_settings(self, mock_sleep, mock_gen_clip):
        """Zero attempts in configurable raise before the first clip, and are not replaced"""
        import pytest

        from podcast_creator.nodes import generate_all_audio_node

        config = {"configurable": {"retry_max_attempts": 0}}

        with pytest.raises(ValueError, match="retry_max_attempts"):
            asyncio.run(generate_all_audio_node(self._make_audio_state(1), config))

        mock_gen_clip.assert_not_called()


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
