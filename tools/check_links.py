"""A link is a claim. Every markdown link in packet/*.md must carry the exact
text it relies on, as a link title:  [label](path "quote: exact text").
This checks that the target exists and contains that text (whitespace-
collapsed). External (http) links and links without a quote are reported
and fail the check, so a link cannot imply what its target does not say.

    python3 -B tools/check_links.py [files...]     # default: packet/*.md
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r'\[([^\]]+)\]\(([^)\s]+)(?:\s+"quote:\s*((?:[^"\\]|\\.)+)")?\)')
OPEN = re.compile(r"\]\(")


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def main(argv):
    files = [Path(a) for a in argv] or sorted((ROOT / "packet").glob("*.md"))
    n = bad = 0
    for f in files:
        text = f.read_text()
        parsed = set()
        for m in LINK.finditer(text):
            parsed.add(text.index("](", m.start()))
        for o in OPEN.finditer(text):   # every "](" must belong to a parsed link: no silent skips
            if o.start() not in parsed:
                n += 1
                bad += 1
                line = text.count("\n", 0, o.start()) + 1
                print(f"FAIL {f.name}:{line}: unparsed link near {text[max(0, o.start() - 30):o.start() + 40]!r}")
        for m in LINK.finditer(text):
            n += 1
            label, target, quote = m.groups()
            quote = quote.replace('\\"', '"') if quote else quote
            if target.startswith(("http://", "https://")):
                status, why = "FAIL", "external link: not checkable offline"
            else:
                path = (f.parent / target.split("#")[0]).resolve()
                if "#" in target:
                    status, why = "FAIL", "anchors are not checked; quote the heading instead"
                elif not path.exists():
                    status, why = "FAIL", "target missing"
                elif not quote:
                    status, why = "FAIL", "no quote: the link does not say what it relies on"
                elif path.is_dir():
                    status, why = "FAIL", "target is a directory"
                elif norm(quote) not in norm(path.read_text(errors="replace")):
                    status, why = "FAIL", f"target does not contain {quote[:60]!r}"
                else:
                    status, why = "ok", f"contains {quote[:60]!r}"
            bad += status != "ok"
            rel = f.relative_to(ROOT) if f.is_relative_to(ROOT) else f
            print(f"{status:4} {rel}: [{label[:40]}]({target})  {why}")
    print(f"\n{n} links, {n - bad} verified, {bad} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
