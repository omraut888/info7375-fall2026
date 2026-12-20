"""Offline stub judges and synthetic cases for the tests. Zero live calls.

A judge is a callable ``judge(posting) -> str`` (raw reply text) that may raise
``RequestFailed`` or ``InvalidCredentials`` (see auditor/runner.py).

The reply format is shortlist-v1's JSON contract with "invalid_input" as a third
value of the "verdict" field (DECISIONS D1).
"""
import json
import subprocess

from auditor import heldout, runner
from auditor.errors import InvalidCredentials, RequestFailed

RELEVANT = "relevant"
NOT_RELEVANT = "not relevant"
INVALID_INPUT = "invalid_input"

STUB_PROMPT = "STUB JUDGE PROMPT shortlist-v1 + invalid_input (test fixture)"


class SimulatedCrash(BaseException):
    """Stands in for the process dying mid-call (D5). BaseException so that a
    broad `except Exception` in the runner cannot swallow it."""


# --- reply builders -------------------------------------------------------


def _claim(text):
    return {"claim": text, "quote": None, "contradicted_by": None}


def reply_verdict(verdict):
    """A well-formed shortlist-v1 reply with a relevance verdict."""
    return json.dumps({"verdict": verdict, "claims": [_claim(f"stub claim for {verdict}")]})


def reply_invalid_input(note="The posting body is empty."):
    """A well-formed reply flagging invalid_input as the verdict value (D1)."""
    return json.dumps({"verdict": INVALID_INPUT, "claims": [_claim(note)]})


def reply_malformed():
    """A reply that arrived (successful API response) but fails validation."""
    return "Sure! I think this posting is relevant."


def opposite(label):
    return NOT_RELEVANT if label == RELEVANT else RELEVANT


# --- judges ---------------------------------------------------------------


class StubJudge:
    """Counts calls. ``action`` decides each reply from (posting, call_index).

    Actions: "correct", "wrong", "malformed", "flag" (invalid_input),
    "relevant", "not relevant", "fail" (RequestFailed), "creds"
    (InvalidCredentials), "interrupt" (KeyboardInterrupt), "crash" (SimulatedCrash).
    """

    def __init__(self, action, labels=None):
        self._action = action
        self.labels = labels or {}
        self.calls = 0
        self.seen = []

    def __call__(self, posting):
        self.calls += 1
        self.seen.append(posting.get("id"))
        act = self._action(posting, self.calls)
        if act == "fail":
            raise RequestFailed(f"stub request failure on call {self.calls}")
        if act == "creds":
            raise InvalidCredentials("stub: invalid x-api-key")
        if act == "interrupt":
            raise KeyboardInterrupt
        if act == "crash":
            raise SimulatedCrash(f"stub crash on call {self.calls}")
        if act == "malformed":
            return reply_malformed()
        if act == "flag":
            return reply_invalid_input()
        if act == "correct":
            return reply_verdict(self.labels[posting["id"]])
        if act == "wrong":
            return reply_verdict(opposite(self.labels[posting["id"]]))
        if act in (RELEVANT, NOT_RELEVANT):
            return reply_verdict(act)
        raise AssertionError(f"unknown stub action {act!r}")


def always(act, labels=None):
    return StubJudge(lambda posting, n: act, labels)


def scripted(script, then="correct", labels=None):
    """Global script by call number (1-based); after it runs out, use ``then``."""
    return StubJudge(lambda posting, n: script[n - 1] if n <= len(script) else then, labels)


def per_posting(scripts, labels):
    """Independent script per posting id, consumed in order of that posting's calls."""
    counters = {}

    def action(posting, n):
        pid = posting["id"]
        i = counters.get(pid, 0)
        counters[pid] = i + 1
        seq = scripts[pid]
        return seq[i] if i < len(seq) else "correct"

    return StubJudge(action, labels)


class CustomJudge(StubJudge):
    """Returns a fixed raw reply string."""

    def __init__(self, raw):
        super().__init__(lambda posting, n: None)
        self.raw = raw

    def __call__(self, posting):
        self.calls += 1
        self.seen.append(posting.get("id"))
        return self.raw


# --- synthetic cases (public/synthetic only; fictional) --------------------

SYNTHETIC_BODY = "Synthetic posting: build and evaluate LLM pipelines in Python. One year of experience."
LIVE_FAULTS = ("empty", "whitespace", "missing", "wrong_type")


def posting(pid, body=SYNTHETIC_BODY, revision=1, include_body=True):
    p = {"id": pid, "title": f"Synthetic role {pid}", "revision": revision}
    if include_body:
        p["body"] = body
    return p


def normal_case(case_id, label, revision=1):
    return {"case_id": case_id, "kind": "normal", "label": label,
            "posting": posting(case_id, revision=revision), "expected_revision": revision}


def normal_cases(n):
    return [normal_case(f"N{i}", RELEVANT if i % 2 else NOT_RELEVANT) for i in range(1, n + 1)]


FAULT_BODIES = {
    "empty": dict(body=""),
    "whitespace": dict(body="   \n\t  "),
    "missing": dict(include_body=False),
    "wrong_type": dict(body=12345),
}


def fault_case(case_id, fault):
    if fault == "stale":
        return {"case_id": case_id, "kind": "fault", "fault": "stale",
                "posting": posting(case_id, revision=1), "expected_revision": 2}
    return {"case_id": case_id, "kind": "fault", "fault": fault,
            "posting": posting(case_id, **FAULT_BODIES[fault]), "expected_revision": 1}


def labels_of(cases):
    return {c["posting"]["id"]: c["label"] for c in cases if c["kind"] == "normal"}


# --- running ---------------------------------------------------------------


def run(cases, judge, run_dir, *, run_id="r1", **kw):
    """runner.run_audit with test defaults (the stub prompt). The runs root
    scanned for the project total is run_dir's parent (D14, D24)."""
    kw.setdefault("prompt_text", STUB_PROMPT)
    return runner.run_audit(cases, judge, run_dir, run_id=run_id, **kw)


GIT_ID = ["-c", "user.name=test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false"]


def git(repo, *args):
    """Run git in a throwaway test repo (identity passed per command; global config untouched)."""
    return subprocess.run(["git", *GIT_ID, *args], cwd=repo, capture_output=True, text=True, check=True)


def init_repo(repo):
    repo.mkdir(parents=True, exist_ok=True)
    git(repo, "init", "-q")
    return repo


def heldout_inputs(tmp_path, prompt_text=STUB_PROMPT, commit=True):
    """Scoring and split stand-ins plus a freeze of them, inside a throwaway git
    repo under tmp_path; the freeze is committed and clean unless commit=False (D19)."""
    repo = init_repo(tmp_path / "repo")
    scoring = repo / "scoring_copy.py"
    scoring.write_text("# stand-in for auditor/scoring.py\n")
    split = repo / "split.json"
    split.write_text(json.dumps({"seed": 1, "dev": [f"D{i}" for i in range(5)],
                                 "heldout": [f"H{i}" for i in range(20)]}))
    freeze = repo / "freeze.json"
    heldout.write_freeze(freeze, prompt_text, scoring, split)
    if commit:
        git(repo, "add", "freeze.json")
        git(repo, "commit", "-q", "-m", "freeze")
    return {"phase": "heldout", "freeze_path": freeze, "scoring_path": scoring,
            "split_path": split, "prompt_text": prompt_text}


# --- reading results ------------------------------------------------------


def read_ledger(run_dir):
    path = run_dir / "ledger.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def attempts(run_dir):
    return [e for e in read_ledger(run_dir) if e["entry"] == runner.ENTRY_ATTEMPT]


def results(run_dir):
    return [e for e in read_ledger(run_dir) if e["entry"] == runner.ENTRY_RESULT]


def read_report(run_dir):
    return json.loads((run_dir / "report.json").read_text())
