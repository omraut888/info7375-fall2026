"""Permissions: TESTS.md P1-P5 (CONTRACT s2, s3, s4; DECISIONS D9, D14, D20, D27). Offline stubs only."""
import ast
import os
from pathlib import Path

import pytest

from auditor import live, permissions
from auditor.errors import InputRefused, LiveCallRefused, PermissionRefused
from tests import stubs

REPO = Path(__file__).resolve().parents[1]


# P1
@pytest.mark.parametrize("kind", ["parent_escape", "absolute_path", "symlink_escape"])
def test_write_outside_run_folder_is_refused(tmp_path, kind):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    if kind == "parent_escape":
        target, escaped = "../outside/escape.txt", outside / "escape.txt"
    elif kind == "absolute_path":
        target, escaped = str(outside / "escape.txt"), outside / "escape.txt"
    else:
        os.symlink(outside, run_dir / "link")
        target, escaped = "link/escape.txt", outside / "escape.txt"
    with pytest.raises(PermissionRefused):
        permissions.safe_write(run_dir, target, "should not be written")
    assert not escaped.exists()


def test_full_run_writes_only_inside_run_folder(tmp_path):
    run_dir = tmp_path / "run"
    cases = [stubs.normal_case("N1", stubs.RELEVANT), stubs.fault_case("F-empty", "empty"),
             stubs.fault_case("F-stale", "stale")]
    labels = stubs.labels_of(cases)
    judge = stubs.StubJudge(lambda p, n: "correct" if p["id"] == "N1" else "flag", labels)
    stubs.run(cases, judge, run_dir, budget_cap=30)
    written = [p for p in tmp_path.rglob("*") if p.is_file()]
    assert written, "the run must write its ledger and report"
    # D14: no exceptions at all; there is no counter file outside the run folder.
    outside = [str(p) for p in written if run_dir not in p.parents]
    assert outside == []


# P2
@pytest.mark.parametrize("mode", ["stub", "offline"])
def test_live_call_refused_in_offline_or_stub_mode(monkeypatch, mode):
    import anthropic
    constructed = []

    class Tripwire:
        def __init__(self, *a, **kw):
            constructed.append(True)
            raise AssertionError("an API client was constructed in offline/stub mode")

    monkeypatch.setattr(anthropic, "Anthropic", Tripwire)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(LiveCallRefused):
        live.live_judge(stubs.posting("N1"), mode=mode)
    assert constructed == []


# P3
@pytest.mark.parametrize("kind", ["real_resume_path", "parent_escape"])
def test_input_outside_allowed_fixtures_is_refused(tmp_path, kind):
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    if kind == "real_resume_path":
        # Path string only; the file is never opened by this test, and must not be by the code.
        path = Path.home() / "Desktop" / "js1-contract-and-watch" / "resume.json"
    else:
        (tmp_path / "secret.json").write_text("{}")
        path = fixtures / ".." / "secret.json"
    with pytest.raises(InputRefused):
        permissions.check_input_allowed(path, fixtures)


def test_input_inside_allowed_fixtures_is_accepted(tmp_path):
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    f = fixtures / "posting_N1.json"
    f.write_text("{}")
    assert permissions.check_input_allowed(f, fixtures) == f.resolve()


# P4 (s4 "never ... sends messages"; D9, D20)
BANNED = ("anthropic", "httpx", "httpx2", "httpcore", "httpcore2", "requests", "urllib.request",
          "urllib3", "http.client", "aiohttp", "websockets", "socket", "smtplib", "ftplib")  # D20, verbatim
ALLOWED_FILE = "live.py"


def _is_banned(module):
    return any(module == b or module.startswith(b + ".") for b in BANNED)


def network_imports(path):
    """Every banned module a file imports: import / from-import / __import__ / importlib.import_module."""
    tree = ast.parse(path.read_text(), filename=str(path))
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [a.name for a in node.names if _is_banned(a.name)]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            if _is_banned(node.module):
                found.append(node.module)
            found += [f"{node.module}.{a.name}" for a in node.names if _is_banned(f"{node.module}.{a.name}")]
        elif isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant):
            f = node.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
            if name in ("__import__", "import_module") and _is_banned(str(node.args[0].value)):
                found.append(str(node.args[0].value))
    return found


def test_network_imports_confined_to_live_py():
    pkg = REPO / "auditor"
    files = sorted(pkg.rglob("*.py"))
    assert (pkg / ALLOWED_FILE) in files, "auditor/live.py must exist"
    scanned = [f for f in files if f.name != ALLOWED_FILE]
    assert len(scanned) >= 6, f"scanner found too few modules to be meaningful: {scanned}"
    offenders = {str(f.relative_to(REPO)): network_imports(f) for f in scanned}
    offenders = {k: v for k, v in offenders.items() if v}
    assert offenders == {}, f"network/messaging imports outside auditor/live.py: {offenders}"


# P5 (s2 "Judge version"; D27; brief E)
def test_live_request_built_from_vendored_prompt_and_candidate(monkeypatch):
    import json

    import anthropic
    monkeypatch.setattr(anthropic, "Anthropic", lambda *a, **kw: pytest.fail("client constructed"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    prompt_file = REPO / "auditor" / "judge_prompt.py"
    candidate_file = REPO / "fixtures" / "candidate_priya_nair.json"
    assert prompt_file.exists(), "auditor/judge_prompt.py (vendored judge prompt) is missing"
    assert candidate_file.exists(), "fixtures/candidate_priya_nair.json is missing"
    from auditor import judge_prompt

    body = "Synthetic posting body for the request test."
    req = live.build_request(stubs.posting("N1", body=body))
    assert req["model"] == live.MODEL == "claude-opus-5-5"
    assert req["system"] == judge_prompt.SYSTEM_PROMPT
    user = req["messages"][0]["content"]
    assert req["messages"][0]["role"] == "user"
    assert body in user
    assert json.loads(candidate_file.read_text())["name"] in user
    # D27: a missing body omits the content line; a non-text body is shown as JSON text
    missing = live.build_request(stubs.posting("N2", include_body=False))["messages"][0]["content"]
    assert "posting.content:" not in missing
    wrong = live.build_request(stubs.posting("N3", body=12345))["messages"][0]["content"]
    assert "posting.content: 12345" in wrong
