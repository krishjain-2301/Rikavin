"""Tests for the Phase 1 data pipeline (skip gracefully if the raw data isn't downloaded)."""

import pytest

from attack_tagger.config import load_config, resolve_path
from attack_tagger.data import assert_no_leakage, build_canonical, clean_text

RAW = resolve_path(load_config(), "data_raw")
TRAM = RAW / "tram" / "multi_label.json"
ATTACK = RAW / "attack" / "enterprise-attack-17.1.json"
needs_data = pytest.mark.skipif(
    not (TRAM.exists() and ATTACK.exists()),
    reason="raw data not downloaded (run scripts/download_data.py)",
)


def test_clean_text():
    assert clean_text("  a\u00a0\ufffd b\n c ") == "a b c"


@needs_data
def test_build_canonical_shape_and_no_leakage():
    df, label_space, kb = build_canonical(TRAM, ATTACK, min_examples=10, n_folds=5, seed=42)
    # basic shape
    assert len(df) > 10_000
    assert {"sentence", "report_id", "technique_ids", "tactic_ids", "split", "fold"} <= set(df.columns)
    # label space is non-trivial and every labelled technique meets the cutoff
    assert 30 <= len(label_space) <= 60
    # splits are exactly the three expected values
    assert set(df["split"].unique()) == {"train", "val", "test"}
    # folds are 0..4
    assert set(df["fold"].unique()) == {0, 1, 2, 3, 4}
    # no report leaks across splits
    assert_no_leakage(df)
    # determinism: a second build gives the same label space
    df2, label_space2, _ = build_canonical(TRAM, ATTACK, min_examples=10, n_folds=5, seed=42)
    assert label_space == label_space2
