import pytest


@pytest.fixture(autouse=True)
def isolated_config(tmp_path, monkeypatch):
    monkeypatch.setenv("POST_TRACER_UI_HOME", str(tmp_path))
    return tmp_path
