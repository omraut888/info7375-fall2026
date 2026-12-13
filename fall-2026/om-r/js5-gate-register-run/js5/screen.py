"""PLAN.md section 3: per-posting screen, in order live -> filter -> location
-> authorization. Returns keep / skip / needs_decision with a reason.

Om's hand verdicts are never read here (they are the evaluation's ground truth).
The screen reads the CURRENT source's copy of a posting, not a remembered one.
"""
import re

from js5 import deps

_F110 = deps.js3("filter_v110")
_rule4 = deps.js3("rule4")
_checks = deps.js4("checks")

# Priya: Boston, MA; open to remote; no relocation stated (resume.json).
_BOSTON = re.compile(r"\bBoston\b|,\s*MA\b|\bMassachusetts\b", re.I)
_US_REMOTE = re.compile(r"\bremote\s*[,-]?\s*(?:us|usa|united states)\b|\b(?:us|usa|united states)\s*-\s*remote\b", re.I)
_US_ONLY = {"united states", "us", "usa"}

_I = re.I
MISMATCH = [re.compile(p, _I) for p in (
    r"\bmust\s+be\s+(?:a\s+)?(?:U\.?S\.?|United\s+States)\s+citizens?\b",
    r"\b(?:U\.?S\.?|United\s+States)\s+citizenship\s+(?:is\s+)?required\b",
    r"\bnot\s+(?:be\s+)?eligible\s+for\s+(?:visa\s+)?sponsorship\b",
    r"\b(?:unable|not\s+able|cannot|can\s*not|will\s+not|won't|do(?:es)?\s+not)\s+(?:to\s+)?sponsor\b",
    r"\bwithout\s+(?:the\s+need\s+for\s+)?(?:current\s+or\s+future\s+)?(?:visa\s+|employer\s+)?sponsorship\b",
    r"\bno\s+(?:visa\s+)?sponsorship\b",
)]
UNCLEAR = [re.compile(p, _I) for p in (
    r"\bparticularly\s+interested\s+in\s+applicants\s+who\s+have\s+a\s+current\s+right\s+to\s+work\b",
    r"\beligib(?:le|ility)\s+to\s+work\s+in\b",
    r"\b(?:authori[sz]ed|right)\s+to\s+work\s+in\b",
    r"\bwork\s+authori[sz]ation\b",
)]
OFFERED = [re.compile(p, _I) for p in (
    r"\bwe\s+(?:will\s+)?sponsor\b",
    r"\bsponsorship\s+(?:is\s+)?(?:available|offered|provided)\b",
)]


def location_fits(loc):
    """True / False / None (no location field)."""
    if not loc or not loc.strip():
        return None
    if loc.strip().lower() in _US_ONLY:
        return True
    return bool(_BOSTON.search(loc) or _US_REMOTE.search(loc))


def _first(patterns, posting):
    for field, text in _checks.segments(posting):
        for rx in patterns:
            m = rx.search(text)
            if m:
                return _rule4._sentence(text, m.start(), m.end())
    return None


def authorization(posting):
    """(stance, sentence): mismatch | unclear | offered | not_mentioned."""
    for stance, pats in (("mismatch", MISMATCH), ("unclear", UNCLEAR), ("offered", OFFERED)):
        s = _first(pats, posting)
        if s:
            return stance, s
    return "not_mentioned", None


def key(p):
    return f"{p['board']}:{p['id']}"


def screen_one(posting, source):
    k = key(posting)
    base = {"board": posting["board"], "id": posting["id"], "flags": [], "sentence": None}
    cur = source["postings"].get(k)
    if cur is None:
        return {**base, "outcome": "skip", "reason": "dead", "skill_words": None}
    r = _F110.classify(cur)
    base["skill_words"] = len(r.get("matched_skills") or [])
    if r["bucket"] != "relevant":
        why = r["reasons"][0] if r["reasons"] else r["bucket"]
        return {**base, "outcome": "skip", "reason": f"filter: {why}"}
    flags = [f"rule4_flag: {f}" if isinstance(f, str) else f"rule4_flag: {f.get('kind', f)}" for f in r.get("eligibility_flags") or []]
    fits = location_fits((cur.get("meta") or {}).get("location"))
    if fits is False:
        return {**base, "outcome": "skip", "reason": "location"}
    if fits is None:
        flags.append("location_unverified")
    stance, sentence = authorization(cur)
    if stance == "mismatch":
        return {**base, "outcome": "skip", "reason": "authorization", "sentence": sentence}
    if stance == "unclear":
        return {**base, "outcome": "needs_decision", "reason": "authorization_unclear", "sentence": sentence, "flags": sorted(flags)}
    flags.append("sponsorship_offered" if stance == "offered" else "sponsorship_not_mentioned")
    return {**base, "outcome": "keep", "reason": None, "flags": sorted(flags)}
