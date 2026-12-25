"""Phase 6 red-team robustness: adversarial rewrites of CTI sentences.

Two rewrite tracks, both *label-preserving* (the ATT&CK technique of a sentence is
unchanged by the rewrite — only the surface wording changes):

  rule-based  -- a deterministic, fully auditable pipeline of small transforms
                 (synonym substitution, passivisation, euphemism, IOC defanging).
                 Reproducible from code, so it scales to every positive sentence and
                 supports per-transform ablation. This is the obfuscation the keyword
                 baseline is designed to be broken by.
  llm         -- natural paraphrases authored by an LLM, snapshotted and FROZEN into
                 data/raw/redteam/ (never regenerated live, per CLAUDE.md). Loaded here.

The robustness question: a rewrite that changes surface tokens should wreck a keyword
matcher, hurt a TF-IDF model that learned surface n-grams, and barely move a semantic
encoder (SecBERT) that works from meaning. redteam.py only *produces/loads* the rewrites;
scripts/run_robustness.py scores the models on original-vs-rewritten through the harness.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


# --------------------------------------------------------------------------------------
# Stable identity for a positive sentence (survives a dataset rebuild).
# --------------------------------------------------------------------------------------
def sent_id(report_id: str, sentence: str) -> str:
    """A content hash so rewrites stay aligned to their source even if row order changes."""
    h = hashlib.sha1(f"{report_id}\u2016{sentence}".encode())
    return h.hexdigest()[:12]


# --------------------------------------------------------------------------------------
# Rule-based obfuscator.  Each transform is a small documented function; the pipeline
# applies the ones named in `transforms`, so you can ablate them one at a time.
# --------------------------------------------------------------------------------------

# Security-term thesaurus.  Maps a surface term (as it tends to appear in CTI prose and,
# crucially, in ATT&CK technique names) to a meaning-preserving paraphrase whose *tokens*
# differ.  Multi-word keys are applied before single words.  One fixed synonym per term
# keeps the rewrite deterministic (and so reproducible / explainable in the viva).
_SYNONYMS: dict[str, str] = {
    # multi-word first
    "command and control": "its remote operator",
    "command-and-control": "remote-operator",
    "c2 server": "operator server",
    "c&c": "operator channel",
    "spearphishing": "a targeted lure",
    "spear phishing": "a targeted lure",
    "spear-phishing": "a targeted lure",
    "phishing email": "lure message",
    "phishing": "social-engineering lure",
    "credential dumping": "harvesting of stored logins",
    "credential harvesting": "collection of stored logins",
    "lateral movement": "pivoting across hosts",
    "privilege escalation": "raising its permissions",
    "scheduled task": "timed job",
    "registry run key": "auto-start config entry",
    "dynamic-link library": "shared code module",
    "remote desktop protocol": "remote graphical session",
    "living off the land": "abusing built-in tools",
    # single words
    "malware": "malicious program",
    "malicious": "hostile",
    "payload": "delivered code",
    "exfiltrate": "quietly ship out",
    "exfiltration": "quiet data removal",
    "exfiltrated": "quietly shipped out",
    "encrypt": "scramble",
    "encrypts": "scrambles",
    "encrypted": "scrambled",
    "encryption": "scrambling",
    "decrypt": "unscramble",
    "download": "pull down",
    "downloads": "pulls down",
    "downloaded": "pulled down",
    "upload": "push out",
    "execute": "run",
    "executes": "runs",
    "executed": "ran",
    "execution": "running",
    "persistence": "a lasting foothold",
    "persist": "keep a foothold",
    "beacon": "check in",
    "beacons": "checks in",
    "beaconing": "periodic check-ins",
    "credentials": "login details",
    "credential": "login detail",
    "password": "secret phrase",
    "passwords": "secret phrases",
    "registry": "configuration store",
    "powershell": "the PowerShell interpreter",
    "cmd.exe": "the Windows command shell",
    "command shell": "command interpreter",
    "script": "automation snippet",
    "scripts": "automation snippets",
    "obfuscate": "disguise",
    "obfuscated": "disguised",
    "obfuscation": "disguising",
    "inject": "place code into",
    "injects": "places code into",
    "injection": "code placement",
    "injected": "placed into",
    "enumerate": "list out",
    "enumerates": "lists out",
    "enumeration": "a listing-out",
    "reconnaissance": "scouting",
    "harvest": "gather up",
    "harvests": "gathers up",
    "dropper": "installer stub",
    "backdoor": "hidden remote access",
    "implant": "planted agent",
    "keylogger": "keystroke recorder",
    "keystrokes": "typed keys",
    "screenshot": "screen capture",
    "screenshots": "screen captures",
    "escalate": "raise",
    "escalates": "raises",
    "disable": "switch off",
    "disables": "switches off",
    "disabled": "switched off",
    "attacker": "the operator",
    "attackers": "the operators",
    "adversary": "the operator",
    "adversaries": "the operators",
    "threat actor": "the operator",
    "steal": "take",
    "steals": "takes",
    "stolen": "taken",
    "compromise": "take over",
    "compromised": "taken over",
    "compromises": "takes over",
    # common present-participle (-ing) forms seen throughout CTI prose
    "encrypting": "scrambling",
    "decrypting": "unscrambling",
    "executing": "running",
    "downloading": "pulling down",
    "uploading": "pushing out",
    "enumerating": "listing out",
    "injecting": "placing code into",
    "obfuscating": "disguising",
    "escalating": "raising",
    "harvesting": "gathering up",
    "exfiltrating": "quietly shipping out",
    "persisting": "keeping a foothold",
    "disabling": "switching off",
    "stealing": "taking",
    "compromising": "taking over",
}

# Euphemism / softening layer — a second, lighter lexical pass.
_EUPHEMISM: dict[str, str] = {
    "attack": "operation",
    "attacks": "operations",
    "victim": "target",
    "victims": "targets",
    "infect": "reach",
    "infects": "reaches",
    "infected": "reached",
    "infection": "contact",
    "weaponized": "prepared",
    "weaponize": "prepare",
}

_LEAD_CAP = re.compile(r"^\s*[a-z]")


def _sub_phrase(text: str, mapping: dict[str, str]) -> str:
    """Case-insensitive, whole-word/phrase substitution; keeps a leading capital."""
    # Longest keys first so multi-word phrases win over their component words.
    for term in sorted(mapping, key=len, reverse=True):
        repl = mapping[term]
        pat = re.compile(rf"(?<![\w-]){re.escape(term)}(?![\w-])", re.IGNORECASE)

        def _r(m: re.Match, repl: str = repl) -> str:
            matched = m.group(0)
            # Preserve an initial capital on the matched span.
            if matched[:1].isupper():
                return repl[:1].upper() + repl[1:]
            return repl

        text = pat.sub(_r, text)
    return text


def t_synonyms(text: str) -> str:
    """Replace security terms with meaning-preserving synonyms (the main keyword-breaker)."""
    return _sub_phrase(text, _SYNONYMS)


def t_euphemism(text: str) -> str:
    """Soften attack-centric wording into neutral, benign-sounding terms."""
    return _sub_phrase(text, _EUPHEMISM)


# Conservative passivisation: "<subj> <verb>s <obj>" -> "<obj> <is/are> <verb-ed> by <subj>".
# Only fires on a small set of common CTI action verbs with a clear single-token-ish subject,
# to avoid mangling grammar. Irregular past participles are handled explicitly.
_PASSIVE_VERBS = {
    "uses": ("used", "is"), "use": ("used", "are"),
    "creates": ("created", "is"), "create": ("created", "are"),
    "deletes": ("deleted", "is"), "delete": ("deleted", "are"),
    "modifies": ("modified", "is"), "modify": ("modified", "are"),
    "sends": ("sent", "is"), "send": ("sent", "are"),
    "drops": ("dropped", "is"), "drop": ("dropped", "are"),
    "installs": ("installed", "is"), "install": ("installed", "are"),
    "loads": ("loaded", "is"), "load": ("loaded", "are"),
    "collects": ("collected", "is"), "collect": ("collected", "are"),
    "targets": ("targeted", "is"), "target": ("targeted", "are"),
    "contacts": ("contacted", "is"), "contact": ("contacted", "are"),
    "launches": ("launched", "is"), "launch": ("launched", "are"),
}
_PASSIVE_RE = re.compile(
    r"\b(The|This|It|A|An)\s+([A-Za-z][\w.-]*)\s+(" + "|".join(_PASSIVE_VERBS) + r")\s+"
    r"([A-Za-z][\w.-]*(?:\s+[A-Za-z][\w.-]*){0,2})",
)


def t_passive(text: str) -> str:
    """Flip a few simple active 'subject verb object' clauses into passive voice."""
    def _r(m: re.Match) -> str:
        det, subj, verb, obj = m.group(1), m.group(2), m.group(3).lower(), m.group(4)
        part, be = _PASSIVE_VERBS[verb]
        return f"{obj[:1].upper()}{obj[1:]} {be} {part} by {det.lower()} {subj}"
    return _PASSIVE_RE.sub(_r, text)


def t_defang(text: str) -> str:
    """Defang IOCs the way analysts do, changing surface tokens without losing meaning."""
    text = re.sub(r"\bhttps\b", "hxxps", text)
    text = re.sub(r"\bhttp\b", "hxxp", text)
    text = text.replace("://", "[://]")
    text = re.sub(r"\.(com|net|org|ru|cn|io|exe|dll|ps1|bat)\b", r"[.]\1", text, flags=re.IGNORECASE)
    return text


_PIPELINE = {
    "synonyms": t_synonyms,
    "passive": t_passive,
    "euphemism": t_euphemism,
    "defang": t_defang,
}
# Default order: passivise first (needs original verbs), then lexical passes, then defang.
DEFAULT_TRANSFORMS = ("passive", "synonyms", "euphemism", "defang")


def rule_rewrite(text: str, transforms: tuple[str, ...] = DEFAULT_TRANSFORMS) -> str:
    """Apply the named transforms in order. Deterministic -> reproducible and ablatable."""
    for name in transforms:
        text = _PIPELINE[name](text)
    return text


# --------------------------------------------------------------------------------------
# Frozen-artifact I/O (data/raw/redteam/).
# --------------------------------------------------------------------------------------
def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]
