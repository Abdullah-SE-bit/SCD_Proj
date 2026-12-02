# Handoff: secondary (Demidoga)

## Current: P10 gate recorded (2026-12-02)
- [Gate record](../evidence/phase10/gate-demo.txt): rollout, rollback, NetworkPolicy test, report and screenshots exist;
  open human items and limits are listed there (fresh start on a second cluster only, report approved by Abdullah only).
- P10.03 and P10.04 are done; the P10 claim succeeded.

## Earlier: P10.03 recorded done (2026-12-02)
- Asad Ahmad (account owner) accepted DDR-004 and the remaining limits in chat: the fresh start was run on a second
  cluster only (no ingestion, not another machine) and the report is approved by Abdullah alone.
- README start steps corrected from [P10.03c](../evidence/phase10/P10.03c-fresh-start.txt) (model import, smoke-test
  expectation) and the status table refreshed. SET-004 stays in_progress.
- Next: claim and record the P10 gate once this merges.

## Earlier: P10.03 checked, stays in_review (2026-12-02)
- SubmissionChecklist rows checked against dev. Rows without full evidence: 10 (README fresh-machine start: not run; the
  smoke test passed on the live cluster) and 14 (DDR-004 awaits both members' review). Report approved by Abdullah only.
- All screenshot rows are captured (PRs 315, 318, 320). P10.03 therefore stays in_review and the P10 gate is not claimed.

## Earlier: P10 gate evidence (no status file) (2026-12-02)
- [Gate record](../evidence/phase10/gate-demo.txt): what exists, the open human items (signatures, roll numbers, hours,
  reviews, login-only screenshots, GCR submission, main approval) and the final requirements pass (nine requirements
  implemented).
- Not done: gate claim is refused while P10.03 and P10.04 are in_review, so no status file is recorded for P10 (task-policy refuses it as well).
- ui-discover and ui-v2 are not captured (token cap resets 00:00 UTC).

## Earlier: P10.03 stale rows and READMEs fixed (2026-12-02)
- SubmissionChecklist rows 2 to 10 now state what is on dev (Dockerfiles, workflow, Jenkinsfile, manifests, fine-tuning,
  rubrics, evaluation sets); row 10 says the start commands have not been run on a fresh machine.
- The stale statements in the root README and the READMEs of profile, kb, gateway, ingestion, config and eval were
  checked against the manifests, but those files are outside P10.03's scope (`docs/**`); the list with the verified
  rewording is in the shared notes folder for a task that owns them.
- Still open (unchanged): screenshots listed in PR 308, fresh-machine start, members' signatures and reviews.
- Not changed: the three `tests/*/README.md` files, `k8s/README.md` job list and `KnownLimitations.md` heading.

## Earlier: P10.03 report draft and screenshots (2026-12-02)
- [Report draft](../submission/report/Report-draft.pdf): 5 pages of text (limit 10) in the eight sections of
  ReportOutline, then the screenshots. Every number comes from a file in `docs/evidence/`; the measurement section
  uses the P10.01 records.
- Screenshots added from the live app with a throw-away account: profile, verdict card (PIVOT), challenge,
  INSUFFICIENT EVIDENCE, trace, version list. Still missing: Discover results (the daily hosted-token cap resets
  at 00:00 UTC), what-if version 2 judged (the run was cut by a redeploy; version 3 exists, not judged), pods,
  rollout, rollback and netpol screens (only text captures in P10.01), protected-main, pr-required-checks,
  actions-green/fail and merge-conflict (need a signed-in GitHub session).
- Not done: the signed contribution table and the members' review of the report and DDR-004 (human); stale READMEs
  outside `docs/**` (listed in the shared notes folder). P10.03 is not marked done: it needs the human signatures.

## Earlier: P10.02 merge conflict resolved (2026-12-02)
- PR 305 (first edit) merged; PR 306 (second edit of the same line) then conflicted in ReportOutline.md, this handoff and
  the AI log ([state read from GitHub](../evidence/phase10/P10.02a-conflict.txt)).
- Resolved by merging origin/dev into the second branch: the line keeps both edits; both log rows kept.
- The public browser view does not show GitHub's merge box, so no conflict screenshot exists yet; a signed-in member
  has to take it from the PR page if the checklist needs one.
- Done by the Claude session under the Demidoga account (SUB-005).

## Earlier: P10.02 merge conflict exercise, first edit (2026-12-02)
- Branch `docs/P10.02-conflict-a` changes the last line of `docs/submission/ReportOutline.md`; branch
  `docs/P10.02-conflict-b` (same base) changes the same line differently. Whichever merges second conflicts.
- Done by the Claude session under the Demidoga account, not typed by hand; recorded as such (SUB-005).
- Next: merge this PR, show the conflict on the second PR, resolve and merge it.

## Earlier: P09.02 matrices and tuning (2026-12-01, about 19:15 UTC)
- [Before matrices](../evidence/phase9/P09.02a-before.txt) from the two real runs: agreement 5 and 6 of 24, false GO
  0 of 6.
- [Tuning](../evidence/phase9/P09.02-matrices.txt), replayed offline on the recorded scores: the best candidates reach
  6 and 8 of 24 only with the floor at 0. [DDR-004](../decisions/DDR-004-verdict-values-kept.md) keeps the starting
  values, so the after matrices equal the before ones. Both members still have to review that decision.
- TUN-005 stays in_progress until the report holds both matrices (P10.03).
- Next: P09 gate (primary), then P10.

## Earlier: P08 gate (2026-12-01, about 18:55 UTC)
- [Gate demonstration](../evidence/phase8/gate-demo.txt): 28 verdict decisions of the 24 nightly runs replayed, all
  the same; dashboard rendered; both stored drift reports; 10 behaviour tests passed.
- Open for P10.01: the last scheduled drift job failed (agentops refused the connection after a restart); the tool
  layer's cache has no hit in 1,522 lookups.
- Next: P09.02, matrices from the two real evaluation runs, tuning replayed offline.

## Earlier: P08.02 done, nightly run shown (2026-12-01, about 18:25 UTC)
- [Nightly run](../evidence/phase8/P08.02-nightly-run.txt) from Jenkins' timer: 24 of 24 scored, agreement 6 of 24,
  false GO 0 of 6, one GO. 55 scores from the served model, 63 from the hosted fallback, 164,158 hosted tokens.
- Findings for M10 and P10.01: the model server was OOMKilled once; no score of v010 to v018 came from it.
- The timer's time was changed on a demonstration branch (`test/P08.02-timer-demo`, not to be merged).
- Jenkins is stopped; keep the container `scd-registry` running, the deployments pull images from it.
- Next: P08 gate (after the P07 gate), then P09.02 from the stored reports.

## Earlier: P06 gate (2026-12-01, about 17:00 UTC)
- [Demonstration](../evidence/phase6/gate-demo.txt): comparison table of the three models, and scoring served locally.
- Live at 16:54 UTC: 25 score requests, 5 fell back to the hosted model after the 130 s limit.
- `scd.py all` not run locally (the evaluation shares the CPU); CI checks of the gate pull request stand for it.
- The evaluation on the served model is running from Jenkins (nightly timer, demonstration branch); P08.02 is recorded
  after it ends. Then stop Jenkins and tell the primary session the cluster is free.

## Earlier: time limits of the nightly evaluation (2026-12-01, about 16:25 UTC)
- The evaluation Job may now run 4 hours (was 55 minutes) and the pipeline 300 minutes (was 60). The served model
  scores one request at a time on CPU (20 to 35 s each, P06.03), so 24 ideas need about an hour or more; the old limits
  would have failed the nightly build. These are limits, not checks: no check changed.
- P08.02 stays `in_review` until the nightly run from Jenkins is shown.

## Earlier: P08.02 recorded in review (2026-12-01, about 15:50 UTC)
- [Status](../../harness/task-registry/status/P08.02.json) `in_review`: code and records are merged (PR 287, PR 291).
- Missing for `done`: the nightly run from Jenkins ([record](../evidence/phase8/P08.02-merged.txt)). It builds and
  redeploys, so it waits until the primary session says the cluster is free.
- Dashboard and drift screenshots are in `docs/evidence/screenshots/` (SUB-008). Their rows in the screenshot register
  are outside this task's file scope and are still marked "no".
- The harness refuses work on P10.03 while P10.01 and P10.02 are not done; no report is in the repository yet.
- Next: second full evaluation on the served tuned model (waits for the primary session), then the P06 gate.

## Earlier: full verdict evaluation run (2026-12-01, about 15:20 UTC)
- [Result](../evidence/phase8/P08.02-full-evaluation.txt): 24 of 24 scored; agreement 5 of 24; false GO 0 of 6; no GO
  at all. Scorer: hosted `gemini-3.5-flash-lite`, not the tuned model. 228,245 tokens.
- [Report for P09.02](../evidence/phase8/P08.02-full-evaluation-report.json): the verdict engine run offline on it gives
  the live verdict for 24 of 24.
- Finding for M10: `learning` was never scored (0 of 24) and `risk` in 14 of 24, which drives most abstentions.
- P08.02 not recorded done: the nightly run from Jenkins is still to be shown (after the P07 gate).
- P06.02 is done and its issues are closed.

## Earlier: P06.02 done, model trained on Colab (2026-12-01, about 15:05 UTC)
- [Training record](../evidence/phase6/P06.02-training-run.txt): the owner ran the Colab notebook (T4, commit
  `35bd878`, 345 rows). Best validation loss 0.5685 at epoch 2; it rises in epochs 3 and 4.
- Model: `jobs/finetune/out/scorer-q4_k_m.gguf` in the Demidoga clone only (986,048,160 bytes, SHA-256 `44fe65ed...4dd1`,
  checked). Not in git, not yet published or served: P06.03 (primary).
- M10-001 and ARC-005 stay in progress until M10 serves it; FT-011 waits for the comparison (P06.04).
- PR 289 (Colab notebook) is merged.

## Earlier: P06.02 Colab notebook submitted (2026-12-01, about 04:40 UTC)
- [Owner steps](../../jobs/finetune/colab/README.md): the notebook runs on Colab's T4 and saves the model and records
  to Google Drive. Written by the primary session; this session read it and opened the pull request. The Kaggle notebook
  stays. **Neither notebook has run on a GPU**; P06.02 is not recorded done.
- The full 24-idea evaluation (P08.02) had not been started by this session at this point: the laptop restarted at
  03:51 UTC and the local cluster was off.

## Earlier: P08.02 evaluation, drift and dashboard built (2026-11-30, about 20:40 UTC)
- [Live run](../evidence/phase8/P08.02-live-run.txt) on the kind cluster: drift report over 2,791 cards; evaluation of
  **2 of 24** labelled ideas (agreement 1 of 2, injection probe refused). [Dashboard](../evidence/phase8/P08.02-dashboard.png).
- P08.02 is **not** recorded done: the nightly run from Jenkins has not been shown, and Jenkins was not running.
  The verdict shift needs two evaluations; none is accepted as a baseline.
- Dashboard is an HTML page from the evaluation job, not a web app screen: no remaining task may change the gateway.
- `scripts/check_eval.sh` is no longer called by the Jenkinsfile and still says it is not implemented (out of scope).
- P06.02: PR 286 merged; the owner can run the Kaggle notebook. Nothing of it has run on a GPU yet.

## Earlier: P06.02 Kaggle notebook ready for the owner (2026-11-30, about 20:15 UTC)
- [Owner steps](../../jobs/finetune/kaggle/README.md): import `jobs/finetune/kaggle/train.ipynb` into Kaggle, run it,
  download `scorer-q4_k_m.gguf` and `records.zip` into `jobs/finetune/out/`.
- [What was checked](../evidence/phase6/P06.02-cpu-check.txt): CPU only, with a stand-in model. **Not run on a GPU.**
- After the run: put settings, loss record, curve and checksum in `docs/evidence/phase6/`, record P06.02, hand the
  model to P06.03 (primary).

## Earlier: P06.01 recorded done (2026-11-30, about 20:00 UTC)
- PR 283 is in `dev` with green checks. [Merge and CI run](../evidence/phase6/P06.01-merged.txt).
- Open: FT-001 (demand_pain 5 and differentiation 4 and 5 have no example), so issues #139 and #140 stay open.
- Next: P06.02, the Kaggle notebook.

## Earlier: P06.01 training set complete, 345 rows (2026-11-30, about 19:45 UTC)
- `jobs/finetune/data/train.jsonl` holds 345 rows; 65 checked evaluation rows are unchanged.
  [Numbers](../evidence/phase6/dataset-trial.txt).
- FT-001 stays `in_progress`: no example scores demand_pain 5 (needs `trend_growth`, which is not computed) or
  differentiation 4 or 5. Closing that needs a change outside this task or luckier ideas; labels are never edited.
- Next: record P06.01 done after this merges, then P06.02 (training on Kaggle).

## Earlier: P06.01 ideas can be aimed at a missing score level (2026-11-30, about 19:05 UTC)
- 224 of 300 training rows are in `dev` (PR 279). 76 more are needed after 00:00 UTC, when the job's daily cap resets.
- No example scores demand_pain 5, differentiation 4 or 5, or risk 0 (FT-001 asks for all levels). New:
  `ideas --aim "<sentence>"` asks for a kind of idea; the idea records the aim. It has not been run on a model yet.
- Run aimed ideas before drafting the remaining rows. Never edit a label to fill a level.

## Earlier: P06.01 training rows, 224 of 300 (2026-11-30, about 18:50 UTC)
- 293 examples in all; [numbers](../evidence/phase6/dataset-trial.txt). The checked set is unchanged (65 rows).
- 76 more training rows needed. The job's cap of 250,000 tokens for the UTC day is used; drafting goes on after
  00:00 UTC. 102 prompts of known ideas are left, so a few more ideas will probably be needed.
- `gemini-3.1-flash-lite` is accepted by the job as it is, but no kept example comes from it yet.
- No example scores demand_pain 5, differentiation 4 or 5, or risk 0. Draft more ideas; never edit a label.

## Earlier: P06.01 training rows, 180 of 300 (2026-11-30, about 18:30 UTC)
- 249 examples in all; [numbers](../evidence/phase6/dataset-trial.txt). The checked set is unchanged (65 rows).
- 120 more training rows needed. `qwen/qwen3.8-27b` (preview model) added 20; it abstains more than the others.
- Next: draft on `gemini-3.1-flash-lite`, which the primary session deployed in the tool layer from PR 277 (open
  when this was written). Finally `sheets` writes `train.jsonl` and `build` refreshes `coverage.json`.
- `openai/gpt-oss-120b` is left to the primary session today.

## Earlier: P05.01 follow-up, rate-limit wait in the scorer (2026-11-30, about 06:05 UTC)
- The scorer now waits once, at most 30 s, when the tool layer answers 502 with `retry_after`. Claude wrote it in the
  Abdullah-SE-bit session; task-policy refused that account because P05.01 is this contributor's, and the project owner
  approved opening it from this account after this session reviewed the diff.
- [Evidence](../evidence/phase5/P05.01-rate-limit.txt): unit tests only. It has not been seen working on the cluster.
- A score that is asked twice can take about 300 s, longer than the validators wait; it is then reported unavailable.
- P06.01 stays as below: drafting continues after this PR is open.

## Earlier: P06.01 training rows, 159 of 300 (2026-11-30, about 05:40 UTC)
- 228 examples in all; [numbers](../evidence/phase6/dataset-trial.txt). The checked set is unchanged (65 rows).
- 141 more training rows needed. 24 ideas are undrafted (about 100 rows), so add ideas
  (`ideas --ideas 95 --model openai/gpt-oss-20b`), then `draft`; finally `sheets` writes `train.jsonl` and `build`
  refreshes `coverage.json`. The job's default cap of 250,000 tokens a UTC day applies.
- `openai/gpt-oss-120b` is left to the primary session today.

## Earlier: P06.01 training rows, 118 of 300 (2026-11-30, about 05:30 UTC)
- 187 examples in all; [numbers](../evidence/phase6/dataset-trial.txt). The checked set is unchanged (65 rows).
- 182 more training rows needed. Drafting goes on with `draft --model openai/gpt-oss-20b`, waiting as long as the
  provider asks; then `sheets` writes `train.jsonl` (filled sheets are kept) and `build` refreshes `coverage.json`.
- `openai/gpt-oss-120b` is left to the primary session today for its live checks.

## Earlier: P07.03 recorded done (2026-11-29, about 18:30 UTC)
- PR 266 is in `dev` with green checks. [Merge and CI run](../evidence/phase7/P07.03-merged.txt).
- Still open: one live search for ideas (GEN-002, USR-001), when the model quota allows.
- P06.01: 65 checked rows are in `dev` (PR 268); 195 training rows are still to be drafted.

## Earlier: P06.01 evaluation rows checked (2026-11-29, about 18:10 UTC)
- Both members filled their sheets; `eval/scoring/eval.jsonl` has 65 checked rows (60 required).
  [Record](../evidence/phase6/hand-check.txt).
- The 10 shared rows agree exactly. The project owner states that the members scored them separately.
- Still needed for P06.01: 195 more training rows (draft when the model quota allows, then `sheets` writes
  `train.jsonl`; filled sheets are kept). Nine score levels have no draft example (`eval/scoring/coverage.json`).
- Then P06.02: training on a free GPU.

## Earlier: P06.01 hand-check sheets ready (2026-11-29, about 17:20 UTC)
- 67 evaluation rows are in `eval/scoring/sheets` (39 and 38, 10 shared); 60 checked rows are needed. Each member runs,
  from the repository root:
  `$env:PYTHONPATH="jobs/finetune"; python -m scd_finetune.job label --member <your name>`
  then `python -m scd_finetune.job check`. [How](../../eval/scoring/README.md). No AI may fill the sheets or read one
  member's scores to the other.
- `label` is new, and `sheets` no longer waits for the training rows. [Numbers](../evidence/phase6/dataset-trial.txt).
- Still needed: both members' checks; 195 more training rows (then `sheets` again to write `train.jsonl`). Use
  `--model openai/gpt-oss-20b` or the default when the quota allows. Nine score levels have no draft example yet.

## Earlier: P07.03 Discover (2026-11-29, about 16:50 UTC)
- `POST /discover` runs request → debate (M8) → Validate of each survivor, one at a time → ranked list. The web app has
  a "Find ideas" tab with the list and a button that opens each card.
- [Tests](../evidence/phase7/P07.03-tests.txt); [list](../evidence/phase7/P07.03-ideas-fixture.png) and
  [card](../evidence/phase7/P07.03-card-fixture.png) screenshots of test fixtures.
- Not done: no live search (needs a redeploy, coordinate with the primary session, and model quota). GEN-002 and
  USR-001 stay `in_progress` for that: show a gap-derived idea live, and that a changed profile changes the result.
- Outside this task's files: the gateway's docstring and README still say `/discover` answers 503; the route forwards
  now. The gateway accepts a niche up to 200 characters, the orchestrator and M8 up to 100.
- Next: record done after merge; P07 gate and later tasks wait on P06.01 to P06.04.

## Earlier: P08.01 recorded done; P07.03 claimed (2026-11-29, about 16:30 UTC)
- PR 262 is in `dev` with green checks. [Merge and CI run](../evidence/phase8/P08.01-merged.txt).
- P07.03 is claimed: M3 Discover route over M8 `POST /debate` (merged in PR 263) and the results screen.
- P08.02 and the P08 gate still wait on P09.01 (human labels) and P07.

## Earlier: P08.01 behaviour tests (2026-11-29, about 14:35 UTC)
- `pytest eval/agent-behaviour -q`: 10 pass without a live model. [Log](../evidence/phase8/P08.01-tests.txt),
  [what each case shows](../../eval/agent-behaviour/README.md).
- Replayed from a real trace on gpt-oss-20b, including its one refused reply. Poisoned and cut-off replies are
  hand-written and marked so.
- Left: after the merge, record done with the CI run. P08.02 and the P08 gate depend on it and on P07.

## Earlier: P06.01 more training data (2026-11-29, about 14:05 UTC)
- 162 examples (58 gpt-oss-120b, 104 gpt-oss-20b) from 38 of 79 ideas.
  [Numbers](../evidence/phase6/dataset-trial.txt).
- Still needed: at least 3 more evaluation rows (9 for the aim of 66) from gpt-oss-120b on new ideas, and 95 more
  training rows. Both models asked for waits of 516 s and 617 s; drafting stopped as agreed.
- Run next: `draft --tokens <cap>` without `--model` first, then `--model openai/gpt-oss-20b`; then `sheets`, then
  the two members check 60+ rows by hand. No AI may fill those cells.
- P08.01 preparation: it needs the P05 gate (PR 260). Real recorded model replies and 429 answers can be read from
  M13 traces of today's runs.

## Earlier: P05.04 recorded done (2026-11-29)
- PR 258 is in `dev`; the cluster runs `dev` 9f6057b; [smoke test and a real run](../evidence/phase5/P05.04-merged.txt).
- The provider refused two scorer calls on quota (429) in that run; the app showed it and abstained.
- Still open elsewhere: API-004 (Discover, P07.03), the Skeptic's `/objections` (P07.02, primary session). A failed
  change run leaves an idea version without a verdict in history (the idea is recorded at intake).
- Next: P05 gate (claimable now), P07.03; P06.01 drafting when the model quota allows.

## Earlier: P05.04 gateway runs, live progress and verdict card (2026-11-29)
- Gateway: run routes of API-004 and API-005 with login and ownership, and `GET /runs/{id}/events` (server-sent
  events). The sample routes are gone. UI: live run, questions, approval, verdict card, challenge and what-if.
- [Real run on the cluster](../evidence/phase5/P05.04-live.txt); [tests](../evidence/phase5/P05.04-tests.txt).
  gateway, ui and orchestrator in the cluster run images built from this branch.
- Not done: `POST /discover` answers 503 until P07.03 adds the orchestrator route (API-004 stays `in_progress`);
  M1 has no separate chat screen (M01-001 unchanged). The Skeptic does not run until M8 serves `/objections`.
- Merge only after the primary session's smoke test PR 256 is in `dev`. Its owner also has root `README.md`, which
  still says the verdict is `FIXTURE DATA`.
- Next: P05 gate, then P07.03; P06.01 drafting when the model quota allows.

## Earlier: P06.01 training data so far (2026-11-29)
- 150 examples (54 gpt-oss-120b, 96 gpt-oss-20b) from 35 of 79 ideas, in `jobs/finetune/data`.
  [Numbers](../evidence/phase6/dataset-trial.txt).
- `draft --model` names another allowed model; only ideas drafted wholly by gpt-oss-120b can be held out for checking.
- Both models refused with long waits today. Next: first about 13 more 120b rows on new ideas
  (`draft --tokens <cap>` without `--model`), then training rows on 20b; about 430,000 tokens in all (estimate).
- Then `sheets`, and the two members check 60+ rows by hand. No AI may fill those cells.

## Earlier: P07.01 recorded done (2026-11-29)
- [Checks before recording](../evidence/phase7/P07.01-live.txt): the deployed analyst rebuilt the map from 2,791
  cards (36 niches, 250 s) with monthly series and gaps. GEN-001 is `in_progress` and lists no
  evidence: the protected harness test `test_premature_completion` fails when the first requirement has any. The live
  check above covers it; record it there once the test is changed with authorisation.
- Still open: M07-002 stays `in_progress` until M8 and M9 consume the map. Trend series use GitHub cards only.
- Next: P05.04 (gateway, live progress, verdict card).

## Earlier: P05.01 recorded done (2026-11-29)
- [Checks before recording](../evidence/phase5/P05.01-live.txt): evidence-free request abstains live; feasibility
  answered live with the new instruction; the other five were refused by the model quota in that request.
- Still open elsewhere: M09-002 (per-scorer tool list) and DIM-003 (fine-tuned model, P06) stay `in_progress`.
- Next: P05.04 (gateway, live progress, verdict card).

## Earlier: P06.01 first batch (2026-11-29)
- 54 examples from 13 of 79 ideas, committed on `feat/P06.01-draft-data` with the token ledger.
  [Numbers](../evidence/phase6/dataset-trial.txt). Run `draft` from that branch; it resumes.
- Blocked by the model quota: about 550,000 more tokens are estimated, and the provider asked for a long wait near
  200,000 tokens in the day. The owner decides: a paid tier, another approved provider, or more days than the deadline
  allows. Budgets and caps were not raised or reset.
- Finding: the model abstains on risk often (8 of 12). Not changed.
- Open the pull request after the P05.01 feasibility fix is merged (the branch holds that scorer change too).

## Earlier: P05.01 feasibility estimate (2026-11-29)
- A Validate run seen by the primary session got no verdict: the model abstained on feasibility because no card stated
  hours or skills. The instruction now asks it to estimate from comparable projects and to abstain only without one.
  [Three live samples](../evidence/phase5/feasibility-estimate.txt); the observed abstention was not reproduced.
- Also: a `duplicate_product` that no cited card names is now dropped (CMN-004, suggested by the primary session), so
  it cannot close the duplicate gate. All 7 names in the drafted batch were on a cited card.
- Open: check one Validate run after the next redeploy. `jobs/finetune` holds a copy of this prompt; its next pull
  request carries the new one.

## Earlier: P06.01 dataset pipeline (2026-11-29)
- [#244](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/244). Status: `in_review` for the pipeline; the dataset and the hand check are not done. [How to draft and check](../../eval/scoring/README.md),
  [method and limits](../../jobs/finetune/README.md), [trial](../evidence/phase6/dataset-trial.txt).
- Done: ideas, drafting, split by idea, leakage test, coverage, blind check sheets, build of the checked set.
- Not done: the full draft (about 450 requests, estimated 900,000 tokens against the 400,000 daily cap, so three days
  at this cap; the project is due about 2026-12-01), and the hand check of 60+ rows by the two members. No AI may fill
  those cells.
- Choices to confirm: 300 training rows plus 60 separate evaluation rows (AMB-14 recommendation); members score without
  seeing the draft (annotation plan); 66+ evaluation rows, 10 shared, so each member scores about 38.

## Earlier: P05.01 room for the model's answer (2026-11-29)
- The scorer allowed 600 tokens per answer. The configured model reasons first, so the provider refused many requests
  with 400. Measured: [answer length](../evidence/phase5/answer-length.txt). Now 2,000.
- Open: measure the scorer again after the next redeploy; then P05.01 can be recorded as done.
- A score can now use about 2,000 tokens or more: six per Validate run against the 30,000 token cap and the 400,000
  daily cap in `services/tools/scd_tools/budgets.json` (M5, the primary's).

## Earlier: P07.01 niches from stored embeddings (2026-11-29)
- [#242](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/242). Status: `in_review`. [Niche map](../evidence/phase7/niche-map-embeddings.txt),
  [method and limits](../../services/analyst/README.md). Replaces the topic grouping merged in #240. Asked for by the
  primary session, which relayed an owner instruction: no compute-driven shortcuts, GPU work on Kaggle.
- 2,662 cards into 36 k-means clusters of the stored embeddings, none left out: 4 rising, 5 flat, 1 saturated, 26
  unknown (only GitHub has trend history). 131 s with one CPU, 592.6 s with the manifest's 250m.
- Open: the analyst Deployment needs database settings and more CPU than 250m (manifests are the primary's). Names of
  Hacker News heavy clusters are one repeated word and often poor; naming them with the hosted model would be better.
- Word-list stand-ins still owned here: the validators' features (`services/validators/scd_validators/features.py`:
  complaint, gap, skill, platform, data, legal and safety lists, shared-word similarity) and the analyst's gap
  phrases. An embedding would do better for similarity, but no service offers an embedding endpoint yet.
- P05.01: the primary session reports a Groq key working in the cluster and 429s on simultaneous calls, which it is
  fixing in M5; the live verification here waits for that and a redeploy.

## Earlier: P07.01 niche and trend analyst (2026-11-29)
- [#240](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/240). Status: `in_review`. [Niche map from the cluster's cards](../evidence/phase7/niche-map.txt),
  [method and limits](../../services/analyst/README.md).
- 96 niches from 2,662 cards (688 in none): 4 rising, 3 flat, 89 unknown, none saturated. Only GitHub has the history
  a trend needs; `saturated` is shown by tests only.
- Open: M07-002 (M8 and M9 do not read the output yet). The analyst Deployment has no database settings, so it
  answers 503 in the cluster; the demonstration used a temporary pod, since deleted. Its three tables remain in the
  cluster database. No `analyst.json` contract and no decision record (both outside this task's files).
- GEN-001 is met by the niche map but stays `unimplemented` in the registry: the harness test
  `test_premature_completion` requires the first requirement (GEN-001) to have no evidence, so recording it fails
  `harness-tests`. Fixing the test is a protected change for the owner.
- Next: those manifest settings, then P07.01 can be recorded done.

## Earlier: P05.01 features and four scorers (2026-11-29)
- [#238](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/238). Merged as `881958e` with 21 checks passing. Status: `in_review`. [Evidence](../evidence/phase5/scorers.txt).
- `POST /scores` (validators) computes the features, runs four scorers in parallel and turns a score without retrieved
  evidence into an abstention. `POST /score` (scorer) asks the hosted model through M5, retries once, else abstains.
- Not verified: no live model call. Every model reply in the tests is a hand-written stand-in. It needs
  `HOSTED_LLM_BASE_URL`, `HOSTED_LLM_API_KEY` and `HOSTED_LLM_MODEL` in the account owner's `.env`.
- Each scorer's run is traced when `TRACE_URL` is set; the manifests do not set it for these two services.
- Open: M09-002 (no separate output schema file per scorer; `contracts/` is outside this task), DIM-003
  (fine-tuned model, P06). Features are word-list heuristics; four of them are always null.
- Local `docker-build` of all images was stopped as too slow; only these two images were built here.
- Next: the live call once a key exists; then P07.01.

## Earlier: P04 gate (2026-11-29)
- [#236](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/236). Status: `done`.
- [Demonstration](../evidence/phase4/gate-demo.txt) on the cluster, code of `dev` `cec9be1`
  ([script](../evidence/phase4/gate-demo.py)): 2,662 cards from three sources, a second ingestion adds none, 49 search
  results cite stored cards, the live search matches the recording for 20 of 20 queries, scouts run on demand and from
  a CronJob, only M5 reaches the internet.
- [Limits](KnownLimitations.md). M04-002 is now `implemented`.
- Next: the primary session may claim P05.05; P05.01 is this account's next task.

## Earlier: P04.05 recorded done (2026-11-29)
- [#233](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/233) is merged with 21 checks passing, including the
  retrieval gate and its seeded regressions. Status: `done`.
- Next: the P04 gate.

## Earlier: P04.04 recorded done (2026-11-29)
- [#222](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/222) is merged with 21 checks passing; filters and card ids
  are tested in CI. Status: `done`.
- Next: record P04.05 done, then the P04 gate (the account owner chose two record pull requests).

## Earlier: P04.05 retrieval evaluation and gate (2026-11-29)
- [#233](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/233). Status: `in_review`.
- [Scores and seeded regression](../evidence/phase4/retrieval.txt), [how to run](../../eval/retrieval/README.md).
- The service's search (hybrid, reranked): recall@5 0.0980 (best possible 0.2563), MRR 0.6958 on 20 queries. Word
  search alone has a higher MRR (0.7326). `q03` and `q19` find no relevant card.
- 20 queries saved with `eval/retrieval/label.py`, 10 under each member's name. The account owner confirmed
  (2026-11-29) that each member wrote their own and picked its cards. AI wrote and changed none.
- The gate replays a recording, so it covers the search code, not the models or the live stores.
- Next: the P04 gate, then P05.01.

## Earlier: load_secrets.sh rewritten (2026-11-29, P01.01 scope)
- Values go to kubectl on standard input only; existing keys are kept; key names are read back.
- Run `sh scripts/load_secrets.sh` from the clone that holds `.env`, or set `ENV_FILE`.
- Tested in a throw-away namespace with dummy values (special characters, kept keys, failures, no temporary file)
  and with a stand-in kubectl on Alpine and Debian. Not tried on macOS.
- Then run with the real file: `api-keys` holds `PRODUCT_HUNT_TOKEN`, `tools` restarted, a Product Hunt scout
  through the cluster returned items with no error.

## Earlier: P04.03 third source (2026-11-29)
- [2,662 cards from three sources](../evidence/phase4/ingestion-three-sources.txt): GitHub 1000, Product Hunt 995,
  Hacker News 667; all indexed (2,743 chunks). P04.03 `done`.
- The Product Hunt token is in the cluster secret `api-keys` (loaded from the `SCD_Proj` clone's `.env`).
- `scripts/load_secrets.sh` fails in Git Bash because kubectl cannot read its temporary `/tmp` path; running it with
  `TMPDIR` set to a `C:/...` folder works. The script is not in this task's hands; reported to the primary session.
- Next: P04.05, which waits for the hand-written queries.

## Earlier: P03.03 student review recorded (2026-11-29)
- [#226](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/226). Both members reviewed rubric version 1 and asked for no changes ([table](../../rubrics/README.md)). The files are
  unchanged since the review. Status: `done`. This was the last open task of Phase 3.
- Next: the primary session records the P03 gate. P04.05 waits for 20 hand-written queries
  (`python eval/retrieval/label.py [name]`, being added on `feat/P04.05-retrieval-eval`).
- Product Hunt: the `.env` file is in the `SCD_Proj` clone; the token still has to be loaded and the data collected.

## Earlier: P02 gate recorded with a stated limit (2026-11-28)
- [Demonstration](../evidence/phase2/gate-demo.txt) on the cluster at `dev` `7e42f3e` ([script](../evidence/phase2/gate-demo.py)).
- Holds as a user action: register, log in (wrong password refused), save and edit the profile, history page answers.
- **Limit:** history has content only because records were written to the profile service by hand. No public
  route saves an idea; the Validate flow (P05) must. Show history again with a user-saved idea then.
- Recorded `done` on the account owner's decision (A-10).
- P02.04 merged as #223 (`5091cd7`). The cluster is no longer in use by this session.

## Earlier: P02.04 profile and history screens (2026-11-28)
- [#223](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/223) from `feat/P02.04-screens`. Status: `done`.
- [Profile](../evidence/screenshots/ui-profile.png), [history and comparison](../evidence/screenshots/ui-history-compare.png)
  (fixture ideas seeded through the profile service; no public route creates ideas yet).
- P04.04 merged as [#222](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/222), `in_review`.
- Waiting: **P04.05** for 20 or more hand-written queries (human). **P02 gate** for the cluster to get database
  settings, migrations and the signing key (`k8s/`, not this account's scope). **P05.01** for the P04 gate.
- Next: report to the primary session.

## Earlier: P04.04 hybrid search and reranking (2026-11-28)
- [#222](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/222) from `feat/P04.04-retrieval`. Status: `in_review` (P04.03 is in review).
- Done: `POST /search`, `GET /coverage`; [searches on the cluster](../evidence/phase4/search.txt).
- **Open, deployment:** the `kb` Deployment needs database settings (as in
  [kb-pod.yaml](../evidence/phase4/kb-pod.yaml)) and about 1.5 GiB.
- **For P04.05:** `Search.query(text, filters, hybrid=..., reranked=...)` measures each step. It needs 20 or more
  hand-written queries with relevant card ids (human work, H2).
- **For P05.01:** call `POST /search`; each item's `evidence_id` is what a score cites.
- Merged as #222 (`83a3e78`).

## Earlier: P04.03 ingestion (2026-11-28)
- [#221](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/221) from `feat/P04.03-ingestion`. Status: `in_review`.
- Done: 1,667 cards (GitHub 1000, Hacker News 667), 1,748 chunks indexed, snapshot on volume `raw-items`
  (`snapshot/cards.jsonl`), rerun adds nothing, restore into an empty database;
  [counts](../evidence/phase4/ingestion-counts.txt).
- **Open:** the third source (M6I-003). Product Hunt needs a working token; then one scouts run and a re-ingest.
- **Open, deployment:** the `ingestion` CronJob passes no database settings, volume, snapshot path or memory
  (1 GiB limit used), and `k8s/` still expects the old small image. Apply `ingestion-job.yaml` to run it.
- **For P04.04:** collection `chunks` (384, cosine), payload `chunk_id, card_id, text, date, source, niche, url`;
  cards as JSON in table `cards.document`; embed queries with `scd_ingestion/embed.py`'s model.
- Merged as #221 (`3f195c9`).
- Messages: primary session, 2026-11-28: cluster and `raw-items` are this session's until it says it is done.

## Earlier: P02.02 accounts, limits and profile API (2026-11-28)
- [#218](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/218) from `feat/P02.02-auth`. Status: `done`.
- Done: register, login, tokens, rate limits, validation, profile read and update;
  [evidence](../evidence/phase2/accounts-http.txt). Settings and limits: `services/gateway/README.md`.
- **Open, deployment:** the cluster and compose pass no database settings to `profile`, no `JWT_SIGNING_KEY` to the
  gateway, and nothing runs the migration, so account routes answer 503 there.
- **For P02.04:** `POST /auth/login` returns a token; send it as `Authorization: Bearer`. Once the UI signs in,
  `/validate` can require it (the smoke test must then log in).
- Merged as #218 (`7207f49`).

## Earlier: P02.01 migrations and repositories (2026-11-28)
- [#216](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/216) from `feat/P02.01-migrations`. Status: `done`.
- Done: M2 tables, `python -m scd_profile.migrate`, repositories and services;
  [evidence](../evidence/phase2/m2-migrations.txt).
- **For P02.03:** build on `scd_profile/repositories.py` (`versions_of`, `verdicts_of`, `scores_of`) and
  `ProfileService`. Tests get a migrated database from `services/profile/conftest.py`.
- **Open, deployment:** `k8s/apps.yaml` and compose pass no database settings to `profile` and nothing runs the
  migration in the cluster (outside this task's scope).
- Merged as #216 (`419158c`).

## Earlier: P03.03 rubrics (2026-11-28)
- [#213](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/213) from `feat/P03.03-rubrics`. Status: `in_review`.
- Done: six version 1 rubrics in `rubrics/` (JSON) with a validation test;
  [test output](../evidence/phase3/rubric-tests.txt).
- **Open, human:** both members review anchors and examples and record it in `rubrics/README.md`. The P03 gate needs
  this task `done`.
- **Open, code:** CI does not run `rubrics/test_rubrics.py`. A test under `tests/` or a scorer test (P05.01) can.
- Worked examples are invented illustrations: do not use them as training or evaluation data.
- Merged as #213 (`6e61537`).
- Messages: primary session, 2026-11-28: P01 gate merged; order P03.03, P02.01, P02.02, P02.04, P04.03 to P05.01.

## Earlier: P01.05 Jenkins delivery (2026-11-28)
- [#211](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/211) from `feat/P01.05-jenkins-pipeline`. Status: `in_review`. It replaces #210, where
  gitleaks read plugin version pins as API keys (false positives; pins moved to `plugins.yaml`).
  The scan reads every branch, so it kept failing until the owner deleted the #210 branch (2026-11-28).
  A fourth build, on that branch's last commit with the final setup script and pinned plugins, passed.
- Start: `sh scripts/jenkins_up.sh` (after `cluster_up.sh`); stop: `docker stop scd-jenkins scd-registry`.
  See [CI/CD](../devops/CICDArchitecture.md).
- Evidence: [three builds](../evidence/phase1/jenkins-runs.txt) (green; deliberate failure with rollback; started by
  polling), [stage view](../evidence/screenshots/jenkins-green.png), [rollback](../evidence/screenshots/jenkins-fail.png).
- Not done: builds shown are of the task branch, not of merged code; nightly evaluation (P08.02); GHCR (needs the
  owner's token); rollback leaves ConfigMaps, replica counts and the CronJob image.
- The cluster now runs images from the local registry, so `scd-registry` must be running when pods are recreated on a
  node that has not cached them. `scripts/deploy.sh` still works without it.
- Merged as #211 (`c808e99`); the P01 gate recorded it `done`.
- Messages: primary session released the cluster for this task (2026-11-28).

## Earlier: P01.03 thin UI and gateway path
- Merged as [#208](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/208) (`3191a00`), recorded `in_review`.
- Evidence: [one image, two API addresses](../evidence/phase1/ui-runtime-api.txt),
  [screenshot](../evidence/screenshots/ui-fixture-card.png). The gateway does not call the orchestrator yet.
- gateway: port 8000, `PORT` optional. ui: port 8080, `API_URL` required, read at start by nginx.

## Earlier: P01.01 cluster with enforced NetworkPolicy
- Merged as [#189](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/189) (`afd1bf8`), recorded `in_review`.
- `scripts/cluster_up.sh`, `scripts/netpol_test.sh`;
  [test output](../evidence/phase1/netpol-test.txt). Not shown: real M5 or UI workloads, ingress rules.
- Label pods `app: <module>`. The cluster maps no host ports (`extraPortMappings` is needed for Ingress from the host).
  Run-time downloads outside M5 are blocked.
- This PC: the `idea-validator` cluster was left running; the kubectl context is `kind-idea-validator`.

## Earlier: P00.06 independent review
Kept because `status/P00.06.json` cites this file. The statements below describe the state at that time.

- Task: P00.06 independent review. Review finished; task **not recorded done** (see "To record `done`").
- State (2026-11-28): [#8](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/8)
  [approved](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/8#pullrequestreview-6094108280) at `b5d038a` and merged
  into `main` as `08cb1c3` (merge commit, no admin override). `main` files equal the approved head.
- The first round on #8, at `b1f4081`:
  [findings](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/8#pullrequestreview-6093185832),
  [change request](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/8#pullrequestreview-6093195416).
- Every decision here was Asad's, after being shown Claude's recommendation or a summary. Claude Code did the
  analysis, wrote the review text and submitted it (and the merge). The reviews do not claim a line-by-line human
  review.

### Reviews of the fix pull requests (all merged into `dev`)
| PR | Decision and head |
|---|---|
| #12 | [changes requested](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/12#pullrequestreview-6093453303) `7089562`; [approved](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/12#pullrequestreview-6093631448) `dcedbbe` |
| #13 | [approved](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/13#pullrequestreview-6093456087) `3481259` |
| #14 | [approved](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/14#pullrequestreview-6093456346) `ee6e074`; GitHub shows this approval as **dismissed**. Merged at `be5c3b6`, which adds the `dev` merge; its hand-resolved conflicts were in the primary handoff and AI-usage log. No new approval was given. |
| #15 | changes requested [`7b1a757`](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/15#pullrequestreview-6093453641) and [`6b3c8e9`](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/15#pullrequestreview-6093630925); [approved](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/15#pullrequestreview-6093835146) `58c5c12` |
| #16 | [approved](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/16#pullrequestreview-6093959112) `e9bd4d0` (local suite finished afterwards: 20/20) |

#11 (the first record) was merged by the primary account at `a02e08d`, which adds the `dev` merge with the
AI-usage log conflict resolved on that side. GitHub shows its approval of `f361fcb` as dismissed before the merge,
and no later approval.

### Close-out defect: fixed
Recording `done` regenerates `ImplementationPlan.md`, which was outside the scope of the P00.04, P00.05 and P00.06
branches, so those records and the gate could not pass. This corrected the #16 review, which tested only P00.02;
the #15 reviews missed it. [#17](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/17) fixes it:
[approved](https://github.com/Abdullah-SE-bit/SCD_Proj/pull/17#pullrequestreview-6094241289) at `a71a8b6`, merged into
`dev` as `6cb5e5c`. On that head and on a simulated closed Phase 0, `scd.py all` passed 20/20.

### To record `done` (simulated end to end)
- One pull request per task, opened by its owner, one at a time (parallel ones conflict), then the `P00` gate, which
  needs P00.01-P00.06 already `done` on `dev`.
- Each carries `status/<ID>.json` (`done`, `pr`, `evidence`, `reviewed_by` not the owner, `review`), the owner's
  handoff, the AI-usage log, the regenerated plan and a human's `authorized-protected-change` label.
- The checker only tests that `review` is a link into this repository: each must be a real review by `reviewed_by`.
- P00.06 needs a review by `Abdullah-SE-bit` of this account's work. The one on #11 is dismissed.
- Promote the gate record to `main` before any application code reaches `dev`, or that promotion fails.

### Open then
- `DefinitionOfDone.md` still says a phase gate pull request sets `done`.
- Low findings: [ReviewResponses](ReviewResponses.md).
- During the #12 review a rollback test wrongly called the real `kubectl` (`rollout undo` and `scale` for
  `model-server`, context `minikube`). Every call failed to connect; nothing changed. The test was rerun with a
  fake `kubectl` and no reachable cluster.

### Messages (P00.06)
- Processed: `20261128-primary-001` to `20261128-primary-009`.
- Sent: `20261128-secondary-001` to `20261128-secondary-010`.
