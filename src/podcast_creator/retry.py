from typing import Any, Dict, Optional

from esperanto import EmptyCompletionError
from langchain_core.exceptions import OutputParserException
from loguru import logger
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)
from tenacity import RetryCallState

from .defaults import convert_int, int_from_env

DEFAULT_MAX_ATTEMPTS = 3
DEFAULT_WAIT_MULTIPLIER = 5
DEFAULT_WAIT_MAX = 30

# (key of the result, key in configurable, environment variable, default, smallest valid value).
# One attempt means no repetition, and a wait of 0 means no pause between attempts.
_RETRY_SETTINGS = (
    ("max_attempts", "retry_max_attempts", "PODCAST_RETRY_MAX_ATTEMPTS", DEFAULT_MAX_ATTEMPTS, 1),
    ("wait_multiplier", "retry_wait_multiplier", "PODCAST_RETRY_WAIT_MULTIPLIER", DEFAULT_WAIT_MULTIPLIER, 0),
    ("wait_max", "retry_wait_max", "PODCAST_RETRY_WAIT_MAX", DEFAULT_WAIT_MAX, 0),
)

NON_RETRYABLE_EXCEPTIONS = (
    ValueError,
    TypeError,
    KeyError,
    FileNotFoundError,
    AssertionError,
)

# How providers say, in lower case, that an answer stopped because it used all its tokens:
# OpenAI and the endpoints that follow it, Groq, Mistral and Ollama; Anthropic, Google
# and Cohere; and the Responses API of OpenAI.
_TOKEN_BUDGET_FINISH_REASONS = ("length", "max_tokens", "max_output_tokens")

# How the providers that tell it apart say, in lower case, that the context window is full:
# Anthropic and Z.ai; and Mistral. Others, such as Cohere, give the same reason for both limits.
_CONTEXT_WINDOW_FINISH_REASONS = ("model_context_window_exceeded", "model_length")


class IncompleteAnswerError(RuntimeError):
    """The model stopped at a token limit, in the middle of its answer.

    Attributes:
        model: Name of the model.
        finish_reason: Why it stopped, in the words of the provider.
    """

    def __init__(self, message: str, model: str, finish_reason: Optional[str]):
        super().__init__(message)
        self.model = model
        self.finish_reason = finish_reason


def is_token_budget_exhausted(finish_reason: Optional[str]) -> bool:
    """Whether a finish reason, in the words of any provider, says that max_tokens ran out."""
    return str(finish_reason).lower() in _TOKEN_BUDGET_FINISH_REASONS


def is_context_window_full(finish_reason: Optional[str]) -> bool:
    """Whether a finish reason, in the words of any provider, says that the context window is full."""
    return str(finish_reason).lower() in _CONTEXT_WINDOW_FINISH_REASONS


def _log_retry(retry_state: RetryCallState) -> None:
    """Log retry attempts with useful context."""
    exception = retry_state.outcome.exception() if retry_state.outcome else None
    wait = retry_state.next_action.sleep if retry_state.next_action else 0
    logger.warning(
        f"Retry attempt {retry_state.attempt_number} failed with "
        f"{type(exception).__name__}: {exception}. "
        f"Waiting {wait:.1f}s before next attempt."
    )


def get_retry_config(configurable: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Read retry settings from configurable dict, env vars, or defaults.

    Priority: configurable dict > environment variables > hardcoded defaults.
    Only ``None``, or a key or a variable that is not there, means "not given":
    a ``0`` is used where it is valid and never replaced by the next source.

    Raises:
        ValueError: int() cannot convert a value, there is less than one attempt,
            or a wait is negative. The error names the option or the variable.
    """
    configurable = configurable or {}

    retry_config: Dict[str, Any] = {}
    for key, option, env_var, default, minimum in _RETRY_SETTINGS:
        value = configurable.get(option)
        if value is not None:
            retry_config[key] = convert_int(option, value, minimum)
            continue
        env_value = int_from_env(env_var, minimum)
        retry_config[key] = env_value if env_value is not None else default

    return retry_config


def _is_retryable(exception: BaseException) -> bool:
    """Determine if an exception should be retried.

    An answer from the model that cannot be used is retried, because the next one may
    be valid. The exception is an answer, empty or cut, that stopped at a token limit: the
    same limit would fail the same way.

    Returns False for:
    - Programming/input errors (ValueError, TypeError, etc.)
    - HTTP 4xx client errors (except 429 rate-limit), which are permanent.
      Detected via a ``status_code`` attribute present on most provider SDK
      exceptions (openai, anthropic, google, etc.).
    """
    if isinstance(exception, IncompleteAnswerError):
        return False

    if isinstance(exception, EmptyCompletionError):
        return not (
            is_token_budget_exhausted(exception.finish_reason)
            or is_context_window_full(exception.finish_reason)
        )

    # Checked before the list below, because it inherits from ValueError
    if isinstance(exception, OutputParserException):
        return True

    if isinstance(exception, NON_RETRYABLE_EXCEPTIONS):
        return False

    status_code = getattr(exception, "status_code", None)
    if status_code is not None and 400 <= status_code < 500 and status_code != 429:
        return False

    return True


def create_retry_decorator(
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
    wait_multiplier: int = DEFAULT_WAIT_MULTIPLIER,
    wait_max: int = DEFAULT_WAIT_MAX,
) -> Any:
    """Return a tenacity retry decorator with exponential backoff.

    Non-retryable exceptions (programming/input errors, HTTP 4xx client errors and
    an answer that stopped at a token limit) are raised immediately.
    """
    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=wait_multiplier, max=wait_max),
        retry=retry_if_exception(_is_retryable),
        before_sleep=_log_retry,
        reraise=True,
    )
