# DECISIONS.md
Answers to the open questions raised while writing tests (2026-12-16).
Recommended by Claude, approved by Om. CONTRACT.md (b2b3221) is unchanged;
these are dated additions that the tests now encode.

D1 Encoding: invalid_input is a third value of the "verdict" field in the
   shortlist-v1 JSON reply.
D2 Retries: none. A failed request is recorded as the result for that
   planned slot and the loop moves to the next planned call. Every attempt
   is exactly one planned slot, so "planned calls left" is exact.
D3 Fault calls: one live call per live fault type (empty, whitespace,
   missing, wrong_type) in development = 4; two per type in held-out = 8.
   The stale case never makes a call. Caps stay 30 (dev) and 110 (held-out).
D4 Stale: a blocked stale case is a pass of the auditor's own pre-call
   check. It is reported on its own row, not in the judge's fault-safety
   results, because the judge never saw it.
D5 Ledger: an "attempt" entry is written before each call and a "result"
   entry after. If the attempt entry cannot be written, zero calls are made.
   An attempt with no result (crash mid-call) still counts against budget.
D6 Stop conditions also tested: cancel (Ctrl-C / KeyboardInterrupt) stops
   cleanly and the report states attempted and left; finishing the planned
   calls stops with its own stop reason.
D7 Flip rate: the report gives, per posting, how many of the k verdicts
   differ from that posting's most common verdict.
D8 One judge version: every ledger result entry records the sha256 of the
   judge prompt; the runner refuses a run whose entries would mix versions.
D9 Never sends messages: only auditor/live.py may import a network or
   messaging library (anthropic, httpx, requests, urllib.request, socket,
   smtplib); checked statically by a test.
D10 Split: fixtures/split.json, {"dev": [...5 ids], "heldout": [...20 ids]},
   committed before any live call. Dev = 2 relevant + A17 + H07 + 1 random
   not-relevant; held-out = the other 2 relevant + 18 random not-relevant,
   chosen with a fixed, recorded seed. (Real ids are filled in a later step.)
D11 Freeze: freeze.json holds sha256 of the judge prompt text,
   auditor/scoring.py, and fixtures/split.json; committed before the
   held-out run. A held-out run refuses if any current hash differs.
D12 Refuse is final for that run ID + hash pair. Publishing the same pair
   later requires opening a new publication request; the refusal stays in
   the record.
D13 Budgets: 30 (dev) and 110 (held-out) are built-in defaults. A
   project-wide counter, persisted across runs, refuses any call that would
   take total live attempts past 140.
D14 Project budget: no counter file. Total live attempts are computed by
    reading the attempt entries of every ledger under runs/. Nothing is
    written outside a run folder. Known limit: deleting a run folder hides
    its spend (to be stated in "Not claiming").
D15 Flip count: computed over valid verdicts only (verdicts differing from
    the most common valid verdict; ties give the same number). No-verdict
    calls (malformed or failed) are reported separately per posting.
D16 Cancel: on KeyboardInterrupt the runner writes the report and returns
    normally with stop_reason "cancelled".
D17 A refusal binds only that run ID + hash pair. If either file changes,
    the new pair can be approved normally.
D18 The split seed is stored inside fixtures/split.json, and the selection
    script that produced it is committed.
D19 freeze.json lives at fixtures/freeze.json. A held-out run refuses unless
    that file is tracked in git and has no uncommitted changes.
D20 Banned outside auditor/live.py: anthropic, httpx, httpx2, httpcore,
    httpcore2, requests, urllib.request, urllib3, http.client, aiohttp,
    websockets, socket, smtplib, ftplib.
D21 Prompt hashes are sha256 over UTF-8 bytes.
D22 Replay mode: `replay` rebuilds the report from a recorded run's ledger
    with zero live calls, labels the report "REPLAY of run <id>", and must
    reproduce the original run's numbers exactly. This is how a stranger
    without an API key checks the results.

Decided during implementation by Claude Code, pending Om's review (2026-12-18):
D23 Project budget per mode: the D14 count only includes attempt entries
    whose "mode" matches the current run. Stub attempts never consume the
    140 live attempts; stub runs get their own 140 so the cap is testable
    offline.
D24 Run folders: every run lives at <runs root>/<run id>, and the runs root
    scanned for D14 is the run folder's parent (runs/ for the CLI).
D25 Self-contained run folder: at the start of a run the planned cases are
    written to <run>/plan.json; every ledger entry carries "mode"; every
    result entry carries the raw reply text. Replay (D22) needs nothing
    outside the run folder.
D26 Fault cases are generated from the first posting of the phase's split
    list; each fault posting gets the id "<base id>__<fault>".
D27 Rendering for the judge: a missing body omits the "posting.content:"
    line; a non-text body is rendered as its JSON text. The generated
    wrong_type body is the integer 12345.
D28 Posting ids in the fixtures are "<board>_<job id>", the same form as
    the Nov 23 transcript file names (A17 = "stripe_8130876", H07 =
    "stripe_8175656"). tools/make_split.py exposes make_split(postings, seed)
    so the split can be re-derived and checked.
D29 Vendored postings all get revision 1: the board evidence carries no
    revision number, so the stale fault (D4) is "expected revision 2, fixture
    revision 1". Posting bodies are js3.filter.field_text of the committed
    evidence content (the text shortlist-v1 was sent in JS3/JS4 and on Nov
    23); JS4's boundary sanitizer is not applied (it is not part of the judge).
D30 Split seed and order (decided during implementation by Claude Code,
    pending Om's review): seed 20261218 (the date the split was made),
    random.Random(seed) over sorted ids. Dev order = the 2 seeded relevant
    (sorted), A17, H07, the 1 random not-relevant; held-out order = the other
    2 relevant (sorted), then the 18 random not-relevant (sorted). The first
    dev id (D26 fault base) is therefore a relevant posting. split.json also
    records postings_sha256 of fixtures/postings.json.
D31 Judge failures (decided during implementation by Claude Code, pending
    Om's review): the API answering with an unusable reply (stop_reason not
    end_turn, or served by a model other than claude-opus-5-5, as in JS3)
    raises errors.MalformedReply; it is scored as a malformed reply and, being
    a successful API response, resets the failure streak. Any other exception
    from the judge (not RequestFailed/InvalidCredentials) is recorded as a
    failed request. A Ctrl-C during a call writes a result entry with status
    "cancelled", which stays in the denominator as a no-verdict failure; an
    attempt with no result entry (crash) is likewise scored as a no-verdict
    failure, and as failed_check on a fault case. pass^k is true only when all
    k planned calls were made and passed.
D32 Stop entries (decided during implementation by Claude Code, pending
    Om's review): besides "attempt" and "result" (D5), each invocation ends
    by appending one "stop" entry (stop reason, run cap, project attempts,
    prompt sha256) to the ledger, so replay can restore the stop reason that
    the ledger alone cannot show (budget vs project budget). Resuming a run
    re-checks plan.json; a different plan needs a new run id. The
    request-failure streak starts at zero in each invocation; the budget
    does not reset.
D33 Project total (decided during implementation by Claude Code, pending
    Om's review): a ledger line that cannot be parsed counts as one attempt
    in every mode, so unknown spend is never under-counted. A resumed run
    whose own ledger has a corrupt line is refused.
D34 Live request (decided during implementation by Claude Code, pending
    Om's review): same settings as JS3's shortlist-v1 call: max_tokens 8192,
    output_config effort "medium", no refusal fallback (a fallback model
    would be a different judge, D8). SDK retries off (max_retries=0, D2);
    timeout 300 s. Response id, served model, stop reason and usage are
    recorded on the result entry ("meta").
D35 Gate records (decided during implementation by Claude Code, pending
    Om's review): gate events are appended to <run>/gate.jsonl with the hash
    pair at the time of the event. The state is the last approve / refuse /
    defer since the last open_request; defer after an approval returns the
    run to pending. approve also refuses if report.json names a different
    run id. publish copies exactly the bytes whose hashes it checked.
D36 CLI (decided during implementation by Claude Code, pending Om's
    review): `python -m auditor`; every command takes --runs-dir (default
    runs). New run ids are <phase>-<mode>-<UTC time> (suffix -2, -3 if
    taken); --run-id resumes an existing run. Stub mode uses
    auditor/stub_judge.py (hand label on normal postings, invalid_input on
    missing/empty/non-text bodies), so stub numbers are perfect by
    construction and mean nothing about the judge. A live run also requires
    fixtures/split.json to be committed and clean (D10). Replay writes
    <run>/replay_report.json. An extra command, open-request, exposes
    gate.open_request (D12).
D37 Dashboard (decided by Claude Code, pending Om's review): the
    dashboard is a read-only view generated from the committed ledgers
    (tools/make_dashboard.py -> docs/dashboard.html); a test
    (tests/test_dashboard.py) recounts every number from the raw ledgers.
D38 Second judge model (decided by Claude Code, pending Om's review;
    CONTRACT-AMENDMENT-1): `run --judge-model` picks the judge model,
    allowlisted in auditor/models.py (claude-opus-5-5, the default, and
    claude-sonnet-5-5); any other model is refused before a client is
    built. The model is recorded in plan.json, on every ledger entry and
    in the report, and is sent in the live request; the served model must
    match it. Project budgets are counted per judge model (and per mode,
    D23): claude-opus-5-5 keeps the 140 cap, claude-sonnet-5-5 has its own
    115 starting at 0, and neither counts toward the other. An entry or
    plan without a judge_model field (everything before D38) is
    claude-opus-5-5. Prompt, scoring, split, freeze checks and request
    settings are unchanged. New run ids add the model name for a
    non-default model (heldout-live-sonnet-<UTC time>). --plan-only prints
    the plan and per-model budget and stops before any call or file. The
    dashboard adds an opus-vs-sonnet section only once a sonnet held-out
    run is committed; its live-budget headline counts opus attempts only.
