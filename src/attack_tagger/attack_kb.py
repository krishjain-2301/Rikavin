"""Parse MITRE ATT&CK STIX data into a simple technique/tactic lookup.

We need, for each ATT&CK technique id (e.g. T1059):
  - its human name and description (for the keyword + SBERT baselines),
  - the tactic(s) it belongs to (for the auxiliary tactic head and reports).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _mitre_ext_id(obj: dict[str, Any]) -> str | None:
    """Return the ATT&CK id (T#### / TA####) from a STIX object's references."""
    for ref in obj.get("external_references", []):
        if ref.get("source_name") == "mitre-attack":
            return ref.get("external_id")
    return None


def load_attack(stix_path: str | Path) -> dict[str, Any]:
    """Load ATT&CK enterprise STIX; return {'techniques': {...}, 'tactics': {...}}."""
    with open(stix_path, encoding="utf-8") as fh:
        objs = json.load(fh)["objects"]

    # tactic shortname (e.g. 'defense-evasion') -> {tactic_id: 'TA0005', name: 'Defense Evasion'}
    tactics: dict[str, dict[str, str]] = {}
    for o in objs:
        if o.get("type") == "x-mitre-tactic":
            sn = o.get("x_mitre_shortname")
            if sn:
                tactics[sn] = {"tactic_id": _mitre_ext_id(o) or "", "name": o.get("name", "")}

    techniques: dict[str, dict[str, Any]] = {}
    for o in objs:
        if o.get("type") != "attack-pattern":
            continue
        if o.get("x_mitre_deprecated") or o.get("revoked"):
            continue
        tid = _mitre_ext_id(o)
        if not tid:
            continue
        phases = [p["phase_name"] for p in o.get("kill_chain_phases", [])
                  if p.get("kill_chain_name") == "mitre-attack"]
        techniques[tid] = {
            "technique_id": tid,
            "name": o.get("name", ""),
            "description": o.get("description", ""),
            "is_subtechnique": bool(o.get("x_mitre_is_subtechnique")),
            "tactic_shortnames": phases,
            "tactic_ids": [tactics[p]["tactic_id"] for p in phases if p in tactics],
            "tactic_names": [tactics[p]["name"] for p in phases if p in tactics],
        }
    return {"techniques": techniques, "tactics": tactics}
