"""Shared fixtures. The JSON files hold real responses from 26 December 2026."""

import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


def load(name: str):
    """Load one stored response."""
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture
def feed(aioclient_mock):
    """Serve the stored responses."""
    from custom_components.hu_levegominoseg.const import API_URL

    aioclient_mock.get(f"{API_URL}/88", json=load("station_88.json"))
    return aioclient_mock
