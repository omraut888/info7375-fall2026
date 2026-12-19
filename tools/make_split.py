"""Write fixtures/split.json from fixtures/postings.json (DECISIONS D10, D18).

    python tools/make_split.py [--seed N]

D10: dev = 2 relevant + A17 + H07 + 1 random not-relevant (5 ids);
     held-out = the other 2 relevant + 18 random not-relevant (20 ids); disjoint.
The seed picks which 2 relevant go to dev and which not-relevant postings are
drawn. It is stored in split.json (D18), so make_split(postings, seed)
reproduces the committed file exactly.
"""
import argparse
import hashlib
import json
import random
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
POSTINGS = REPO / "fixtures" / "postings.json"
OUT = REPO / "fixtures" / "split.json"
DEFAULT_SEED = 20261218

A17 = "stripe_8130876"   # JS3 reject-audit A17, fixed in dev
H07 = "stripe_8175656"   # JS4 hand verdict H07, fixed in dev
DEV_RELEVANT, DEV_RANDOM, HELDOUT_RANDOM = 2, 1, 18


def make_split(postings, seed):
    """Return {"seed", "dev", "heldout"} for the given postings and seed."""
    labels = {p["id"]: p["label"] for p in postings}
    for fixed in (A17, H07):
        if labels.get(fixed) != "not relevant":
            raise ValueError(f"{fixed} must be present and labeled not relevant")
    relevant = sorted(i for i, lab in labels.items() if lab == "relevant")
    pool = sorted(i for i, lab in labels.items() if lab == "not relevant" and i not in (A17, H07))
    if len(relevant) != 2 * DEV_RELEVANT:
        raise ValueError(f"expected {2 * DEV_RELEVANT} relevant postings, found {len(relevant)}")

    rng = random.Random(seed)
    dev_rel = sorted(rng.sample(relevant, DEV_RELEVANT))
    held_rel = [i for i in relevant if i not in dev_rel]
    drawn = rng.sample(pool, DEV_RANDOM + HELDOUT_RANDOM)
    dev = dev_rel + [A17, H07] + drawn[:DEV_RANDOM]
    heldout = held_rel + sorted(drawn[DEV_RANDOM:])
    assert not set(dev) & set(heldout)
    return {"seed": seed, "dev": dev, "heldout": heldout}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = ap.parse_args()
    raw = POSTINGS.read_bytes()
    split = make_split(json.loads(raw), args.seed)
    split["postings_sha256"] = hashlib.sha256(raw).hexdigest()
    OUT.write_text(json.dumps(split, indent=2) + "\n")
    print(f"wrote {OUT.relative_to(REPO)}: seed {args.seed}, dev {len(split['dev'])}, heldout {len(split['heldout'])}")


if __name__ == "__main__":
    main()
