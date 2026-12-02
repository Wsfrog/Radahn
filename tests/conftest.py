import pytest

from radahn.container import build_container
from radahn.settings import Settings


@pytest.fixture
def container(tmp_path):
    return build_container(Settings(db_path=tmp_path / "t.db", log_level="WARNING"))


@pytest.fixture(scope="session")
def seeded(tmp_path_factory):
    """Container já populado + resultado da análise (calculado uma vez)."""
    c = build_container(Settings(db_path=tmp_path_factory.mktemp("radahn") / "seed.db", log_level="WARNING"))
    c.demo.seed(seed=42)
    return c, c.detection.analyze(24)
