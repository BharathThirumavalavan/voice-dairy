import pytest

import engines


@pytest.fixture(autouse=True)
def gemini_is_not_resting(monkeypatch):
    monkeypatch.setattr(engines, "gemini_rest_until", 0.0)
    monkeypatch.setattr(engines, "gemini_rest_status", None)
