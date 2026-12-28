"""Shared default values (kept dependency-free to avoid import cycles)."""

import os
from typing import Optional

# Silence inserted between consecutive clips when combining audio
DEFAULT_AUDIO_GAP_MS = 400

# Segments of an episode. The limits are the same for the profile and for the argument
DEFAULT_NUM_SEGMENTS = 3
MIN_NUM_SEGMENTS = 1
MAX_NUM_SEGMENTS = 10

# Audio clips generated at the same time
DEFAULT_TTS_BATCH_SIZE = 5


def validate_audio_gap_ms(value: object) -> int:
    """Return value if it is a non-negative int (bools excluded); raise ValueError otherwise."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"audio_gap_ms must be a non-negative integer, got {value!r}")
    return value


def validate_int(
    name: str, value: object, minimum: int, maximum: Optional[int] = None
) -> int:
    """Return value if it is an int (bools excluded) within the limits; raise ValueError otherwise.

    The error names the option, or the environment variable, and the values it accepts.
    """
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or value < minimum
        or (maximum is not None and value > maximum)
    ):
        if maximum is not None:
            accepted = f"an integer between {minimum} and {maximum}"
        elif minimum == 0:
            accepted = "a non-negative integer"
        else:
            accepted = f"an integer of at least {minimum}"
        raise ValueError(f"{name} must be {accepted}, got {value!r}")
    return value


def validate_num_segments(value: object) -> int:
    """Return value if it is a number of segments an episode can have; raise ValueError otherwise."""
    return validate_int("num_segments", value, MIN_NUM_SEGMENTS, MAX_NUM_SEGMENTS)


def int_from_env(name: str, minimum: int) -> Optional[int]:
    """Read an integer from an environment variable. Only a variable that is not set gives None.

    Any other value is returned or rejected with a ValueError that names the variable.
    """
    raw = os.environ.get(name)
    if raw is None:
        return None
    try:
        value: object = int(raw)
    except ValueError:
        value = raw
    return validate_int(name, value, minimum)


def get_tts_batch_size() -> int:
    """Return how many audio clips are generated at the same time, from TTS_BATCH_SIZE or the default."""
    batch_size = int_from_env("TTS_BATCH_SIZE", minimum=1)
    return batch_size if batch_size is not None else DEFAULT_TTS_BATCH_SIZE
