# Handoff: primary (Abdullah-SE-bit)

- Current task: Phase 0 close-out.
- State: foundation on `main` (`08cb1c3`). Rules A-06 and A-07 are in force (#19, #20). P00.01 to P00.06 and the
  P00 gate are recorded `done` by the gate pull request.
- Next: promotion `dev` → `main`, approved by the `Demidoga` account owner. Then stop: Phase 1 needs the project
  owner's authorisation and the decisions in `PendingDecisions.md`.
- Final promotion #22: `main` still judges with the earlier rules, so each record now names its review.
- Rules: no review into `dev`; merge conflict-free pull requests; review only into `main`.
- Processed message ids: 20261128-secondary-001 to 20261128-secondary-010.
- Correction: the P00.01 record cited the #16 approval, which did not review that task; it now cites #8.
- Correction: the P00.04 record now cites the #15 approval of the harness fixes instead of the one-line #17.
- Owner removed the authorization label requirement.

## P01.02 (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/166)
- Done: 12 service and 3 job skeletons, one image each; probes and image rules tested.
- Not done: `gateway` and `ui` (P01.03); readiness has no dependencies yet; module requirements are not audited.
- Decision: standard-library services (`services/README.md`); decision record due with the P01 gate.
- The harness replan was dropped: the existing registry stays; issues follow it.
- Next: P01.04 once P01.01, P01.02 and P01.03 are merged.

## P01.04 (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/209)
- Done: everything deploys with `scripts/deploy.sh`; smoke test passes and fails when a service is removed; compose
  data stores, gateway and UI start. Recorded `in_review`.
- Not done: measured requests and limits, `rollout undo` demonstration, second-machine walkthrough.
- Cluster `idea-validator` is running; namespace `ingress` holds Traefik.
- Open question to the owner: `CLAUDE.md` still asks for a label on `done` records.
- Next: P01.05 (secondary), then the P01 gate.

## P01 gate
- Demonstrated on `dev` c808e99: smoke test, network policies, browser card (`docs/evidence/screenshots/p01-gate-verdict-card.png`), Jenkins build 5.
- P01.01 to P01.05 recorded `done`. The browser showed fixture data only; nothing is evaluated yet.
- Open: nightly evaluation, measured resources, rollback demonstration on `dev`, second-machine walkthrough.
- Jenkins is stopped. Next: Phase 2 (P02.01) and Phase 3 (P03.01, P03.03).

## P03.01 (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/214)
- Done: gates, score, confidence, thresholds, floor, abstention, `/verdict`, rules ConfigMap shown live.
- Not done: sensitivity, challenge, what-if (P03.02). Gate facts wait for the scorers (P05.01).

## P04.01 (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/215)
- Done: `/fetch` and `/llm`; egress proven on the cluster.
- Not done: no live model call (needs the API key and model name in `.env`, then `scripts/load_secrets.sh`).

## P03.02 (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/217)
- Done: challenge adjustments, sensitivity, suggestions, `/whatif`; worked example reproduced.
- Open: AMB-24 (flip count) for the instructor; applying a suggestion arrives with the run workflow.

## P04.02 (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/219)
- Done: three connectors, on demand and CronJob; live run 679 Hacker News and 1000 GitHub items.
- Open: Product Hunt needs `PRODUCT_HUNT_TOKEN` in `.env`, then `scripts/load_secrets.sh` and one more run. Recorded
  `in_review` until then. Deployment wiring for profile database settings and the gateway signing key is still open.

## P02.03 (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/220)
- Done: history, versions, comparison, cache with visible hits.
- Open: cluster wiring for profile database, Redis, migrations and gateway signing key (no unblocked task covers
  `k8s/`); not run against real Redis or PostgreSQL.

## Cluster wiring fix (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/224)
- Accounts, profile, history, cache and search work on the cluster (`docs/evidence/P01.04-wiring.txt`).
- The notes in the profile, kb and ingestion READMEs saying `k8s/` passes no settings are now out of date.
- The scheduled ingestion CronJob has not been run on its own.

## P03 gate (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/228)
- Demonstrated on the cluster (`docs/evidence/phase3/gate-demo.txt`). Both members reviewed rubric version 1 (#226).
- Open: AMB-24 for the instructor. Next for this account: P09.01.

## P04.02 done (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/230)
- All three sources fetched through M5.

## Secrets script fix (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/229)
- Fixed the Windows path. Incident: a test overwrote the cluster secret `api-keys` with a dummy
  `PRODUCT_HUNT_TOKEN`; reload with `sh scripts/load_secrets.sh` before restarting `tools`.

## P09.01 started (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/231)
- Ready for the members: `eval/verdict/README.md`. The task waits for both sheets and the settled set.
- The cluster secret `api-keys` was restored by the Demidoga session after the test accident noted above.

## P05.05 (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/237)
- Done: trace API, client in every service, replay of verdict decisions, local demonstration.
- Open: cluster wiring (`TRACE_URL`, `TRACE_DIR` with a volume); orchestrator records and replayers (P05.02).

## P05.06 (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/239)
- Done: each cap tested; pause with approve and decline; tool-layer hard caps; version registry.
- Open: the run workflow must use `Budget` (P05.02); caps are unmeasured; evaluation on a new version (P08.02).

## P05.02 (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/241)
- Done: Validate runs in `services/orchestrator` (routes in its README). All 20 harness checks passed locally.
- Real run (orchestrator, validators, scorer and verdict from this branch; cluster knowledge base and M5 `/llm` with
  `openai/gpt-oss-120b`): finished in 14.1 s as `INSUFFICIENT_EVIDENCE`. demand_pain, feasibility and risk were
  scored; the provider answered 429 (retry after a few seconds) to later calls. Fix next in `services/tools` (P04.01).
- Not done: Skeptic (P07.02) and critic (P05.03) are not built; gateway, live progress and card screen are P05.04;
  Discover (M03-001) is P07.03; cluster images are older than this code.
- Deviation to report: the clarifying check runs after scoring, because M11 needs scores to simulate (AMB-12).

## P05.02 (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/241)
- Done: Validate runs in `services/orchestrator` (routes in its README). All 20 harness checks passed locally.
- Real run (orchestrator, validators, scorer and verdict from this branch; cluster knowledge base and M5 `/llm` with
  `openai/gpt-oss-120b`): two runs ended `INSUFFICIENT_EVIDENCE` after 14.1 s and 24.1 s, with three and two of six
  dimensions scored. The provider answers 429 (retry after a few seconds) when calls arrive together, so the rest
  abstained. Fix next in `services/tools` (P04.01). Evidence: `docs/evidence/phase5/P05.02-real-run.txt`.
- Not done: Skeptic (P07.02) and critic (P05.03) are not built; gateway, live progress and card screen are P05.04;
  Discover (M03-001) is P07.03; cluster images are older than this code.
- Deviation to report: the clarifying check runs after scoring, because M11 needs scores to simulate (AMB-12).

## P04.01 follow-up: wait out the provider rate limit
- Done: `services/tools` waits as long as the provider asks, at most 40 s and 6 tries per call, then answers 502 with `retry_after`.
- Live (cluster, 600-token replies, before PR 243): one run scored 6 of 6; a run a minute later scored 4 of 6, two calls still refused after about 40 s. Evidence: `docs/evidence/phase5/live-cluster-run.txt`.
- Not measured yet: the same with the 2,000-token replies of PR 243, which reserve more of the free tier's per-minute quota.

## P01.04 follow-up: analyst database, tracing and trace storage
- Done: the analyst gets `POSTGRES_*` and one CPU; tools, scouts, kb, analyst, profile, validators and orchestrator get `TRACE_URL`; agentops keeps traces on the `agentops-traces` volume.
- Live: `GET /niches` answered 200 (2662 cards, 36 niches); a run stored 22 trace records and its verdict replayed to the same answer (`docs/evidence/phase5/live-cluster-run.txt`).
- With the 2,000-token scorer replies, one run made six model calls, all answered, 11,749 tokens, 34.3 s; feasibility abstained by the model's choice, so the verdict was `INSUFFICIENT_EVIDENCE` (`docs/evidence/phase5/live-cluster-run-2000.txt`).

## P05.03 (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/247)
- Done: `services/critic` serves `/check`, `/challenge` and `/input` (routes in its README).
- Real call (`docs/evidence/phase5/P05.03-real-check.txt`): a stated claim was supported, an unrelated one was not,
  and a claim carrying instructions was refused without the model.
- Not done: the orchestrator calls `/input` in a follow-up; the gateway and screen for Challenge are P05.04; a
  scorer's `duplicate_product` is not yet checked against the evidence (CMN-004, services/validators or scorer).
- Deviation to report: the budget approval gate (M12-004) is in the orchestrator, which holds the run's budget.

## P05.06 follow-up: daily token cap raised to 600,000
- The owner approved 600,000 tokens a day (all models together) on 2026-11-29. Per-run caps are unchanged.
- The count is in M5's memory: it starts again when the tools pod restarts, so batch jobs keep their own ledger.

## P05.02 follow-up: input rail at intake
- Done: intake checks the idea, title and claims with M12 `/input`; refused input ends the run with the reason, and an unreachable rail ends it too.
- Run once in the cluster (`docs/evidence/phase5/live-cluster-run-3.txt`): the critic received the input checks and the run passed them. Three of six model calls were refused (429, retry after 316 to 426 s), most likely the daily quota of `openai/gpt-oss-120b`, so the new feasibility instruction (PR 248) is still not seen working in the cluster.

## P04.01 follow-up: three allowed Groq models
- Done: `/llm` takes an optional `model` (`openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`); without it the configured model answers. In a first test a few minutes earlier all three answered; in the recorded one the two gpt-oss models answered and qwen was refused (429, no `retry_after`) (`docs/evidence/phase5/three-models.txt`). Do not rely on qwen.
- Not shown: that their daily quotas are independent. Groq's limits page lists limits per model; the drafting run will show it.
- Unchanged: the project's own cap of 400,000 tokens a day covers all models together. Raising it needs the owner.
- Dataset drafting: record which model wrote each example and keep `openai/gpt-oss-120b` for the examples to be hand-checked. qwen is a preview model on Groq.

## P01.04 follow-up: smoke test no longer needs the fixture routes
- Done: `scripts/smoke_test.sh` checks `GET /api/health` through the ingress; `SMOKE_EXPECT` still makes a failing run. Passing and failing output: `docs/evidence/phase5/smoke-health.txt`.
- README still describes the fixture verdict; update it when P05.04 is merged.

## P05 (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/260)
- Done: Phase 5 demonstrated (`docs/evidence/phase5/gate-demo.txt`): six of six dimensions scored with cited evidence,
  verdict NO-GO from M11, history saved, decision replayed to the same answer.
- The run used `openai/gpt-oss-20b` (set on the tools deployment, then restored); `openai/gpt-oss-120b` was over its
  quota (`gate-demo-attempt1.txt`).
- Open: the Skeptic does not run until P07.02 adds `/objections`.

## P07.02 (https://github.com/Abdullah-SE-bit/SCD_Proj/pull/263)
- Done: `services/ideation` serves `/debate` and `/objections` (README there). A caller of `/debate` must allow
  several minutes.
- Real run (`docs/evidence/phase7/P07.02-live.txt`): three rounds, 15 model calls, 17,571 tokens, 139.6 s, one idea
  kept and three dropped, on `qwen/qwen3.8-27b`; the two gpt-oss models were over quota.
- Not done: Discover workflow and screen (P07.03); `TRACE_URL` for the deployed ideation service (P01.04 manifests);
  a deployed run on the configured model.

## P01.04 follow-up: README status and tracing for ideation and critic
- Done: README says what works and what is not built; ideation and critic send traces. Cluster redeployed at 0cd9bbe (dev b9c5968 plus this change) and the smoke test passed (`docs/evidence/phase5/redeploy-smoke.txt`).

## P04.01 follow-up: cut-off JSON answers (2026-11-30)
- The first live Discover run failed: the provider answers 400 in JSON mode when max_tokens (reasoning included) cuts the answer off.
- M5 now repeats such a request once with 4096 output tokens and charges the refused attempt to the run and day budgets.
- Second live run finished (docs/evidence/phase7/P07.02-discover-live.txt). Open: scorers give up on a rate limit M5 could not wait out, and the orchestrator does not count tokens against its run budget.

## P05.06 follow-up: run token budget (2026-11-30)
- The orchestrator now reads each run's tokens and cost from M13 after every step and asks for approval before scoring, the challenge round, the debate or Discover's idea checks would pass the run budget.
- Live: one idea check showed 6717 tokens, equal to the traced use (docs/evidence/phase5/P05.06-run-tokens.txt). The approval pause on tokens is test-covered only.
- M5's refused, repeated attempts are charged by M5 but not traced, so a run's count can be slightly low.

## P05.05 follow-up: traces from every module (2026-11-30)
- gateway, scorer, verdict, the input rail (allowed inputs too) and profile writes now record under the run id; a test fails if a service records nothing or has no TRACE_URL on the cluster.
- Live: one Validate run left 39 records from ten services and its replay reproduced the decision (docs/evidence/phase5/P05.05-all-modules-live.txt). Five dimensions abstained because the provider rate limit asked for 10 to 20 minutes.
- Discover's ideation and analyst records were not part of that run.

## P01.04 follow-up: trace address for gateway, scorer and verdict (2026-11-30)
- gateway, scorer and verdict now get TRACE_URL from app-config, as the other services do. Without it their trace records (P05.05 follow-up) are not sent.
- No network policy change: calls inside the namespace are already allowed.

## P00.05 follow-up: GEMINI_API_KEY in the key names (2026-11-30)
- load_secrets.sh copies GEMINI_API_KEY from .env into the cluster secret, and .env.example lists the name.
- The deployment reads it after the P04.01 Gemini follow-up is merged and applied.

## P04.01 follow-up: Google Gemini as a second provider (2026-11-30)
- M5 sends gemini- models to Google with GEMINI_API_KEY and all others to Groq with HOSTED_LLM_API_KEY. A key never goes to the other provider.
- Live: gemini-3.5-flash-lite and gemini-3.1-flash-lite answered valid JSON and one Validate run finished in 20 s (docs/evidence/phase4/P04.01-gemini-live.txt). Gemma did not answer JSON and was left out. Scoring quality and Google's rate-limit reply are untested. The cluster's configured model is unchanged.
- Google's unpaid terms let it use and review what is sent: use made-up ideas and profiles.
- jobs/finetune may name gemini-3.1-flash-lite once this is deployed.

## P04.01 follow-up: wait for Google's rate limit (2026-11-30)
- Google's 429 has no retry-after header; M5 now reads retryDelay from the body, adds a second and waits as it does for Groq.
- Live: Discover on gemini-3.5-flash-lite finished in 60 s with all 29 model calls answered (docs/evidence/phase4/P04.01-gemini-wait.txt).
- Open: the learning dimension often abstains on this model (scorer prompt, P05.01); a daily-limit refusal is untested.

## Model switch to Gemini (2026-11-30)
- The owner chose gemini-3.5-flash-lite as the app's model. It is a setting in `.env` and the cluster secret, not in the repository; M5's answer confirmed the model after the restart.
- Drafting names gemini-3.1-flash-lite so the app keeps its own 500 requests a day.
- Earlier live evidence in this repository was made with Groq models and stays as recorded.

## P09.01: verdict labels made together (2026-12-01)
- The owner reported that the two members labelled the 24 verdict ideas together; the two sheets were identical.
- They are recorded as joint labels, with no agreement figure (docs/decisions/DDR-003-joint-verdict-labels.md).
- The members filled the case types; `eval/verdict/labels.jsonl` holds 24 records: clear_go 8, clear_no_go 5,
  borderline 8, thin_evidence 3 (docs/evidence/phase9/P09.01-labels.txt).
- All four case types of TUN-001 are present. The project's own aim of 6 per type is not met for clear_no_go and
  thin_evidence; the owner decides whether to add ideas.

## P09.01 recorded done (2026-12-01)
- PR 282 is in dev with green checks (docs/evidence/phase9/P09.01-merged.txt).
- Labels are joint, no agreement figure (DDR-003); 24 ideas: clear_go 8, clear_no_go 5, borderline 8, thin_evidence 3.
- P08.02 can be claimed. P09.02 and the P09 gate still wait on the P08 gate.

## P04.01 follow-up: the daily token count survives restarts (2026-12-01)
- M5 kept the day count in memory, so each restart gave a new budget; traces showed 623,381 tokens on 2026-11-30 against 600,000.
- It is now a file on the tools-budget volume (BUDGET_FILE). Live check: docs/evidence/phase4/P04.01-day-budget.txt.
- A probe file /budget/probe.json is left on that volume; it is not read by M5.
- Run budgets are still in memory.

## P06.03: the fine-tuned model serves, with a hosted fallback (2026-12-01)
- model-server (llama.cpp, k8s/model.yaml) serves scorer-q4_k_m.gguf; import it once with `sh k8s/import_model.sh <file>`.
- The scorer asks it first (MODEL_URL) and falls back to the hosted model when unreachable, too slow (130 s) or twice invalid.
- Live: 6 of 6 from the served model; with the server off, 6 of 6 by fallback (docs/evidence/phase6/P06.03-serving.txt).
- One score takes 20 to 35 s on CPU and requests queue: under load some scores will fall back.
- metrics-server v0.8.0 was installed by hand; P10.01 adds it to cluster_up.sh. Recorded in_review; the P06 gate records done.

## P06.04: base, fine-tuned and hosted compared (2026-12-01)
- 65 hand-checked rows, each model once: mean absolute error base 2.36, fine-tuned 1.14, hosted 0.82; within 1 point 39 %, 62 %, 73 %.
- The fine-tuned model is as slow as the base one on CPU (16 s a score; hosted 2 s) and never abstains.
- Failure case ft005:competition and the limits: eval/scoring/README.md. Recorded in_review; the P06 gate records done.

## P06.03: recorded done (2026-12-01)
- Merged by PR 292 with 21 checks (docs/evidence/phase6/P06.03-merged.txt). The scorer tests pass on dev.

## P06.04: recorded done (2026-12-01)
- Merged by PR 295 with 21 checks (docs/evidence/phase6/P06.04-merged.txt). The evaluation tests pass on dev.

## P07: gate passed (2026-12-01)
- One live Discover run: 3 ranked gap-based ideas with cards (one GO, two INSUFFICIENT_EVIDENCE), 827 s, 51,577 hosted tokens (docs/evidence/phase7/gate-demo.txt).
- model-server was OOMKilled once during the nightly evaluation (limit 2500Mi): P10.01 sets its cache and limit.
- M07-002 and GEN-001 stay in_progress.

## P09 gate recorded
P09 gate recorded done on docs/P09-gate. Matrices unchanged because DDR-004 keeps T_go 70, T_no 50, floor 1.5. DDR-004 still awaits both members' review (said so in the evidence). Next for me: P10.01 (measured limits, HPA, load test, rollout/rollback captures). P10.02 and P10.03 are unblocked for Demidoga once this merges.

## P10.01 measured limits, autoscaler, load test
P10.01 done on feat/P10.01-measured-limits (PR to follow). Live cluster runs the new manifests with images 82a54b8. Gateway scaled 1 to 4 under /health load (51,703 of 51,704 ok). Model server held 1,938 MiB after 8 real calls (limit 2,500 MiB), no restart. SUB-006 stays in progress: the captures are text; screenshots are for P10.03. Failed CronJob pods (scouts, ingestion, drift) from earlier days are still listed; not investigated here.

## P10.04 contribution table and viva notes
P10.04 in_review: ContributionTable.md (155 vs 145 commits, 52/48 not the planned 65/35, stated plainly) and VivaNotes.md. Unsigned: roll numbers, hours and both signatures are the members' (SUB-010 and COL-003 stay in_progress). Both accounts have push access.

## Rendered captures for the screenshot register
Screenshot register: pods, rollout-rollback, netpol, load test, retrieval, ft-compare are rendered images (labelled as renderings). Still missing real screen grabs: protected-main, pr-required-checks, merge-conflict, actions-green/fail (GitHub login), ui-discover (token cap), ui-v2.

## Roll numbers in the contribution table
ContributionTable.md now has both roll numbers. Still blank and the members' own: hours and both signatures (SUB-010 stays in_progress, P10.04 stays in_review).

## P10.04 done: table signed by the members
P10.04 done. Contribution table carries roll numbers, hours and signatures entered by the members (not AI). SUB-010 implemented. The P10 gate (issue 202) can now be claimed once P10.03 is done.

## ui-discover screenshot
ui-discover.png captured from a real run on the cluster. Still without an image: ui-v2 and the GitHub-login pages (protected-main, pr-required-checks, merge-conflict, actions-green/fail). Docker Desktop and the kind node had stopped after a restart and were started again.
The members added protected-main.png themselves (their own capture); it is in this PR with their register edit.

## Merge-conflict and green-run screenshots
merge-conflict.png and actions-green.png are the members' own captures. Demo PR 317 (conflict plus failing lint) exists only for the members' screenshots and is to be deleted by them; never merge it. Still without an image: pr-required-checks.png, actions-fail.png (members taking them from PR 317).

## actions-fail and pr-required-checks screenshots
All GitHub-page screenshots are in (protected-main, pr-required-checks, merge-conflict, actions-green, actions-fail), taken by the members. Report approved by Abdullah Adnan in chat on 2026-12-02 (issue 195 closed); Asad's approval is his own. Only ui-v2 was still open.

## ui-v2 screenshot
ui-v2.png captured from a real run. Screenshot register is now complete. The port-forward on 8080 and the test account on the local cluster are still there.

## Fresh-start README check, DDR-004 acceptance
Fresh-start check done and recorded with its failures stated. README corrected. DDR-004: accepted by Abdullah, awaiting Asad. Not run: ingestion/scouts on the fresh cluster, another machine. The working cluster idea-validator was paused for the test and is running again; the test cluster is deleted.

## Report rewritten, black and white (P10.04)
The report prose was edited with the humanizer rules (github.com/blader/humanizer, v4.0.0), keeping every figure and claim; the page styling is black and white, and the screenshots are shown in grayscale. Stale notes were corrected: DDR status, the screenshot list (all 22 now included with one-line captions), the matrix column headings, and the members' names and roll numbers. The text is 6 pages (limit 10); screenshots follow and are not counted. Source: docs/submission/report/report.html; the PDF was printed from it with headless Chrome. The report is still approved by Abdullah Adnan only.
