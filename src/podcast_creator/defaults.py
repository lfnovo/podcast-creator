"""Shared default values (kept dependency-free to avoid import cycles)."""

import os
from typing import Any, Optional

# Silence inserted between consecutive clips when combining audio
DEFAULT_AUDIO_GAP_MS = 400

# Segments of an episode. The limits are the same for the profile and for the argument
DEFAULT_NUM_SEGMENTS = 3
MIN_NUM_SEGMENTS = 1
MAX_NUM_SEGMENTS = 20

# Audio clips generated at the same time
DEFAULT_TTS_BATCH_SIZE = 5


def convert_int(
    name: str, value: Any, minimum: int, maximum: Optional[int] = None
) -> int:
    """Convert value with int() and return it if it is within the limits; raise ValueError otherwise.

    The error names the option, or the environment variable, and the values it accepts.
    """
    number: Optional[int]
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError):
        number = None
    if number is None or number < minimum or (maximum is not None and number > maximum):
        if maximum is not None:
            accepted = f"an integer between {minimum} and {maximum}"
        elif minimum == 0:
            accepted = "a non-negative integer"
        else:
            accepted = f"an integer of at least {minimum}"
        raise ValueError(f"{name} must be {accepted}, got {value!r}")
    return number


def validate_audio_gap_ms(value: object) -> int:
    """Return value if it is a non-negative int (bools excluded); raise ValueError otherwise."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"audio_gap_ms must be a non-negative integer, got {value!r}")
    return value


def validate_num_segments(value: Any) -> int:
    """Return value as an int if an episode can have that many segments; raise ValueError otherwise.

    As in the episode profile, "3" and 3.0 are accepted and 2.5 is not.
    """
    number = convert_int("num_segments", value, MIN_NUM_SEGMENTS, MAX_NUM_SEGMENTS)
    if isinstance(value, float) and value != number:
        raise ValueError(f"num_segments must be a whole number, got {value!r}")
    return number


def int_from_env(name: str, minimum: int) -> Optional[int]:
    """Read an integer from an environment variable. Only a variable that is not set gives None.

    Any other value is converted or rejected with a ValueError that names the variable.
    """
    raw = os.environ.get(name)
    if raw is None:
        return None
    return convert_int(name, raw, minimum)


def get_tts_batch_size() -> int:
    """Return how many audio clips are generated at the same time, from TTS_BATCH_SIZE or the default."""
    batch_size = int_from_env("TTS_BATCH_SIZE", minimum=1)
    return batch_size if batch_size is not None else DEFAULT_TTS_BATCH_SIZE
