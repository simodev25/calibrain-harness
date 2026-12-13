from pathlib import Path

from ctb.cross_asset.research import _code_version
from ctb.cross_asset.validation import _algorithm_hash


def test_version_is_stable_when_python_sources_are_not_directly_available(monkeypatch):
    def no_source(self):
        raise FileNotFoundError(self.name)

    monkeypatch.setattr(Path, "read_bytes", no_source)
    for service in (_code_version, _algorithm_hash):
        version = service()
        assert len(version) == 64 and int(version, 16) > 0
        assert version == service()
    assert _code_version() != _algorithm_hash()
