# 08 — Artifact

The artifact is the gated agent: `js5/` (screen, proposal, approvals, gate,
deliver, CLI), its tests, and tonight's real proposal.

## The real proposal

`p-20261207T233506Z-5ddf5aa2`, digest `5ddf5aa2…34dd4e`, two postings
([APPROVAL.md section 8](../APPROVAL.md "quote: **Digest to approve:** `5ddf5aa2cabcd945669d112a8229f4d0ae4878ccc766c0cee22c65df8d34dd4e`")),
screened from 1,316
([logs/10](../logs/10_real_proposal.txt "quote: items 2, needs_decision 0, deferred 0, skipped 1314")).

## How Om would use it

```
python3 -B -m js5.cli show p-20261207T233506Z-5ddf5aa2          # read the exact text
python3 -B -m js5.cli approve p-20261207T233506Z-5ddf5aa2 --digest <the digest you read> --as om --mode live
python3 -B -m js5.cli execute p-20261207T233506Z-5ddf5aa2 --mode live   # today: DEFER (stale source)
```

The approve step refuses any digest other than the proposal's
([js5/cli.py](../js5/cli.py "quote: does not match this proposal's content")).
Tonight the execute step would DEFER, and the honest next step is a person
authorizing a live re-check, then a new proposal.

## What a delivery looks like

The one rehearsal delivery
([outbox/rehearsal/delivery_5ddf5aa2cabc.md](../outbox/rehearsal/delivery_5ddf5aa2cabc.md "quote: re-verified against: `CONSTRUCTED-unchanged`"))
states its approval, its digest, the source it was built from and the
source it was re-verified against. It was made once; the repeat refused
([logs/13](../logs/13_rehearsal_execute_once.txt "quote: GATE EXIT: REFUSE  (mode rehearsal, now 2026-12-07T23:38:13+00:00)")).

Full reproduction commands are in the README.
