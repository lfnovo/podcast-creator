# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed
- An explicit `0` is no longer replaced by the default in `num_segments`, `retry_max_attempts` and `retry_wait_multiplier` of `create_podcast()`, nor in the `PODCAST_RETRY_*` variables. A wait of `0` now means no wait, and a value that makes no sense (segments outside 1 to 20, fewer than 1 attempt, a negative wait, an invalid `TTS_BATCH_SIZE`) raises a `ValueError` that names the argument or the variable, before any provider is called (#61)
- A run that starts at `podcast_graph` gets the same checks in its first step, before a model is created, and a state without `num_segments` gets the default of 3. An invalid `TTS_BATCH_SIZE` was noticed only after the outline and the transcript were generated, and an invalid `audio_gap_ms` only after the voices too (#61)
- An empty answer from the outline or transcript model raises Esperanto's `EmptyCompletionError`, which names the step, the model, the finish reason and, when the model refused, its refusal, instead of `Invalid json output:`. When the model used all its output tokens, the error suggests raising `max_tokens` and the call is not repeated; otherwise it is (#53)
- An answer that the schema rejects, such as invalid JSON or an unknown speaker, is retried up to the configured number of attempts. It was raised at the first one (#57)
- The bundled speaker profiles `ai_researchers`, `business_analysts` and `solo_expert` use OpenAI's `gpt-realtime-2.1-mini` with new voices. ElevenLabs retires its default voices on December 31, 2026, one of the voices was already removed, and `gpt-4o-mini-tts` shuts down on January 6, 2027. These profiles now need `OPENAI_API_KEY` for the voices. A project that ran `podcast-creator init` keeps its old `speakers_config.json`: copy the three profiles from the new one, or change `tts_provider`, `tts_model` and each `voice_id` (#63)
- The bundled `diverse_panel` profile gives Carlos Rodriguez an ElevenLabs voice that exists, "Kev The AI Guy" (`MFQGEe2ymh0aT8EPb20x`). His previous voice was removed, so an episode with this profile failed at the audio step, after the outline and the transcript. A project that ran `podcast-creator init` keeps the old `voice_id` in its `speakers_config.json` and has to change it (#63)
- The web interface suggests `gpt-realtime-2.1-mini` for OpenAI, instead of `tts-1`, and lists the voices it accepts. `nova`, `fable` and `onyx` are not among them. The model now changes with the provider in the speaker forms, where it kept the one of the previous provider (#63)
- The default outline model is OpenAI's `gpt-6-luna`, in `create_podcast()`, `podcast_graph` (there for the transcript too), the bundled episode profiles, the examples and the web interface. OpenAI [shuts down](https://developers.openai.com/api/docs/deprecations) `gpt-4o` and `gpt-4o-mini` on January 14, 2027, and a run that uses them fails from then on. A project that ran `podcast-creator init` keeps its old `episodes_config.json`: change each `outline_model` and `transcript_model` that names one of them. `gpt-6-luna` reasons before it answers, and `temperature` and `top_p` have no effect on it (#72)
- The default models of the web interface for other providers are current ones too: `gemini-3.5-flash-lite` and `gemini-3.8-flash` for Gemini, `deepseek-flash` for DeepSeek, `grok-4.7` for xAI, and `gpt-6-luna` for Azure, where the name has to be the one of your deployment. The two episode profiles it writes in a folder without `episodes_config.json` now use OpenAI for the outline and the transcript. They named no provider before, so their OpenAI transcript model was sent to Anthropic and failed. Profiles that you saved keep their models (#72)

### Changed
- Minimum Esperanto version raised to `esperanto[mp3]>=2.29.0`, which adds OpenAI's Realtime speech. With Gemini or Vertex AI, upgrade `langchain-google-genai` to 4.3.0 or newer: older versions fail with a 404 (#63)
- **Breaking on Alpine (musl) Linux and 32-bit ARM:** the package no longer installs there. The `mp3` extra of Esperanto needs `lameenc`, which publishes no source package and no build for those systems. Use an image based on glibc, such as `python:3.12-slim` (#63)
- An episode can have up to 20 segments, in the profile, in the argument and in the web interface. The limit was 10 (#61)
- **Breaking for callers that asked for more than 20 segments:** `num_segments` above 20 is rejected in `create_podcast()` and `podcast_graph`, instead of going to the prompt. So is a fraction such as `2.5`, as in the episode profile (#61)

## [0.13.1] - 2026-10-04

### Fixed
- Outline and transcript generation fall back to generic JSON mode when an endpoint rejects `json_schema` structured output (e.g. OpenAI-compatible servers that only accept `json_object`), instead of failing every podcast since 0.13.0. The fallback retries the rejected call once, logs a warning, and keeps JSON mode for that model for the rest of the run; other 4xx errors are still raised, and an explicit `structured` in `outline_config` / `transcript_config` is never overridden (#51)

## [0.13.0] - 2026-10-04

### Added
- Configurable silence between dialogue turns in the combined audio: `audio_gap_ms` on episode profiles and `create_podcast()` (default 400 ms, `0` disables) (#37)

### Fixed
- Streamlit UI URL and file extraction works with content-core 2.x, whose `extract_content()` takes keyword arguments
- Combining audio no longer truncates speech when TTS-generated MP3 clips declare an inaccurate duration in their headers; clips are now decoded to their real end (#41, #42)
- Combining audio now uses a single ffmpeg process regardless of the number of clips, fixing `[Errno 11] Resource temporarily unavailable` on long episodes in hosts with process limits (#42)
- `combine_audio_files` raises `ValueError` / `RuntimeError` on failure instead of returning an `"ERROR: ..."` string, so `create_podcast()` no longer reports a failed episode as a file path (#44)

### Changed
- Outline and transcript generation request schema-driven structured output (`json_schema` with the `Outline` / validated transcript schemas) instead of generic JSON, so providers return the expected shape and Anthropic no longer warns about prompt-guided JSON (#38). Models without JSON-schema support can fall back with `outline_config` / `transcript_config` = `{"structured": {"type": "json"}}`
- Minimum dependency versions raised to `esperanto>=2.28.0` and `content-core>=2.2.0`
- Default transcript model changed from `claude-3-5-sonnet-latest` to `claude-sonnet-5-5` in `create_podcast()`, `EpisodeProfile` and all bundled episode profiles: Anthropic has retired the Claude 3 family, so the previous default failed on every request
- Streamlit UI default models updated for retired ones (Anthropic → `claude-sonnet-5-5`, Gemini → `gemini-2.5-flash` / `gemini-2.5-pro`, Groq → `openai/gpt-oss-120b`)
- Audio combining uses ffmpeg's concat filter (via the ffmpeg binary bundled with `imageio-ffmpeg`) instead of MoviePy; clips with different sample rates or channel layouts are normalized to the first clip's format
- `moviepy` is no longer a direct dependency; `imageio-ffmpeg` is
- Default `max_tokens` raised from 3000 to 8192 for outline generation and from 5000 to 8192 for transcript generation, avoiding truncated outlines and malformed transcript JSON with dense content (#34). Override via `outline_config` / `transcript_config`
- The combined episode now has a 400 ms pause between turns by default; pass `audio_gap_ms=0` for the previous back-to-back output
- **Breaking for callers of `combine_audio_files`:** code that checked `combined_audio_path` for an `"ERROR:"` prefix must catch exceptions instead

## [0.12.0] - 2026-02-18

### Added
- `language` parameter for multilingual podcast generation — accepts ISO 639-1 (`pt`) or BCP 47 (`pt-BR`) codes to instruct LLMs to generate outlines and transcripts in the specified language
- New `resolve_language_name()` utility for resolving language codes to full names via `pycountry`
- `language` field on `EpisodeProfile` for per-profile language defaults

## [0.11.2] - 2026-02-17

### Fixed
- Retry now covers both LLM call and JSON parsing — previously only the `ainvoke()` call was retried, so invalid JSON responses from the LLM were not retried

## [0.11.1] - 2026-02-17

### Fixed
- HTTP 4xx client errors (e.g. 404 model not found, 401 auth failure) are no longer retried — only transient errors and 429 rate-limit are retried
- Increased default retry backoff multiplier from 2s to 5s for more reasonable wait times

## [0.11.0] - 2026-02-17

### Added
- Automatic retry with exponential backoff for transient failures in LLM and TTS API calls using tenacity
- New `retry.py` module with configurable retry logic (max attempts, backoff multiplier, max wait)
- Non-retryable exceptions (ValueError, TypeError, etc.) are raised immediately without retry
- Environment variable configuration: `PODCAST_RETRY_MAX_ATTEMPTS`, `PODCAST_RETRY_WAIT_MULTIPLIER`, `PODCAST_RETRY_WAIT_MAX`
- Programmatic retry configuration via `retry_max_attempts` and `retry_wait_multiplier` parameters in `create_podcast()`

## [0.10.0] - 2026-02-17

### Added
- Per-speaker TTS provider, model, and config overrides — individual speakers can now use different TTS services within the same podcast (e.g., one speaker on ElevenLabs and another on OpenAI TTS)

## [0.9.4] - 2026-02-17

### Fixed
- Default `Segment.size` to "medium" when LLM omits the field, preventing Pydantic validation errors during outline generation (e.g. with Gemini models)

## [0.9.3] - 2026-02-17

### Fixed
- Handle unclosed `<think>` tags from models (e.g. DeepSeek) that omit the closing `</think>` tag, which caused JSON parsing failures in transcript and outline generation

## [0.9.2] - 2026-02-16

### Fixed
- Fix `configure()` call in Streamlit UI using incorrect keyword argument syntax
- Update Streamlit optional dependency version constraint

## [0.9.1] - 2026-02-16

### Fixed
- Handle structured content format from LLM providers (Google Gemini, DeepSeek) that return `AIMessage.content` as a list instead of a string (#19)

## [0.9.0] - 2026-01-29

### Changed
- **BREAKING**: Simplified proxy configuration to use standard environment variables only
- Removed custom `proxy` parameter from `create_podcast()` function
- Removed `PODCAST_CREATOR_PROXY` environment variable support
- Removed `get_proxy()` utility function
- Proxy support now relies entirely on standard `HTTP_PROXY`, `HTTPS_PROXY`, and `NO_PROXY` environment variables
- Underlying libraries (esperanto, content-core) handle proxy configuration automatically

### Removed
- `podcast_creator.utils` module (proxy utilities)

## [0.8.0] - 2026-01-26

### Added
- HTTP/HTTPS proxy support for all network requests
- New `proxy` parameter in `create_podcast()` function for runtime proxy configuration
- Environment variable support: `PODCAST_CREATOR_PROXY` with fallback to `HTTP_PROXY`/`HTTPS_PROXY`
- Proxy configuration propagates to all AI provider calls (LLM, TTS) via esperanto
- Proxy configuration propagates to content extraction via content-core
- New `get_proxy()` utility function in `podcast_creator.utils`
- Proxy logging with credential redaction for security
- Unit tests for proxy resolution logic
- Documentation for proxy configuration in README

### Fixed
- Fixed duplicate return statement in `combine_audio_node`
- Added missing type annotation for `transcript` variable in nodes.py

## [0.7.3] - 2025-01-15

### Fixed
- Remove duplicate resources inclusion in wheel build (#13)

## [0.7.2] - 2025-01-14

### Changed
- Dependency updates

## [0.7.1] - 2025-01-13

### Fixed
- Pass transcript through to prompts to create better scripts

## [0.7.0] - 2025-01-10

### Added
- Make TTS batch size configurable via `TTS_BATCH_SIZE` environment variable
- Comprehensive contribution documentation (#11)
- Interactive file overwrite confirmation in CLI init command (#4)

## [0.5.0] - 2025-01-05

### Fixed
- Content input parameter now accepts string or array of strings

## [0.4.1] - 2025-01-03

### Changed
- Reduced request dependency requirements

## [0.4.0] - 2025-01-02

### Added
- Make Streamlit an optional dependency for better library experience
- Core library can now be used without installing Streamlit UI dependencies

## [0.3.1] - 2024-12-28

### Fixed
- Make segments less apparent in output
- Documentation improvements

## [0.3.0] - 2024-12-25

### Added
- Initial public release
- LangGraph-based podcast generation workflow
- Support for multiple AI providers via esperanto
- Streamlit web interface
- CLI with init command
- Episode profiles for quick configuration
- Speaker configuration system
