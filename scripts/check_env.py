"""Phase 0 smoke test: verify the environment, GPU and config load correctly.

Run:  python scripts/check_env.py
"""
from __future__ import annotations

import platform
import sys

from attack_tagger.config import load_config
from attack_tagger.utils import get_device, set_seed


def main() -> int:
    print("=" * 56)
    print(" Rikavin / Topic 20 - environment check")
    print("=" * 56)
    print(f"Python      : {sys.version.split()[0]} ({platform.system()} {platform.release()})")

    try:
        import torch

        print(f"torch       : {torch.__version__}")
        print(f"CUDA build  : {torch.version.cuda}")
        print(f"CUDA avail  : {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            print(f"GPU         : {torch.cuda.get_device_name(0)}")
            vram = torch.cuda.get_device_properties(0).total_memory / 1024**3
            print(f"VRAM        : {vram:.1f} GB")
    except ImportError:
        print("torch       : NOT INSTALLED")

    for mod in ("transformers", "datasets", "sklearn", "pandas", "numpy"):
        try:
            m = __import__(mod)
            print(f"{mod:<12}: {getattr(m, '__version__', '?')}")
        except ImportError:
            print(f"{mod:<12}: NOT INSTALLED")

    set_seed(42)
    cfg = load_config()
    print("-" * 56)
    print(f"Config OK   : {cfg['_config_path']}")
    print(f"Encoder     : {cfg['model']['encoder']}")
    print(f"Device      : {get_device()}")
    print("=" * 56)
    print("Phase 0 environment check complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
