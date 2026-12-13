"""Count email addresses and phone numbers (js5.canon's patterns) in the raw
text of every posting in the real current source, and in every stored
proposal. Supports REGISTER.md section 4 ("People").

    python3 -B tools/pii_scan.py
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from js5 import canon, deps, source  # noqa: E402

src = source.load({"kind": "js2_run", "report": str(deps.JS4_RUN2), "root": str(deps.JS4_ROOT)})
e = p = 0
for post in src["postings"].values():
    for t in (post.get("title") or "", post.get("content") or "", post.get("lever_extra") or ""):
        e += len(canon.EMAIL.findall(t))
        p += len(canon.PHONE.findall(t))
print(f"real source {src['label']}: {len(src['postings'])} postings; raw text matches: emails {e}, phone numbers {p}")
for f in sorted((ROOT / "state/proposals").glob("*.json")):
    d = json.loads(f.read_text())
    texts = [it["text"] for it in d["items"] + d["needs_decision"]]
    print(f"{f.relative_to(ROOT)}: stored text matches: emails {sum(len(canon.EMAIL.findall(t)) for t in texts)}, "
          f"phones {sum(len(canon.PHONE.findall(t)) for t in texts)}, redaction markers {sum(t.count('redacted]') for t in texts)}")
