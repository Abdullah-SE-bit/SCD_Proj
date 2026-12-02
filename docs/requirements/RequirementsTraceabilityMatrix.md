# Requirements traceability matrix

Generated. Source requirement → module → phase → task → test → evidence.

| Requirement | Source | Module | Phase | Tasks | Test | Evidence | Status |
|---|---|---|---|---|---|---|---|
| GEN-001 | Description p1 | M7 | P07 | P07.01 | e2e | docs/evidence/phase7/niche-map.txt | implemented |
| GEN-002 | Description p1 | M8 | P07 | P07.03 | e2e | docs/evidence/phase7/gate-demo.txt, services/orchestrator/scd_orchestrator/discover.py | implemented |
| GEN-003 | Description p1 | M11 | P05 | P05.04 | e2e | services/ui/src/VerdictCard.test.tsx, tests/e2e/test_e2e_validate.py, docs/evidence/phase5/P05.04-live.txt, docs/evidence/phase5/P05.04-merged.txt | implemented |
| GEN-004 | Description p1 | M14 | P10 | P10 | demo | none yet | unimplemented |
| GEN-005 | Description p1 | M14 | P10 | P10 | inspection | none yet | unimplemented |
| GEN-006 | Description p1 | M14 | P01 | P01.02 | demo | none yet | in_progress |
| COL-001 | Description p1 | M14 | P10 | P10.04 | git-history | none yet | unimplemented |
| COL-002 | Description p1 | M14 | P00, P10 | P00.06, P10.04 | git-history | none yet | unimplemented |
| COL-003 | Description p1 | M14 | P10 | P10.04 | viva | docs/submission/VivaNotes.md | in_progress |
| DOC-001 | Description p1 | M14 | P00 | P00.04 | inspection | none yet | unimplemented |
| DAT-001 | Description p1 | M5 | P04 | P04.01 | test | services/tools/scd_tools/sources.json, services/tools/test_tools_politeness.py | implemented |
| SEC-001 | Description p1 | M5 | P02 | P02.02 | inspection | none yet | in_progress |
| SEC-002 | Description p1 | M14 | P00, P10 | P00.04, P10.03 | ci | none yet | unimplemented |
| USR-001 | Description p2 | M2 | P07 | P07.03 | e2e | services/orchestrator/test_orchestrator_discover.py, docs/evidence/phase7/P07.03-tests.txt | in_progress |
| USR-002 | Description p2 | M8 | P07 | P07.03 | e2e | tests/e2e/test_e2e_validate.py, services/ui/src/App.test.tsx, docs/evidence/phase7/P07.03-ideas-fixture.png, docs/evidence/phase7/P07.03-tests.txt, docs/evidence/phase7/P07.03-merged.txt | implemented |
| USR-003 | Description p2 | M1 | P05 | P05.04 | e2e | services/gateway/test_gateway_runs.py, services/ui/src/App.test.tsx, tests/e2e/test_e2e_validate.py, docs/evidence/phase5/P05.04-live.txt, docs/evidence/phase5/P05.04-merged.txt | implemented |
| USR-004 | Description p2 | M3 | P05 | P05.02 | e2e | none yet | in_progress |
| USR-005 | Description p2 | M3 | P05 | P05.02 | e2e | none yet | in_progress |
| USR-006 | Description p2 | M1 | P05 | P05.04 | component | services/ui/src/VerdictCard.test.tsx, tests/e2e/test_e2e_validate.py, docs/evidence/phase5/P05.04-live.txt, docs/evidence/phase5/P05.04-card-fixture.png, docs/evidence/phase5/P05.04-merged.txt | implemented |
| USR-007 | Description p2 | M11 | P05 | P05.04 | e2e | services/ui/src/App.test.tsx, tests/e2e/test_e2e_validate.py, docs/evidence/phase5/P05.04-live.txt | implemented |
| USR-008 | Description p2 | M12 | P05 | P05.03 | e2e | tests/integration/test_challenge_and_approval.py, docs/evidence/screenshots/ui-challenge.png | implemented |
| USR-009 | Description p2 | M2 | P02 | P02.03 | e2e | services/profile/test_profile_history.py, services/profile/test_profile_compare.py, services/gateway/test_gateway_history.py | implemented |
| USR-010 | Description p2 | M1 | P05 | P05.04 | e2e | services/ui/src/VerdictCard.test.tsx, tests/e2e/test_e2e_validate.py | implemented |
| USR-011 | Description p2 | M11 | P03, P07 | P03.02, P07 | test | services/verdict/test_verdict_suggest.py | implemented |
| ARC-001 | Description p2 | M1 | P01 | P01.03 | test | none yet | in_progress |
| ARC-002 | Description p2 | M3 | P05 | P05.02 | inspection | none yet | in_progress |
| ARC-003 | Description p2 | M6 | P04 | P04.04 | inspection | none yet | in_progress |
| ARC-004 | Description p2 | M11 | P05 | P05.02 | inspection | none yet | in_progress |
| ARC-005 | Description p2 | M10 | P06 | P06.02 | inspection | docs/evidence/phase6/P06.02-training-run.txt, docs/evidence/phase6/P06.03-serving.txt, k8s/model.yaml | implemented |
| ARC-006 | Description p2 | M13 | P05 | P05.05 | test | none yet | in_progress |
| ARC-007 | Description p2 | M5 | P04 | P04.01 | infra-test | docs/evidence/phase4-egress.txt | implemented |
| DSC-001 | Description p3 | M8 | P07 | P07.02 | test | services/ideation/scd_ideation/material.py, services/ideation/test_ideation_roles.py, services/ideation/test_ideation_debate.py | implemented |
| DSC-002 | Description p3 | M8 | P07 | P07.02 | test | services/ideation/scd_ideation/debate.py, services/ideation/test_ideation_debate.py | implemented |
| DSC-003 | Description p3 | M8 | P07 | P07.02 | test | services/ideation/scd_ideation/debate.py, services/ideation/test_ideation_debate.py | implemented |
| DSC-004 | Description p3 | M3 | P07 | P07.03 | e2e | services/orchestrator/scd_orchestrator/discover.py, services/orchestrator/test_orchestrator_discover.py, tests/e2e/test_e2e_validate.py, docs/evidence/phase7/P07.03-tests.txt, docs/evidence/phase7/P07.03-merged.txt | implemented |
| VAL-001 | Description p3 | M3 | P05 | P05.02 | test | services/orchestrator/scd_orchestrator/intake.py, services/orchestrator/test_orchestrator_intake.py | implemented |
| VAL-002 | Description p3 | M3 | P05 | P05.02 | test | services/orchestrator/scd_orchestrator/evidence.py, services/orchestrator/test_orchestrator_evidence.py | implemented |
| VAL-003 | Description p3 | M9 | P05 | P05.01 | test | docs/evidence/phase5/scorers.txt, services/validators/test_validators.py, docs/evidence/phase5/P05.01-live.txt | implemented |
| VAL-004 | Description p3 | M7 | P05 | P05.01 | unit | docs/evidence/phase5/scorers.txt, services/validators/test_validators.py, docs/evidence/phase5/P05.01-live.txt | implemented |
| VAL-005 | Description p3 | M3 | P05 | P05.02 | test | docs/evidence/screenshots/trace.png | implemented |
| VAL-006 | Description p3 | M11 | P05 | P05.02, P05 | test | services/orchestrator/scd_orchestrator/steps.py, services/orchestrator/test_orchestrator_validate.py | implemented |
| M01-001 | Description p3 | M1 | P02 | P02.04 | e2e | none yet | in_progress |
| M01-002 | Description p3 | M1 | P01 | P01.03 | test | docs/evidence/phase1/ui-runtime-api.txt, services/ui/nginx/default.conf.template | implemented |
| M01-003 | Description p3 | M1 | P02 | P02.02 | test | docs/evidence/phase2/accounts-http.txt, services/gateway/test_gateway_auth.py | implemented |
| M01-004 | Description p3 | M1 | P02 | P02.04 | ci | services/ui/src/App.test.tsx, services/ui/src/VerdictCard.test.tsx | implemented |
| M02-001 | Description p3 | M2 | P02 | P02.01 | integration | none yet | in_progress |
| M02-002 | Description p3 | M2 | P02 | P02.01 | integration | docs/evidence/phase2/m2-migrations.txt | implemented |
| M02-003 | Description p3 | M2 | P02 | P02.03 | unit | services/profile/test_profile_cache.py | implemented |
| M02-004 | Description p3 | M2 | P02 | P02.03 | test | services/profile/test_profile_cache.py, services/gateway/test_gateway_history.py | implemented |
| M02-005 | Description p3 | M2 | P02 | P02.01 | inspection | none yet | in_progress |
| M03-001 | Description p3 | M3 | P05 | P05.02 | unit | services/orchestrator/test_orchestrator_machine.py | implemented |
| M03-002 | Description p3 | M3 | P05 | P05.02 | test | services/orchestrator/scd_orchestrator/clients.py, services/orchestrator/test_orchestrator_scorers.py | implemented |
| M03-003 | Description p3 | M3 | P05 | P05.02 | test | services/orchestrator/scd_orchestrator/flow.py, services/orchestrator/test_orchestrator_approval.py | implemented |
| M03-004 | Description p3 | M3 | P05 | P05.02 | test | services/orchestrator/scd_orchestrator/flow.py, services/orchestrator/test_orchestrator_validate.py | implemented |
| M03-005 | Description p3 | M3 | P05 | P05.02 | test | services/orchestrator/scd_orchestrator/machine.py, services/orchestrator/test_orchestrator_machine.py | implemented |
| M04-001 | Description p3 | M4 | P04 | P04.02 | integration | docs/evidence/phase4-scouts.txt | implemented |
| M04-002 | Description p3 | M4 | P04 | P04.02 | demo | docs/evidence/phase4/gate-demo.txt, docs/evidence/phase4-scouts.txt | implemented |
| M04-003 | Description p3 | M4 | P04 | P04.02 | test | docs/evidence/phase4-scouts.txt, services/scouts/test_scouts_run.py | implemented |
| M05-001 | Description p3 | M5 | P04 | P04.01 | test | services/tools/test_tools_fetch.py, services/tools/test_tools_politeness.py | implemented |
| M05-002 | Description p3 | M5 | P04 | P04.01 | security-test | tests/security/test_poisoned_page.py | implemented |
| M05-003 | Description p3 | M5 | P04 | P04.01 | infra-test | docs/evidence/phase4-egress.txt | implemented |
| M06-001 | Description p3 | M6 | P04 | P04.04 | test | docs/evidence/phase4/search.txt, services/kb/test_kb_search.py | implemented |
| M06-002 | Description p3 | M6 | P04 | P04.04 | eval | docs/evidence/phase4/retrieval.txt, eval/retrieval/test_retrieval_gate.py, eval/retrieval/results.json | implemented |
| M06-003 | Description p3 | M6 | P04 | P04.04 | test | docs/evidence/phase4/search.txt, services/kb/test_kb_search.py | implemented |
| M06-004 | Description p3 | M6 | P04 | P04.04 | test | docs/evidence/phase4/search.txt, services/kb/test_kb_search.py | implemented |
| M06-005 | Description p3 | M6 | P04 | P04.04 | test | docs/evidence/phase4/search.txt, services/kb/test_kb_search.py | implemented |
| M06-006 | Description p3 | M6 | P04 | P04.05 | eval | docs/evidence/phase4/retrieval.txt, eval/retrieval/test_retrieval_gate.py, eval/retrieval/queries.jsonl, eval/retrieval/results.json | implemented |
| M6I-001 | Description p4 | M6i | P04 | P04.03 | integration | docs/evidence/phase4/ingestion-counts.txt, jobs/ingestion/test_ingestion_job.py | implemented |
| M6I-002 | Description p4 | M6i | P04 | P04.03 | test | docs/evidence/phase4/ingestion-counts.txt | implemented |
| M6I-003 | Description p4 | M6i | P04 | P04.03, P04 | measurement | docs/evidence/phase4/ingestion-three-sources.txt | implemented |
| M07-001 | Description p4 | M7 | P07 | P07.01 | test | docs/evidence/phase7/niche-map.txt, services/analyst/test_analyst.py, docs/evidence/phase7/niche-map-embeddings.txt, docs/evidence/phase7/P07.01-live.txt | implemented |
| M07-002 | Description p4 | M7 | P07 | P07.01 | integration | docs/evidence/phase7/niche-map.txt, services/analyst/test_analyst.py, docs/evidence/phase7/niche-map-embeddings.txt | in_progress |
| M08-001 | Description p4 | M8 | P07 | P07.02 | test | services/ideation/scd_ideation/roles.py, services/ideation/test_ideation_debate.py, docs/evidence/phase7/P07.02-live.txt | implemented |
| M08-002 | Description p4 | M8 | P07 | P07.02 | test | services/ideation/scd_ideation/debate.py, services/ideation/test_ideation_debate.py | implemented |
| M09-001 | Description p4 | M9 | P05 | P05.01 | test | docs/evidence/phase5/scorers.txt, services/validators/test_validators.py, docs/evidence/phase5/P05.01-live.txt | implemented |
| M09-002 | Description p4 | M9 | P05 | P05.01 | inspection | services/validators/test_validators.py | in_progress |
| M09-003 | Description p4 | M9 | P05 | P05.01 | test | docs/evidence/phase5/scorers.txt, services/validators/test_validators.py, docs/evidence/phase5/P05.01-live.txt | implemented |
| M09-004 | Description p4 | M9 | P05 | P05.01 | unit | docs/evidence/phase5/scorers.txt, services/validators/test_validators.py, services/scorer/test_scorer.py, docs/evidence/phase5/P05.01-live.txt | implemented |
| M10-001 | Description p4 | M10 | P06 | P06.02 | inspection | docs/evidence/phase6/P06.02-model.txt, k8s/model.yaml, docs/evidence/phase6/P06.03-serving.txt | implemented |
| M10-002 | Description p4 | M10 | P06 | P06.01 | measurement | docs/evidence/phase6/dataset-trial.txt, jobs/finetune/test_finetune.py, docs/evidence/phase6/P06.01-merged.txt | implemented |
| M10-003 | Description p4 | M10 | P06 | P06.01 | measurement | docs/evidence/phase6/dataset-trial.txt, jobs/finetune/test_finetune.py, eval/scoring/eval.jsonl, docs/evidence/phase6/hand-check.txt, docs/evidence/phase6/P06.01-merged.txt | implemented |
| M10-004 | Description p4 | M10 | P06 | P06.03 | test | services/scorer/test_scorer.py, docs/evidence/phase6/P06.03-serving.txt | implemented |
| M10-005 | Description p4 | M10 | P06 | P06.04 | eval | eval/scoring/results/comparison.json, jobs/evaluation/scd_evaluation/compare.py | implemented |
| M10T-001 | Description p4 | M10t | P06 | P06.02 | inspection | docs/evidence/phase6/P06.02-cpu-check.txt, jobs/finetune/kaggle/README.md, docs/evidence/phase6/P06.02-training-run.txt, docs/evidence/phase6/P06.02-settings.json | implemented |
| M11-001 | Description p4 | M11 | P03 | P03.01 | inspection | services/verdict/test_verdict_flow.py, tests/unit/test_verdict_contract.py | implemented |
| M11-002 | Description p4 | M11 | P03 | P03.01 | unit | services/verdict/test_verdict_flow.py, tests/unit/test_verdict_contract.py | implemented |
| M11-003 | Description p4 | M11 | P03, P10 | P03.01, P10.01 | infra-test | docs/evidence/P03.01-configmap.txt, tests/unit/test_verdict_contract.py | implemented |
| M11-004 | Description p4 | M11 | P03 | P03.02 | ci | services/verdict/test_verdict_sensitivity.py, services/verdict/test_verdict_suggest.py, services/verdict/test_verdict_challenge.py, tests/unit/test_verdict_whatif.py | implemented |
| M12-001 | Description p4 | M12 | P05 | P05.03 | test | services/critic/scd_critic/claims.py, services/critic/test_critic_check.py | implemented |
| M12-002 | Description p4 | M12 | P05 | P05.03 | security-test | services/critic/scd_critic/guard.py, tests/security/test_critic_guards.py | implemented |
| M12-003 | Description p4 | M12 | P05 | P05.03 | security-test | tests/security/test_critic_guards.py | implemented |
| M12-004 | Description p4 | M12 | P05 | P05.03 | test | services/orchestrator/scd_orchestrator/flow.py, tests/integration/test_challenge_and_approval.py | implemented |
| M13-001 | Description p4 | M13 | P05 | P05.05 | test | services/agentops/test_agentops_trace.py, docs/evidence/phase5/replay.txt | implemented |
| M13-002 | Description p4 | M13 | P05 | P05.06 | test | services/orchestrator/test_orchestrator_budget.py, services/tools/test_tools_llm.py | implemented |
| M13-003 | Description p4 | M13 | P05 | P05.06 | test | services/agentops/test_agentops_registry.py, config/registry.json | implemented |
| M13-004 | Description p4 | M13 | P08 | P08.02 | eval | docs/evidence/phase8/P08.02-live-run.txt, jobs/evaluation/test_evaluation.py, docs/evidence/phase8/P08.02-full-evaluation.txt, docs/evidence/phase8/P08.02-full-evaluation-report.json | implemented |
| M13-005 | Description p4 | M13 | P08 | P08.02 | test | docs/evidence/phase8/P08.02-live-run.txt, jobs/evaluation/test_evaluation.py, docs/evidence/phase8/P08.02-full-evaluation.txt | implemented |
| M13-006 | Description p4 | M13 | P08 | P08.02 | demo | docs/evidence/phase8/P08.02-dashboard.png, services/agentops/test_agentops_operations.py, docs/evidence/phase8/P08.02-dashboard-full.png | implemented |
| M14-001 | Description p4 | M14 | P00 | P00.02 | inspection | docs/evidence/phase0/github-protection.md | implemented |
| M14-002 | Description p4 | M14 | P00 | P00.05 | ci | none yet | unimplemented |
| M14-003 | Description p4 | M14 | P01 | P01.05 | demo | docs/evidence/phase1/jenkins-dev-run.txt | implemented |
| M14-004 | Description p4 | M14 | P01 | P01.02 | inspection | tests/unit/test_images.py, docs/evidence/phase1/cluster-state.txt | implemented |
| M14-005 | Description p4 | M14 | P10 | P10.01 | demo | docs/evidence/phase10/P10.01-rollout-rollback.txt, docs/evidence/phase10/P10.01-pods.txt | implemented |
| VER-001 | Description p4 | M11 | P03 | P03.01 | inspection | none yet | in_progress |
| VER-002 | Description p4 | M9 | P03 | P03.03 | contract | none yet | in_progress |
| DIM-001 | Description p4 | M9 | P03 | P03.03 | contract | none yet | in_progress |
| DIM-002 | Description p4 | M9 | P03 | P03.03 | inspection | none yet | in_progress |
| DIM-003 | Description p4 | M9 | P05 | P05.01 | test | services/scorer/test_scorer.py, docs/evidence/phase6/P06.03-serving.txt | implemented |
| GAT-001 | Description p5 | M11 | P03 | P03.01 | unit | services/verdict/test_verdict_flow.py | implemented |
| GAT-002 | Description p5 | M11 | P03 | P03.01 | unit | services/verdict/test_verdict_gates.py | implemented |
| GAT-003 | Description p5 | M11 | P03 | P03.01 | unit | services/verdict/test_verdict_gates.py | implemented |
| GAT-004 | Description p5 | M11 | P03 | P03.01 | unit | services/verdict/test_verdict_gates.py | implemented |
| GAT-005 | Description p5 | M11 | P03 | P03.01 | unit | services/verdict/test_verdict_gates.py | implemented |
| FLW-001 | Description p5 | M11 | P03 | P03.01 | unit | services/verdict/test_verdict_sensitivity.py, services/verdict/test_verdict_flow.py | implemented |
| SCR-001 | Description p5 | M11 | P03 | P03.01 | unit | services/verdict/test_verdict_scoring.py | implemented |
| SCR-002 | Description p5 | M11 | P03 | P03.01 | inspection | config/verdict.defaults.json, tests/unit/test_verdict_contract.py | implemented |
| SCR-003 | Description p5 | M11 | P03 | P03.01 | unit | services/verdict/test_verdict_scoring.py, services/verdict/test_verdict_flow.py | implemented |
| SCR-004 | Description p5 | M11 | P03 | P03.01 | unit | services/verdict/test_verdict_scoring.py, services/verdict/test_verdict_flow.py | implemented |
| SCR-005 | Description p5 | M11 | P03 | P03.01 | unit | config/verdict.defaults.json, tests/unit/test_verdict_contract.py | implemented |
| SCR-006 | Description p5 | M11 | P03 | P03.01 | unit | services/verdict/test_verdict_scoring.py, services/verdict/test_verdict_flow.py | implemented |
| SCR-007 | Description p5 | M11 | P03 | P03.02 | unit | services/verdict/test_verdict_challenge.py, tests/unit/test_verdict_whatif.py | implemented |
| SCR-008 | Description p5 | M11 | P03 | P03.02 | unit | services/verdict/test_verdict_sensitivity.py | implemented |
| SCR-009 | Description p5 | M11 | P03 | P03.02 | unit | services/verdict/test_verdict_sensitivity.py, tests/unit/test_verdict_whatif.py | implemented |
| SCR-010 | Description p5 | M11 | P03 | P03.02 | e2e | none yet | in_progress |
| SCR-011 | Description p6 | M11 | P03 | P03.02 | unit | services/verdict/test_verdict_sensitivity.py, tests/unit/test_verdict_whatif.py | implemented |
| SUB-001 | Description p6 | M14 | P10 | P10.03, P10 | inspection | none yet | unimplemented |
| SUB-002 | Description p6 | M14 | P10 | P10.03, P10.04 | inspection | none yet | unimplemented |
| SUB-003 | Description p6 | M14 | P10 | P10.03 | inspection | none yet | unimplemented |
| SUB-004 | Description p6 | M14 | P10 | P10.03 | inspection | none yet | unimplemented |
| SUB-005 | Description p6 | M14 | P10 | P10.02 | evidence | none yet | unimplemented |
| SUB-006 | Description p6 | M14 | P10 | P10.01 | evidence | docs/evidence/phase10/P10.01-pods.txt, docs/evidence/phase10/P10.01-rollout-rollback.txt, docs/evidence/phase10/P10.01-netpol.txt | in_progress |
| SUB-007 | Description p6 | M1 | P10 | P10.03 | evidence | none yet | unimplemented |
| SUB-008 | Description p6 | M13 | P10 | P10.03 | evidence | none yet | unimplemented |
| SUB-009 | Description p6 | M14 | P10 | P10.03 | inspection | none yet | unimplemented |
| SUB-010 | Description p6 | M14 | P10 | P10.04 | inspection | docs/submission/ContributionTable.md | in_progress |
| IFC-001 | Guide p1 | M14 | P00 | P00.01 | contract | none yet | unimplemented |
| IFC-002 | Guide p1 | M14 | P00, P02 | P00.03, P02 | contract | none yet | unimplemented |
| DBS-001 | Guide p1 | M2 | P02 | P02.01 | integration | docs/evidence/phase2/m2-migrations.txt, contracts/database/entities.md | implemented |
| DBS-002 | Guide p1 | M6 | P04 | P04.03 | integration | none yet | in_progress |
| DBS-003 | Guide p1 | M13 | P02 | P02.03 | inspection | none yet | in_progress |
| SCH-001 | Guide p2 | M6 | P00, P04 | P00.03, P04.03 | contract | jobs/ingestion/test_ingestion_cards.py, docs/evidence/phase4/ingestion-counts.txt | implemented |
| SCH-002 | Guide p2 | M2 | P00, P02 | P00.03, P02.02 | contract | services/profile/test_profile_records.py, docs/evidence/phase2/accounts-http.txt | implemented |
| SCH-003 | Guide p2 | M6 | P00, P04 | P00.03, P04.04 | contract | docs/evidence/phase4/search.txt, services/kb/test_kb_search.py | implemented |
| SCH-004 | Guide p2 | M9 | P00, P05 | P00.03, P05.01 | contract | docs/evidence/phase5/scorers.txt, services/scorer/test_scorer.py, docs/evidence/phase5/P05.01-live.txt | implemented |
| SCH-005 | Guide p2 | M11 | P00, P03 | P00.03, P03.01 | contract | tests/unit/test_verdict_contract.py | implemented |
| SCH-006 | Guide p2 | M13 | P00, P05 | P00.03, P05.05 | contract | services/agentops/test_agentops_trace.py, tests/unit/test_trace.py | implemented |
| API-001 | Guide p2 | M14 | P00 | P00.03 | inspection | none yet | unimplemented |
| API-002 | Guide p2 | M14 | P01 | P01.02 | test | tests/unit/test_services.py, docs/evidence/phase1/smoke-test.txt | implemented |
| API-003 | Guide p2 | M1 | P02 | P02.02 | contract | docs/evidence/phase2/accounts-http.txt, tests/integration/test_accounts_over_http.py | implemented |
| API-004 | Guide p2 | M1 | P05 | P05.04 | contract | services/gateway/test_gateway_runs.py, tests/e2e/test_e2e_validate.py, docs/evidence/phase5/P05.04-live.txt, services/orchestrator/test_orchestrator_discover.py, docs/evidence/phase7/P07.03-tests.txt, docs/evidence/phase7/P07.03-merged.txt | implemented |
| API-005 | Guide p2 | M1 | P05 | P05.04 | contract | services/gateway/test_gateway_runs.py, tests/e2e/test_e2e_validate.py | implemented |
| API-006 | Guide p2 | M1 | P02 | P02.03 | contract | services/gateway/test_gateway_history.py | implemented |
| API-007 | Guide p2 | M5 | P04 | P04.01 | test | services/tools/test_tools_fetch.py, services/tools/test_tools_politeness.py, tests/security/test_poisoned_page.py | implemented |
| API-008 | Guide p3 | M6 | P04 | P04.04 | contract | docs/evidence/phase4/search.txt, services/kb/test_kb_search.py | implemented |
| API-009 | Guide p3 | M10 | P05 | P05.01 | contract | docs/evidence/phase5/scorers.txt, services/scorer/test_scorer.py, docs/evidence/phase5/P05.01-live.txt | implemented |
| API-010 | Guide p3 | M11 | P03 | P03.01 | contract | tests/unit/test_verdict_whatif.py, tests/unit/test_verdict_contract.py | implemented |
| API-011 | Guide p3 | M12 | P05 | P05.03 | contract | services/critic/scd_critic/app.py, services/critic/test_critic_check.py | implemented |
| API-012 | Guide p3 | M13 | P05 | P05.05 | contract | services/agentops/test_agentops_trace.py | implemented |
| REP-001 | Guide p3 | M14 | P00 | P00.05 | ci | none yet | unimplemented |
| REP-002 | Guide p3 | M14 | P01 | P01.02 | ci | tests/unit/test_images.py, docs/evidence/phase1/cluster-state.txt | implemented |
| GIT-001 | Guide p3 | M14 | P00 | P00.02, P00 | inspection | docs/evidence/phase0/github-protection.md | implemented |
| GIT-002 | Guide p3 | M14 | P00 | P00.02 | git-history | none yet | unimplemented |
| GIT-003 | Guide p3 | M14 | P10 | P10.02 | ci | none yet | unimplemented |
| GIT-004 | Guide p3 | M14 | P10 | P10.02 | evidence | none yet | unimplemented |
| SET-001 | Guide p3 | M14 | P01 | P01.01 | infra-test | docs/evidence/phase1/netpol-test.txt | implemented |
| SET-002 | Guide p3 | M14 | P01 | P01.04 | demo | docker-compose.yml, docs/evidence/phase1/compose-check.txt | implemented |
| SET-003 | Guide p3 | M14 | P00, P10 | P00.05, P10.03 | ci | .env.example | implemented |
| SET-004 | Guide p3 | M14 | P01 | P01.04 | demo | none yet | in_progress |
| DKR-001 | Guide p3 | M14 | P01 | P01.02 | ci | tests/unit/test_images.py, docs/evidence/P01.02-probes.txt | implemented |
| DKR-002 | Guide p3 | M14 | P01 | P01.02 | ci | none yet | in_progress |
| DKR-003 | Guide p3 | M14 | P01 | P01.05 | ci | docs/evidence/phase1/jenkins-runs.txt, .github/workflows/pr-checks.yml | implemented |
| ETH-001 | Guide p4 | M5 | P04 | P04.01 | inspection | services/tools/scd_tools/sources.json | implemented |
| ETH-002 | Guide p4 | M5 | P04 | P04.01 | test | services/tools/test_tools_politeness.py, services/tools/test_tools_fetch.py | implemented |
| ETH-003 | Guide p4 | M6 | P04 | P04.03 | inspection | none yet | in_progress |
| ETH-004 | Guide p4 | M6 | P04 | P04.04 | e2e | none yet | in_progress |
| ETH-005 | Guide p4 | M12 | P05 | P05.03 | security-test | services/critic/scd_critic/guard.py, tests/security/test_critic_guards.py | implemented |
| ETH-006 | Guide p4 | M6i | P04 | P04.03 | test | docs/evidence/phase4/ingestion-counts.txt, jobs/ingestion/test_ingestion_job.py | implemented |
| FT-001 | Guide p4 | M10t | P06 | P06.01 | measurement | docs/evidence/phase6/dataset-trial.txt, jobs/finetune/test_finetune.py | in_progress |
| FT-002 | Guide p4 | M10t | P06 | P06.01 | inspection | docs/evidence/phase6/hand-check.txt, eval/scoring/eval.jsonl, docs/evidence/phase6/P06.04-comparison.txt | implemented |
| FT-003 | Guide p4 | M10t | P06 | P06.01 | test | docs/evidence/phase6/dataset-trial.txt, jobs/finetune/test_finetune.py, docs/evidence/phase6/P06.01-merged.txt | implemented |
| FT-004 | Guide p4 | M10t | P06 | P06.01 | contract | docs/evidence/phase6/dataset-trial.txt, jobs/finetune/test_finetune.py, docs/evidence/phase6/P06.01-merged.txt | implemented |
| FT-005 | Guide p4 | M10t | P06 | P06.02 | inspection | docs/evidence/phase6/P06.02-cpu-check.txt, jobs/finetune/kaggle/README.md, docs/evidence/phase6/P06.02-training-run.txt, docs/evidence/phase6/P06.02-settings.json, docs/evidence/phase6/P06.02-loss.csv, docs/evidence/phase6/P06.02-loss.png | implemented |
| FT-006 | Guide p4 | M10 | P06 | P06.02 | inspection | docs/evidence/phase6/P06.02-cpu-check.txt, jobs/finetune/kaggle/README.md, docs/evidence/phase6/P06.02-training-run.txt, docs/evidence/phase6/P06.02-model.txt | implemented |
| FT-007 | Guide p4 | M10 | P06 | P06.03 | infra-test | k8s/model.yaml, k8s/import_model.sh, docs/evidence/phase6/P06.03-serving.txt | implemented |
| FT-008 | Guide p4 | M10 | P06 | P06.03 | test | services/scorer/test_scorer.py, docs/evidence/phase6/P06.03-serving.txt | implemented |
| FT-009 | Guide p4 | M10t | P06 | P06.04 | eval | docs/evidence/phase6/P06.04-comparison.txt, eval/scoring/results/comparison.json, jobs/evaluation/test_compare.py | implemented |
| FT-010 | Guide p4 | M10t | P06 | P06.04 | inspection | eval/scoring/README.md | implemented |
| FT-011 | Guide p4 | M10t | P06 | P06.02 | inspection | eval/scoring/README.md | implemented |
| OPS-001 | Guide p4 | M13 | P05 | P05.05 | test | tests/unit/test_trace_wiring.py | implemented |
| OPS-002 | Guide p4 | M13 | P05 | P05.05 | test | docs/evidence/phase8/gate-replay.txt | implemented |
| OPS-003 | Guide p4 | M13 | P05 | P05.06 | test | services/orchestrator/test_orchestrator_budget.py, services/orchestrator/test_orchestrator_tokens.py, services/tools/test_tools_llm.py | implemented |
| OPS-004 | Guide p5 | M13 | P05 | P05.06 | ci | none yet | in_progress |
| OPS-005 | Guide p5 | M13 | P08, P09 | P08.02, P09 | eval | docs/evidence/phase8/P08.02-live-run.txt, jobs/evaluation/test_evaluation.py, docs/evidence/phase8/P08.02-full-evaluation.txt, docs/evidence/phase8/P08.02-full-evaluation-report.json | implemented |
| OPS-006 | Guide p5 | M13 | P08 | P08.02 | demo | docs/evidence/phase8/P08.02-live-run.txt, Jenkinsfile, docs/evidence/phase8/P08.02-full-evaluation.txt, docs/evidence/phase8/P08.02-nightly-run.txt | implemented |
| OPS-007 | Guide p5 | M13 | P08 | P08.02 | test | docs/evidence/phase8/P08.02-live-run.txt, docs/evidence/phase8/P08.02-full-evaluation.txt | implemented |
| OPS-008 | Guide p5 | M13 | P08 | P08.02 | demo | docs/evidence/phase8/P08.02-dashboard.png, services/agentops/test_agentops_operations.py, docs/evidence/phase8/P08.02-dashboard-full.png | implemented |
| OPS-009 | Guide p5 | M13 | P08 | P08.01, P08 | ci | eval/agent-behaviour/test_behaviour.py, docs/evidence/phase8/P08.01-tests.txt, docs/evidence/phase8/P08.01-merged.txt | implemented |
| CIC-001 | Guide p5 | M14 | P01 | P01.05 | demo | none yet | in_progress |
| CIC-002 | Guide p5 | M14 | P03 | P03 | ci | .github/workflows/pr-checks.yml, docs/evidence/phase3/gate-demo.txt | implemented |
| CIC-003 | Guide p5 | M6 | P04 | P04.05 | ci | docs/evidence/phase4/retrieval.txt, eval/retrieval/test_retrieval_gate.py, eval/retrieval/baseline.json | implemented |
| CIC-004 | Guide p5 | M14 | P10 | P10.03 | ci | none yet | unimplemented |
| CIC-005 | Guide p5 | M14 | P00 | P00.05 | ci | none yet | unimplemented |
| CIC-006 | Guide p5 | M14 | P00 | P00.02 | inspection | none yet | unimplemented |
| JNK-001 | Guide p5 | M14 | P01 | P01.05 | demo | none yet | in_progress |
| JNK-002 | Guide p5 | M14 | P01 | P01.05 | demo | docs/evidence/phase1/jenkins-runs.txt, docs/evidence/screenshots/jenkins-fail.png | implemented |
| JNK-003 | Guide p5 | M14 | P01 | P01.05 | inspection | docs/evidence/phase1/jenkins-runs.txt, scripts/jenkins_up.sh | implemented |
| JNK-004 | Guide p6 | M14 | P01 | P01.05 | inspection | docs/evidence/phase1/jenkins-runs.txt, Jenkinsfile | implemented |
| K8S-001 | Guide p6 | M14 | P01 | P01.01 | infra-test | docs/evidence/phase1/cluster-state.txt, docs/evidence/phase1/smoke-test.txt | implemented |
| K8S-002 | Guide p6 | M14 | P01 | P01.04 | infra-test | docs/evidence/phase1/cluster-state.txt, docs/evidence/phase1/smoke-test.txt | implemented |
| K8S-003 | Guide p6 | M14 | P04 | P04.02 | infra-test | k8s/jobs.yaml, k8s/model-import.yaml, docs/evidence/phase6/P06.03-serving.txt, docs/evidence/phase8/P08.02-live-run.txt | implemented |
| K8S-004 | Guide p6 | M14 | P10 | P10.01 | inspection | none yet | unimplemented |
| K8S-005 | Guide p6 | M14 | P06 | P06 | inspection | docs/evidence/phase6/P06.03-serving.txt, docs/evidence/phase10/P10.01-usage.txt, docs/evidence/phase10/P10.01-pods.txt | implemented |
| K8S-006 | Guide p6 | M14 | P10 | P10.01 | demo | docs/evidence/phase10/P10.01-load-test.txt, k8s/autoscaler.yaml | implemented |
| K8S-007 | Guide p6 | M14 | P01 | P01.04 | demo | docs/evidence/phase10/P10.01-rollout-rollback.txt | implemented |
| K8S-008 | Guide p6 | M14 | P01 | P01.04 | ci | docs/evidence/phase10/P10.01-pods.txt, docs/evidence/phase10/P10.01-usage.txt | implemented |
| K8S-009 | Guide p6 | M13 | P05 | P05.05 | demo | none yet | in_progress |
| K8S-010 | Guide p6 | M1 | P01 | P01.01 | infra-test | docs/evidence/phase1/netpol-test.txt | implemented |
| NET-001 | Guide p7 | M14 | P00, P01 | P00.05, P01.01 | infra-test | docs/evidence/phase1/netpol-test.txt | implemented |
| NET-002 | Guide p7 | M14 | P01 | P01.01 | infra-test | docs/evidence/phase1/netpol-test.txt | implemented |
| NET-003 | Guide p7 | M14 | P04 | P04.01 | evidence | docs/evidence/phase4-egress.txt | implemented |
| TUN-001 | Guide p7 | M11 | P09 | P09.01 | inspection | eval/verdict/labels.jsonl, docs/evidence/phase9/P09.01-labels.txt, docs/decisions/DDR-003-joint-verdict-labels.md | implemented |
| TUN-002 | Guide p7 | M11 | P09 | P09.01 | test | jobs/finetune/test_finetune.py, docs/evidence/phase9/P09.01-labels.txt | implemented |
| TUN-003 | Guide p7 | M11 | P09 | P09.02 | eval | docs/evidence/phase9/P09.02a-before.txt, docs/evidence/phase9/P09.02-matrices.txt | implemented |
| TUN-004 | Guide p7 | M11 | P09 | P09.02 | eval | docs/evidence/phase9/P09.02-matrices.txt, docs/decisions/DDR-004-verdict-values-kept.md | implemented |
| TUN-005 | Guide p7 | M11 | P09 | P09.02 | inspection | docs/evidence/phase9/P09.02-matrices.txt, docs/decisions/DDR-004-verdict-values-kept.md | in_progress |
| RUB-001 | Guide p7 | M9 | P03 | P03.03 | contract | docs/evidence/phase3/rubric-tests.txt, rubrics/test_rubrics.py | implemented |
| DDR-001 | Guide p8 | M14 | P00, P10 | P00.01, P10.03 | inspection | none yet | unimplemented |
| LOG-001 | Guide p8 | M14 | P00 | P00.04 | ci | none yet | unimplemented |
| LOG-002 | Guide p8 | M14 | P10 | P10.04 | inspection | none yet | unimplemented |
| CMN-001 | Guide p8 | M3 | P05 | P05.02 | test | none yet | in_progress |
| CMN-002 | Guide p8 | M2 | P02 | P02.03 | unit | services/profile/test_profile_cache.py | implemented |
| CMN-003 | Guide p8 | M11 | P03 | P03.01 | test | services/verdict/test_verdict_flow.py, tests/unit/test_verdict_contract.py | implemented |
| CMN-004 | Guide p8 | M12 | P05 | P05.03 | test | none yet | in_progress |
| CMN-005 | Guide p8 | M1 | P01 | P01.03 | ci | tests/unit/test_no_local_addresses.py, docs/evidence/phase1/ui-runtime-api.txt | implemented |
| CMN-006 | Guide p8 | M6 | P04 | P04.05 | test | docs/evidence/phase4/retrieval.txt, eval/retrieval/test_retrieval_gate.py, jobs/ingestion/test_ingestion_index.py | implemented |
| CMN-007 | Guide p8 | M8 | P07 | P07.02 | test | services/ideation/scd_ideation/debate.py, services/ideation/test_ideation_checks.py | implemented |
| CMN-008 | Guide p8 | M14 | P01 | P01.03, P01 | demo | docs/evidence/phase1/gate-demo.txt, docs/evidence/screenshots/p01-gate-verdict-card.png, docs/evidence/phase1/jenkins-dev-run.txt | implemented |
