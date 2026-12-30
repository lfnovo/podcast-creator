"""Shared fixtures"""

import pytest

SETTINGS_ENV_VARS = (
    "PODCAST_RETRY_MAX_ATTEMPTS",
    "PODCAST_RETRY_WAIT_MULTIPLIER",
    "PODCAST_RETRY_WAIT_MAX",
    "TTS_BATCH_SIZE",
)


@pytest.fixture(autouse=True)
def _no_settings_from_the_environment(monkeypatch):
    """The steps read these variables, so one set in the shell would change or fail the tests."""
    for name in SETTINGS_ENV_VARS:
        monkeypatch.delenv(name, raising=False)
