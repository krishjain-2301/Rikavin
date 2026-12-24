"""Load and access the YAML experiment configuration."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

# Repo root = two levels up from this file (src/attack_tagger/config.py).
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = REPO_ROOT / "configs" / "default.yaml"


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Read a YAML config into a plain dict. Defaults to configs/default.yaml."""
    cfg_path = Path(path) if path is not None else DEFAULT_CONFIG
    with open(cfg_path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    cfg["_config_path"] = str(cfg_path)
    return cfg


def resolve_path(cfg: dict[str, Any], key: str) -> Path:
    """Resolve a path from cfg['paths'][key] against the repo root."""
    rel = cfg["paths"][key]
    return (REPO_ROOT / rel).resolve()
