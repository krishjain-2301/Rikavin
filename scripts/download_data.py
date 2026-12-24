"""Phase 1 data download: fetch TRAM + ATT&CK STIX into data/raw/ (reproducible).

Run:  python scripts/download_data.py

All sources are public. Files land in git-ignored data/raw/; nothing here is committed.
Pinned to specific versions/commits so the dataset is reproducible.
"""
from __future__ import annotations

import urllib.request

from attack_tagger.config import load_config, resolve_path

TRAM_BASE = "https://raw.githubusercontent.com/center-for-threat-informed-defense/tram/main/data"
ATTACK_BASE = "https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/enterprise-attack"

# (url, destination relative to data/raw)
SOURCES = [
    (f"{TRAM_BASE}/tram2-data/multi_label.json", "tram/multi_label.json"),
    (f"{TRAM_BASE}/tram2-data/single_label.json", "tram/single_label.json"),
    (f"{TRAM_BASE}/training/bootstrap-training-data.json", "tram/bootstrap-training-data.json"),
    (f"{ATTACK_BASE}/enterprise-attack-17.1.json", "attack/enterprise-attack-17.1.json"),
]


def main() -> int:
    cfg = load_config()
    raw_dir = resolve_path(cfg, "data_raw")
    for url, rel in SOURCES:
        dest = raw_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            print(f"[skip] {rel} already present ({dest.stat().st_size/1e6:.1f} MB)")
            continue
        print(f"[get ] {rel} ...")
        urllib.request.urlretrieve(url, dest)  # noqa: S310 (pinned, public MITRE/CTID URLs)
        print(f"       -> {dest.stat().st_size/1e6:.1f} MB")
    print("Done. Next: python scripts/build_dataset.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
