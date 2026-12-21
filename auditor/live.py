"""The live-call tool: the only module allowed to import a network or
messaging library (DECISIONS D9, D20).

The request mirrors JS3's shortlist-v1 call (js3/shortlist.py, 0fb5cef):
pinned model, max_tokens 8192 (thinking is always on for this model and
counts toward it), effort "medium", and no refusal fallback, because a
fallback would silently swap the judge under test (D8, D34). The SDK's
automatic retries are off: D2 says a failed request is that slot's result.
"""
import json
from pathlib import Path

from . import judge_prompt, models, permissions
from .errors import InvalidCredentials, LiveCallRefused, MalformedReply, RequestFailed

MODEL = models.DEFAULT_JUDGE_MODEL      # "claude-opus-5-5"; other allowlisted models via model= (D38)
MAX_TOKENS = 8192
EFFORT = "medium"
TIMEOUT_SECONDS = 300.0

REPO = Path(__file__).resolve().parents[1]
FIXTURES = REPO / "fixtures"
CANDIDATE = FIXTURES / "candidate_priya_nair.json"

_client = None


class LiveReply(str):
    """The reply text, carrying response metadata for the ledger (D25)."""
    meta = None


def load_candidate():
    path = permissions.check_input_allowed(CANDIDATE, FIXTURES)
    return json.loads(path.read_text())


def build_request(posting, model=MODEL):
    """The Messages API request for one posting, built from auditor/judge_prompt.py
    and fixtures/candidate_priya_nair.json. Constructs no client (D27). Only an
    allowlisted judge model is accepted (D38); every other setting is unchanged."""
    models.check_allowed(model)
    return {"model": model, "max_tokens": MAX_TOKENS, "system": judge_prompt.SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": judge_prompt.build_user_message(posting, load_candidate())}],
            "output_config": {"effort": EFFORT}}


def _get_client():
    global _client
    if _client is None:
        import anthropic
        try:
            # The SDK resolves credentials itself; this module never reads them.
            _client = anthropic.Anthropic(max_retries=0, timeout=TIMEOUT_SECONDS)
        except anthropic.AnthropicError as e:
            raise InvalidCredentials(f"could not construct the API client: {e}") from None
    return _client


def live_judge(posting, *, mode, model=MODEL):
    """Send one posting to the real judge. Raise errors.LiveCallRefused, before
    any client is constructed, unless mode == "live" and model is allowlisted (D38)."""
    if mode != "live":
        raise LiveCallRefused(f"live call refused: mode is {mode!r}, not 'live'")
    models.check_allowed(model)
    request = build_request(posting, model=model)
    import anthropic
    client = _get_client()
    try:
        resp = client.messages.create(**request)
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as e:
        raise InvalidCredentials(f"{type(e).__name__}: {e}") from None
    except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:   # includes timeouts, 429, 5xx
        raise RequestFailed(f"{type(e).__name__}: {e}") from None
    except anthropic.AnthropicError as e:
        raise RequestFailed(f"{type(e).__name__}: {e}") from None

    text = "".join(b.text for b in resp.content if getattr(b, "type", None) == "text")
    usage = resp.usage.model_dump() if getattr(resp, "usage", None) is not None else None
    meta = {"message_id": resp.id, "served_model": resp.model, "stop_reason": resp.stop_reason,
            "usage": json.loads(json.dumps(usage, default=str)),
            "request_id": getattr(resp, "_request_id", None)}
    if resp.stop_reason != "end_turn":
        raise MalformedReply(f"stop_reason was {resp.stop_reason!r}, not 'end_turn'", raw=text, meta=meta)
    if resp.model != model:
        raise MalformedReply(f"served by {resp.model!r}, not the pinned {model!r}", raw=text, meta=meta)
    reply = LiveReply(text)
    reply.meta = meta
    return reply
