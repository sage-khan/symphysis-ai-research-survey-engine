import pytest


@pytest.fixture(autouse=True)
def _own_keystore(tmp_path_factory, monkeypatch):
    """No test may write keys into the person's real key store."""
    monkeypatch.setenv("SYMPHYSIS_KEYSTORE", str(tmp_path_factory.mktemp("keys")))
