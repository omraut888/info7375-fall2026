"""The live-call tool: the only module allowed to import a network or
messaging library (DECISIONS D9). INTERFACE ONLY."""


MODEL = "claude-opus-5-5"


def build_request(posting):
    """The Messages API request for one posting, built from auditor/judge_prompt.py
    and fixtures/candidate_priya_nair.json. Constructs no client (D27)."""
    raise NotImplementedError


def live_judge(posting, *, mode):
    """Send one posting to the real judge. Raise errors.LiveCallRefused, before
    any client is constructed, unless mode == "live"."""
    raise NotImplementedError
