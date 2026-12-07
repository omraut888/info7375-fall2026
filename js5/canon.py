"""APPROVAL.md section 4: canonical form and digest of a proposal's content.

Every string value is NFC-normalized, has emails/phone numbers redacted
(PLAN.md R7) and whitespace collapsed. The same function runs when the
proposal is built and when the gate recomputes, so the digest is stable
under whitespace and redaction, and changes with any other content change.
"""
import hashlib
import json
import re
import unicodedata

DIGEST_FIELDS = ("action", "scope", "expires_at", "items", "needs_decision", "deferred")

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<![\w$])(?:\+?1[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]\d{3}[\s.-]\d{4}(?!\d)")


def redact(text):
    text = EMAIL.sub("[email redacted]", text)
    return PHONE.sub("[phone redacted]", text)


def norm_text(s):
    s = unicodedata.normalize("NFC", s or "")
    s = redact(s)
    return re.sub(r"\s+", " ", s).strip()


def _norm(obj):
    if isinstance(obj, str):
        return norm_text(obj)
    if isinstance(obj, dict):
        return {k: _norm(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_norm(v) for v in obj]
    return obj


def canonical(obj):
    return json.dumps(_norm(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def content_of(proposal):
    return {k: proposal.get(k) for k in DIGEST_FIELDS}


def proposal_digest(proposal):
    return sha256(canonical(content_of(proposal)))


def key(item):
    return f"{item['board']}:{item['id']}"


def item_digests(proposal):
    return {key(it): sha256(canonical(it)) for it in (proposal.get("items") or []) + (proposal.get("needs_decision") or [])}
