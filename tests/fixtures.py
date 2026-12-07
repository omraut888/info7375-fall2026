"""Small CONSTRUCTED test fixtures (not the evaluation set): an in-memory
source shaped like js5.source.load() output, postings shaped like JS3's
normalized postings plus JS4's meta.location."""
import copy
from datetime import datetime, timedelta, timezone

T0 = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)
FIT = ("Build retrieval-augmented generation (RAG) services in Python, evaluate LLM outputs, "
       "and maintain LangChain pipelines backed by vector databases. 1+ years of Python experience.")


def posting(id_, title="AI Engineer", loc="Boston, MA", content=FIT, board="testboard"):
    return {"board": board, "id": id_, "title": title, "content": content,
            "url": f"https://example.invalid/{board}/{id_}", "meta": {"location": loc, "workplace": None}}


def source(postings, fetched_at=T0, label="TEST", boards=("testboard",)):
    return {"label": label, "fetched_at": fetched_at.isoformat(), "boards": list(boards),
            "postings": {f"{p['board']}:{p['id']}": copy.deepcopy(p) for p in postings}}


REGISTER = {"approvers": {"live": ["om"], "rehearsal": ["claude-code"]}, "may_pause": ["om"]}


def good_three():
    return [posting(1, "AI Engineer I"), posting(2, "ML Engineer", loc="Remote, United States"),
            posting(3, "LLM Platform Engineer")]
