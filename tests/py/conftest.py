"""The owner's own world must not change how the tests see the library."""
import pytest
from stage import world


@pytest.fixture(autouse=True)
def no_world(tmp_path_factory, monkeypatch):
    d = tmp_path_factory.mktemp("worlds")
    monkeypatch.setattr(world, "DIR", d)
    monkeypatch.setattr(world, "WORK", d / "work")
    monkeypatch.setattr(world, "ACTIVE", d / "active.json")
    monkeypatch.delenv(world.SCOPE, raising=False)
