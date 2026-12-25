"""Smoke tests for the Phase 6 red-team rewriter (deterministic rule-based track)."""
from attack_tagger.redteam import (
    DEFAULT_TRANSFORMS,
    rule_rewrite,
    sent_id,
    t_synonyms,
)


def test_sent_id_stable_and_distinct():
    a = sent_id("reportA", "The malware encrypts files.")
    b = sent_id("reportA", "The malware encrypts files.")
    c = sent_id("reportB", "The malware encrypts files.")
    assert a == b          # same input -> same id
    assert a != c          # report is part of the identity
    assert len(a) == 12


def test_synonyms_change_surface_but_are_deterministic():
    s = "The malware will download and execute the payload."
    out1 = t_synonyms(s)
    out2 = t_synonyms(s)
    assert out1 == out2                       # deterministic
    assert out1 != s                          # surface changed
    assert "malware" not in out1.lower()      # the keyword-breaking substitution happened
    assert "payload" not in out1.lower()


def test_rule_rewrite_preserves_leading_capital_and_runs_all_transforms():
    s = "Malware encrypts the victim files."
    out = rule_rewrite(s, DEFAULT_TRANSFORMS)
    assert out[:1].isupper()                  # sentence still starts with a capital
    assert out != s


def test_rule_rewrite_is_idempotent_per_call():
    s = "The attacker uses PowerShell to download a backdoor."
    assert rule_rewrite(s) == rule_rewrite(s)


def test_transform_subset_ablation():
    s = "The malware encrypts files."
    only_syn = rule_rewrite(s, ("synonyms",))
    assert "scramble" in only_syn.lower()     # encrypt -> scramble, passive not applied
