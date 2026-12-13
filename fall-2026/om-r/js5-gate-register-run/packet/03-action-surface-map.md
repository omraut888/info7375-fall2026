# 03 — Action-surface map

Every action the agent family can take, from JS1 to JS5, who can trigger it
and what stands in the way. JS1's own comparison of *where* a judgment runs
is [JS1 ACTION-SURFACE.md](../../js1-contract-and-watch/ACTION-SURFACE.md "quote: One question, one posting, three surfaces.").

| Action | Where it lives | Who triggers it | What stands in the way |
|---|---|---|---|
| Fetch a board | JS2's loop (used by JS3, JS4) | the person running the command | JS2's host allow-list and new-board approval ([JS2 GATE.md](../../js2-loop-tools-diff/GATE.md "quote: every board in the run list was attempted, and the budget was not exceeded.")); **JS5 never fetches** |
| Call Claude | JS3's shortlist judge, JS4's authorization judge | Om only, with his key | the `[key]` tag; none tonight ([FRICTIONAL.md entry 1](../FRICTIONAL.md "quote: no board API either")) |
| Write project files (`state/`, `logs/`, `evidence/`) | every project | the agent | JS2's write policy in JS2–JS4; in JS5, ordinary file writes inside this repo |
| Screen and propose | `js5/screen.py`, `js5/proposal.py` | the agent | none needed: a proposal changes nothing outside `state/` |
| Approve | `js5/approvals.py`, `js5.cli approve` | `om` (live), `claude-code` (rehearsal only) | the CLI refuses a digest that is not the proposal's ([js5/cli.py](../js5/cli.py "quote: Approve only the digest you were shown.")) |
| Revoke / pause | `js5.cli revoke`, `js5.cli pause` | `om`; `claude-code` may revoke only its own rehearsal approvals | [REGISTER.md section 2](../REGISTER.md "quote: | `claude-code` | no | yes | no | own rehearsal approvals only |") |
| **Deliver the shortlist** | `js5/deliver.py`, only via `gate.execute` | the agent, **only on EXECUTE** | the whole predicate ([APPROVAL.md section 2](../APPROVAL.md "quote: An approval **counts** for a given proposal and execution mode only if **all**")) |
| Apply, email, message, scrape, store others' data | nowhere | nobody | the never-list, enforced in code ([REGISTER.md section 3](../REGISTER.md "quote: ## 3. Never-list: things the agent may never do")) |

**What changed in JS5:** the first action whose effect reaches a person
(Priya reading a shortlist) now sits behind a human approval bound to
content. Everything above it was already bounded by JS2's permissions.
