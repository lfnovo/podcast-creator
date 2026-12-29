"""
Tests for the retry utilities module
"""
import os
from unittest.mock import patch

import pytest

from podcast_creator.retry import (
    DEFAULT_MAX_ATTEMPTS,
    DEFAULT_WAIT_MAX,
    DEFAULT_WAIT_MULTIPLIER,
    create_retry_decorator,
    get_retry_config,
)


class TestGetRetryConfig:
    """Tests for get_retry_config()"""

    def test_defaults_when_no_overrides(self):
        """Returns hardcoded defaults when no configurable or env vars."""
        cfg = get_retry_config()
        assert cfg == {
            "max_attempts": DEFAULT_MAX_ATTEMPTS,
            "wait_multiplier": DEFAULT_WAIT_MULTIPLIER,
            "wait_max": DEFAULT_WAIT_MAX,
        }

    def test_configurable_overrides(self):
        """Configurable dict values take precedence."""
        cfg = get_retry_config({"retry_max_attempts": 5, "retry_wait_multiplier": 10})
        assert cfg["max_attempts"] == 5
        assert cfg["wait_multiplier"] == 10
        assert cfg["wait_max"] == DEFAULT_WAIT_MAX

    def test_env_var_overrides(self):
        """Environment variables override defaults."""
        with patch.dict(os.environ, {"PODCAST_RETRY_MAX_ATTEMPTS": "7"}):
            cfg = get_retry_config()
        assert cfg["max_attempts"] == 7

    def test_configurable_takes_precedence_over_env(self):
        """Configurable dict wins over env vars."""
        with patch.dict(os.environ, {"PODCAST_RETRY_MAX_ATTEMPTS": "7"}):
            cfg = get_retry_config({"retry_max_attempts": 2})
        assert cfg["max_attempts"] == 2

    def test_none_configurable_treated_as_empty(self):
        """None configurable falls through to env/defaults."""
        cfg = get_retry_config(None)
        assert cfg["max_attempts"] == DEFAULT_MAX_ATTEMPTS


class TestExplicitRetryValues:
    """Only None means "not given": a 0 is used or rejected, never replaced."""

    def test_zero_wait_in_configurable_is_used(self):
        cfg = get_retry_config({"retry_wait_multiplier": 0, "retry_wait_max": 0})
        assert cfg == {
            "max_attempts": DEFAULT_MAX_ATTEMPTS,
            "wait_multiplier": 0,
            "wait_max": 0,
        }

    def test_zero_wait_in_env_is_used(self, monkeypatch):
        monkeypatch.setenv("PODCAST_RETRY_WAIT_MULTIPLIER", "0")
        monkeypatch.setenv("PODCAST_RETRY_WAIT_MAX", "0")
        cfg = get_retry_config()
        assert cfg == {
            "max_attempts": DEFAULT_MAX_ATTEMPTS,
            "wait_multiplier": 0,
            "wait_max": 0,
        }

    def test_zero_wait_in_configurable_wins_over_env(self, monkeypatch):
        monkeypatch.setenv("PODCAST_RETRY_WAIT_MULTIPLIER", "7")
        cfg = get_retry_config({"retry_wait_multiplier": 0})
        assert cfg["wait_multiplier"] == 0

    def test_none_in_configurable_takes_env_then_default(self, monkeypatch):
        monkeypatch.setenv("PODCAST_RETRY_MAX_ATTEMPTS", "7")
        cfg = get_retry_config(
            {"retry_max_attempts": None, "retry_wait_multiplier": None}
        )
        assert cfg == {
            "max_attempts": 7,
            "wait_multiplier": DEFAULT_WAIT_MULTIPLIER,
            "wait_max": DEFAULT_WAIT_MAX,
        }

    def test_numeric_text_and_fractions_are_converted(self):
        """These values worked before the limits were checked, and still do"""
        cfg = get_retry_config(
            {"retry_max_attempts": "5", "retry_wait_multiplier": 1.5, "retry_wait_max": "30"}
        )
        assert cfg == {"max_attempts": 5, "wait_multiplier": 1, "wait_max": 30}

    def test_one_attempt_is_valid(self, monkeypatch):
        assert get_retry_config({"retry_max_attempts": 1})["max_attempts"] == 1
        monkeypatch.setenv("PODCAST_RETRY_MAX_ATTEMPTS", "1")
        assert get_retry_config()["max_attempts"] == 1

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
            ("retry_wait_multiplier", ""),
            ("retry_wait_max", -1),
            ("retry_wait_max", float("nan")),
        ],
    )
    def test_invalid_configurable_value_names_the_option(self, option, value):
        with pytest.raises(ValueError, match=option):
            get_retry_config({option: value})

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
        ],
    )
    def test_invalid_env_value_names_the_variable(self, monkeypatch, variable, value):
        monkeypatch.setenv(variable, value)
        with pytest.raises(ValueError, match=variable):
            get_retry_config()

    def test_zero_wait_does_not_pause_between_attempts(self):
        """The decorator built from the settings waits 0 seconds, not the default."""
        call_count = 0

        @create_retry_decorator(**get_retry_config({"retry_wait_multiplier": 0}))
        def flaky():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise RuntimeError("transient failure")
            return "ok"

        with patch("time.sleep") as mock_sleep:
            assert flaky() == "ok"

        assert call_count == 3
        assert [call.args[0] for call in mock_sleep.call_args_list] == [0, 0]


class TestCreateRetryDecorator:
    """Tests for create_retry_decorator()"""

    def test_retries_on_runtime_error(self):
        """Retries transient errors up to max_attempts."""
        call_count = 0

        @create_retry_decorator(max_attempts=3, wait_multiplier=0, wait_max=0)
        def flaky():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise RuntimeError("transient failure")
            return "ok"

        result = flaky()
        assert result == "ok"
        assert call_count == 3

    def test_does_not_retry_value_error(self):
        """Non-retryable exceptions are raised immediately."""
        call_count = 0

        @create_retry_decorator(max_attempts=3, wait_multiplier=0, wait_max=0)
        def bad_input():
            nonlocal call_count
            call_count += 1
            raise ValueError("bad input")

        with pytest.raises(ValueError, match="bad input"):
            bad_input()
        assert call_count == 1

    def test_does_not_retry_type_error(self):
        """TypeError is not retried."""
        call_count = 0

        @create_retry_decorator(max_attempts=3, wait_multiplier=0, wait_max=0)
        def bad_type():
            nonlocal call_count
            call_count += 1
            raise TypeError("wrong type")

        with pytest.raises(TypeError):
            bad_type()
        assert call_count == 1

    def test_exhausts_retries_and_reraises(self):
        """After exhausting all attempts, the last exception is reraised."""
        call_count = 0

        @create_retry_decorator(max_attempts=2, wait_multiplier=0, wait_max=0)
        def always_fails():
            nonlocal call_count
            call_count += 1
            raise RuntimeError("still broken")

        with pytest.raises(RuntimeError, match="still broken"):
            always_fails()
        assert call_count == 2

    def test_does_not_retry_http_4xx_errors(self):
        """HTTP 4xx client errors (e.g. 404 NotFound) are not retried."""
        call_count = 0

        class NotFoundError(Exception):
            status_code = 404

        @create_retry_decorator(max_attempts=3, wait_multiplier=0, wait_max=0)
        def model_not_found():
            nonlocal call_count
            call_count += 1
            raise NotFoundError("model does not exist")

        with pytest.raises(NotFoundError):
            model_not_found()
        assert call_count == 1

    def test_does_not_retry_http_401(self):
        """HTTP 401 Unauthorized is not retried."""
        call_count = 0

        class AuthenticationError(Exception):
            status_code = 401

        @create_retry_decorator(max_attempts=3, wait_multiplier=0, wait_max=0)
        def bad_auth():
            nonlocal call_count
            call_count += 1
            raise AuthenticationError("invalid api key")

        with pytest.raises(AuthenticationError):
            bad_auth()
        assert call_count == 1

    def test_retries_http_429_rate_limit(self):
        """HTTP 429 rate-limit errors ARE retried."""
        call_count = 0

        class RateLimitError(Exception):
            status_code = 429

        @create_retry_decorator(max_attempts=3, wait_multiplier=0, wait_max=0)
        def rate_limited():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise RateLimitError("too many requests")
            return "ok"

        result = rate_limited()
        assert result == "ok"
        assert call_count == 3

    def test_retries_http_500_server_error(self):
        """HTTP 5xx server errors ARE retried."""
        call_count = 0

        class ServerError(Exception):
            status_code = 500

        @create_retry_decorator(max_attempts=3, wait_multiplier=0, wait_max=0)
        def server_down():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ServerError("internal server error")
            return "ok"

        result = server_down()
        assert result == "ok"
        assert call_count == 2
