"""Minimal smoke tests so CI / `pytest` passes from Phase 0 onward."""
from attack_tagger import __version__
from attack_tagger.config import load_config
from attack_tagger.utils import get_device, set_seed


def test_version():
    assert __version__ == "0.1.0"


def test_config_loads():
    cfg = load_config()
    assert cfg["model"]["encoder"]
    assert cfg["project"]["seed"] == 42
    assert len(cfg["project"]["seeds"]) == 5


def test_set_seed_and_device():
    set_seed(123)  # must not raise even if numpy/torch absent
    assert get_device() in {"cpu", "cuda"}
