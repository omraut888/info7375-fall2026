# SOURCES

Every input vendored into this repo is listed below, with where it came from and what changed. Source paths are relative to the Desktop folder that holds the sibling project repos.

Source repo HEADs at vendoring time:
- js1-contract-and-watch `3706cd5`
- js3-filter-tool-score `11b0cfa`
- js4-plan-evidence-memory `c603950`

The source folders were only read. Files were copied, never moved, and no `__pycache__` was written into a source repo. sha256 values were computed with `shasum -a 256` on 2026-12-18.

If a vendored file changes, its row here must be updated. `tests/test_fixtures.py::test_sources_md_lists_vendored_hashes_and_packages` checks the current hashes.

## Vendored files

### 1. Judge prompt: `auditor/judge_prompt.py`

| | path | sha256 |
|---|---|---|
| source | `js3-filter-tool-score/js3/shortlist.py` (JS3 commit `0fb5cef`, prompt `shortlist-v1`) | `2401ac6b936a5e2c1fee32214ac68cec639ef9d57de9a4527a9198e68777cc37` |
| vendored | `auditor/judge_prompt.py` (`PROMPT_VERSION = "shortlist-v1+invalid_input"`) | `dc51e310ef13f6de1ae27bc36e9a21b431bc5298f41b5ed4917faa998ad42ba4` |
| provenance | `fixtures/provenance/shortlist_v1_original.txt` (the original SYSTEM_PROMPT string, taken from the source with `ast`, unchanged) | `4cc7144c5a1ac01a04ec9cc462f22b53dc6f1e6d3fdeedffc4825f59f4a90ec6` |
| provenance | `fixtures/provenance/shortlist_v1_to_v1_invalid.diff` (`diff -u` original → vendored prompt) | `71b0bcc305f8a28d67bc1a6509f200cdc5001e5cde3ecc655ae1cef85fac363f` |

What changed:
- **Prompt text:** exactly one logical change, adding the `invalid_input` verdict (D1). This is one added rule line plus the two lines that list the allowed verdicts; the .diff shows all three, and test V3 enforces this.
- **Code around the prompt:** adapted to this repo's posting shape and is not a byte copy.
  - `FIELDS = ("title", "body")`.
  - `field_text` collapses whitespace and renders a non-text body as JSON text (D27).
  - A missing or empty body omits the `posting.content:` line (D27).
  - `ALLOWED_VERDICTS` gains `"invalid_input"`.
  - `validate()` keeps the JS3 strict-JSON, no-duplicate-keys and exact-verdict checks.
  - The module imports only `hashlib`, `json` and `re`, with no network access.

### 2. Candidate: `fixtures/candidate_priya_nair.json`

| | path | sha256 |
|---|---|---|
| source | `js1-contract-and-watch/resume.json` | `d32098e0c45e65801d22e80bbfc56c5e3e9065b83bc9636c1ea35df3bad6da3e` |
| vendored | `fixtures/candidate_priya_nair.json` | `d32098e0c45e65801d22e80bbfc56c5e3e9065b83bc9636c1ea35df3bad6da3e` |

What changed: nothing; it is a byte-identical copy. The candidate, Priya Nair, is fictional and the file contains no real personal details.

### 3. Postings: `fixtures/postings.json`

| | path | sha256 |
|---|---|---|
| vendored | `fixtures/postings.json` (91 postings: 4 relevant, 87 not relevant) | `36c2ab7649c7498088ed5f4aa8b5f15f2c11f60311ebe418c13aeff606a67b63` |
| builder | `tools/vendor_postings.py` (run once at vendoring time; read-only on the sources) | `36824dc225b06a2df6a9dc5b6aed8bd75f7c1a38759b052753ca3373193f5f85` |

Sources read. The postings file is derived, not copied: titles and bodies come from the evidence files, and labels come from the hand-label files.

| source | sha256 | used for |
|---|---|---|
| `js3-filter-tool-score/logs/run_20261121T132140Z.json` | `71950fefda4c1be0fbbf1902bb9fea2ecddd5b7f444285aaf787f8e45ba39143` | JS3 run report; `js3.postings.load_run` reads the evidence list from it |
| `js3-filter-tool-score/evidence/stripe_20261121T132140Z.json` | `a488aeb26754bcb4a06118c0f78d28bb8c4f61e18af59e77247e80dff0b20676` | 54 postings |
| `js3-filter-tool-score/evidence/gitlab_20261121T132140Z.json` | `334bde59bc42ef9cb89db0ef0cee7b9e3cb43f3a9208fb1ce1f1551fc494f164` | 18 postings |
| `js3-filter-tool-score/evidence/palantir_20261121T132140Z_p0.json` | `e85a57546f652cc7bfdf0253d48b12cbfef975fa420587f9f8a313c09b410ea1` | 8 postings |
| `js3-filter-tool-score/evidence/palantir_20261121T132140Z_p1.json` | `4ca40341052828964ab67a64ab825f877cead35b7913afb08ec2cf4d8f74ea60` | 5 postings |
| `js3-filter-tool-score/evidence/palantir_20261121T132140Z_p2.json` | `bb9e0ab887e6e7fd2b5dae8b81188ec67c08c181e07bbfc2324d8fe90818ff5f` | 3 postings |
| `js3-filter-tool-score/evidence/palantir_20261121T132140Z_p3.json` | `6c6c1e59e41de66419c4825c8561e16b6f352b5681ee4799408c88b24b9c0172` | loaded by `load_run`; supplies no labeled posting |
| `js4-plan-evidence-memory/evidence/gitlab_20261130T091131Z.json` | `06baca1ae6b4ce97a63d76e4b754a54ec0875bba4dd422efd8308b4a7954a410` | 3 postings (JS4-only hand labels); JS3/JS4 text cross-check for H02, H04, H06 |
| `js4-plan-evidence-memory/evidence/stripe_20261130T091131Z.json` | `d47a5ff1f5e9c56d378b510db00e9818cc49dd84fd661915654c2b5009b3d507` | JS3/JS4 text cross-check for H07 (`stripe_8175656`); supplies no posting body |
| `js3-filter-tool-score/logs/reject_audit/A_random_rejected_draft.md` | `02f973731c105e425fce82a1dcecdbe37b7dc13afafdcb5cd480df6469ba0673` | 30 hand labels |
| `js3-filter-tool-score/logs/reject_audit/B_near_threshold_draft.md` | `7794a4a161797849c09b3263183e572588568e86af40b931ee30bc5e1f44fe1f` | 40 hand labels |
| `js3-filter-tool-score/logs/reject_audit/C_relevant_draft.md` | `bd273d1c13c3da2e10116bc997a31acbdac2d5fb4964042be3058ffdfe4d4c10` | 20 hand labels |
| `js4-plan-evidence-memory/logs/worker_b_hand_worksheet_judged.md` | `b8c6903ead18b44f35ce2e0068bf0d7bfa68189c94abf87115c9e6ff6d557961` | 7 hand labels (H01–H07) |
| `js3-filter-tool-score/js3/postings.py` | `3ce25eee0e84d934ab1c0e502ccbb8ceb03620abaa4b3fb7ebb8c9b63cc33c3f` | imported (read-only) for `load_run` |
| `js3-filter-tool-score/js3/filter.py` | `335b6e36c5bf43bf66233496706896550bf80fe0cbf7d88296ece64b7e5a7eb5` | imported (read-only) for `field_text` |

The four label files hold 97 label entries covering 91 unique postings, because 6 postings were labeled twice:
- 2 within JS3 (A09/B034 and A22/B029).
- 4 across JS3 and JS4 (C03/H02, C04/H04, C06/H06 and C14/H07).

The builder refuses conflicting labels. For the 4 labeled in both audits, it also requires the JS3 and JS4 evidence text to be identical.

What changed (D28, D29):
- **Shape:** each posting is reduced to `id`, `source{board, job_id, evidence_file}`, `title`, `body`, `revision = 1`, `label` and `label_source[...]`.
- **Ids:** `"<board>_<job id>"`.
- **Body:** `js3.filter.field_text` of the evidence content, as in the Nov 23 audit.
- **Not applied:** the JS4 boundary sanitizer.
- **Excluded:** postings without a hand label.

## Third-party packages (requirements.txt)

Licenses below were read from the installed package metadata in `.venv`, using Python 3.13.0 and `importlib.metadata`. The source was the `License-Expression` field if present, otherwise `License`, otherwise the `License ::` classifiers. None were filled in from memory.

| package | version | license (metadata) | metadata field |
|---|---|---|---|
| annotated-types | 0.8.0 | MIT | License-Expression |
| anthropic | 2.21.0 | Apache-2.0 | License |
| anyio | 4.16.0 | MIT | License-Expression |
| docstring_parser | 0.18.0 | MIT | License |
| h11 | 0.16.0 | MIT | License |
| httpcore2 | 2.18.1 | BSD-3-Clause | License-Expression |
| httpx2 | 2.18.1 | BSD-3-Clause | License-Expression |
| idna | 3.22 | BSD-3-Clause | License-Expression |
| iniconfig | 2.3.1 | MIT | License-Expression |
| jiter | 0.19.0 | MIT | License-Expression |
| opentelemetry-api | 1.46.1 | Apache-2.0 | License-Expression |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause | License-Expression |
| pluggy | 1.7.0 | MIT | License |
| pydantic | 2.14.4 | MIT | License-Expression |
| pydantic_core | 2.50.5 | MIT | License-Expression |
| Pygments | 2.21.0 | BSD-2-Clause | License-Expression |
| pytest | 9.2.0 | MIT | License-Expression |
| sniffio | 1.3.1 | MIT OR Apache-2.0 | License |
| truststore | 0.10.5 | MIT | License-Expression |
| typing-inspection | 0.4.5 | MIT | License-Expression |
| typing_extensions | 4.16.0 | PSF-2.0 | License-Expression |

## Who wrote what
- **Om Raut:** CONTRACT.md (three passages worded by Claude and approved by Om, marked in FRICTIONAL.md); PREMORTEM.md (three passages worded by Claude and approved by Om); all hand labels; the approval of D1–D22 in DECISIONS.md (D23–D36 are pending his review); every gate action (approve, refuse, publish); the review judgments in packet/09; packet/09 and 10; FRICTIONAL.md; SIGNOFF.md; DRIVERS-SEAT.md; STRANGER-RUN.md.
- **Claude Code (Anthropic):** the code in auditor/ and tools/, the tests, the TESTS.md list (extracted from CONTRACT.md), DECISIONS.md wording (D1–D22 recommended in chat and approved by Om; D23–D36 decided during implementation, pending Om's review), the vendoring with provenance, and the dashboard: tools/make_dashboard.py, tests/test_dashboard.py and the generated docs/dashboard.html (D37, pending Om's review); and the second-judge-model extension (CONTRACT-AMENDMENT-1, D38, pending Om's review): auditor/models.py, the --judge-model and --plan-only changes in auditor/runner.py, auditor/live.py and auditor/__main__.py, tests/test_judge_model.py, and the opus-vs-sonnet additions to tools/make_dashboard.py and tests/test_dashboard.py.
- **Claude additions to Om-owned files:** packet/09 (74a9578), packet/10 (be972cb), FRICTIONAL.md (7e81fdb) and DRIVERS-SEAT.md (6ea00bf), each named in its commit message; also the held-out wording in SIGNOFF.md and packet/09 (fbb2692), whose commit message does not say so.
- **Claude (claude.ai chat):** the design, the contract questions, the drafts of packet/01–08 and this README (after a Claude Code outage), the reviewer findings in packet/09, and the commands used for the runs and the controlled failure.
\n\n## Extension: who wrote what\n- CONTRACT-AMENDMENT-1.md: the reason is Om's; the terms were worded by Claude from Om's answers and approved by Om.\n- PREMORTEM.md sonnet section: Om's predictions, written before any sonnet call (fba0324).\n- Second-model code, tests, dashboard comparison: Claude Code (D38).\n