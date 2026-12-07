"""Fingerprint JS1-JS4 (read-only to JS5): git HEAD, file count and a sha256
over every non-.git file's path + bytes, and git status. Same method as
JS4's tools/sibling_fingerprint.py, extended to JS4. Identical output at the
start and end of the build = the siblings were not modified.

    python3 -B tools/sibling_fingerprint.py
"""
import hashlib
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js5 import deps  # noqa: E402

for root in deps.SIBLINGS:
    h, n = hashlib.sha256(), 0
    for f in sorted(root.rglob("*")):
        if ".git" in f.relative_to(root).parts or not f.is_file():
            continue
        h.update(str(f.relative_to(root)).encode() + b"\0" + f.read_bytes())
        n += 1
    head = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    st = subprocess.run(["git", "-C", str(root), "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    print(root.name, head, n, h.hexdigest(), st or "(clean)")
