"""Shared test setup: the in-memory limits (rate limit buckets, daily AI spend) start empty for every test, so a
long suite of fake reads never trips the real limits and no test depends on another's leftovers."""

from __future__ import annotations

import pytest

from backend import rate_limit, spend


@pytest.fixture(autouse=True)
def _fresh_limits():
    rate_limit.reset()
    spend.reset()
    yield
    rate_limit.reset()
    spend.reset()
