# Submission checklist (Description section 6)

| # | Item | Requirement | Task | State |
|---|---|---|---|---|
| 1 | GitHub link opens for markers | SUB-002 | P10.04 | repository page answered 200 without signing in (2026-12-02); the members confirm the link they submit |
| 2 | Source code | SUB-001 | all | on dev; the final promotion to main waits for the other account's approval |
| 3 | Dockerfiles | DKR-001 | P01.02 | 18 Dockerfiles on dev; docker-build and image-scan run in CI |
| 4 | Workflows | M14-002 | P00.05 | `.github/workflows/pr-checks.yml` runs the required checks on every pull request |
| 5 | Jenkinsfile | JNK-001 | P01.05 | `Jenkinsfile` ran green and failing builds (jenkins-green.png, jenkins-fail.png); no stored baseline, so the comparison stage never ran |
| 6 | k8s/ | K8S-001 | P01 | manifests for every service, jobs, autoscaler and policies; measured limits (P10.01) |
| 7 | Fine-tuning data and scripts | M10T-001 | P06 | `jobs/finetune/` (data, scripts, notebooks, tests) |
| 8 | Rubrics | RUB-001 | P03.03 | `rubrics/`: six dimension files and a test |
| 9 | Evaluation sets | TUN-001, M06-006 | P04.05, P09.01 | 20 retrieval queries and 24 joint verdict labels, with scoring and behaviour sets under `eval/` |
| 10 | README that starts the system | SET-004 | P01.04 | fresh clone followed on 2026-12-02 ([record](../evidence/phase10/P10.03c-fresh-start.txt)): works to the ingress and login once the model is imported; smoke test fails at the knowledge base search until ingestion has run; README correction proposed to the P10.03 owner; not tried on another machine |
| 11 | Report PDF, 10 pages max | SUB-003, SUB-004 | P10.03 | draft in docs/submission/report (6 pages of text, black and white, screenshots after; source report.html); approved by Abdullah Adnan only (issue 195), Asad Ahmad accepts that limit (chat, 2026-12-02); final export and GCR submission stay with the members |
| 12 | Screenshots | SUB-005..008 | various | see ScreenshotChecklist |
| 13 | AI-usage log | SUB-009 | every PR | maintained in every pull request |
| 14 | 3+ decision records | DDR-001 | ongoing | 4 (DDR-001 to DDR-004); DDR-004 accepted by Abdullah Adnan and by Asad Ahmad (chat, 2026-12-02) |
| 15 | Signed contribution table | SUB-010 | P10.04 | signed by both members (their own entries) |

Submitted through GCR by the students.

## Fresh-start check of the README (SET-004), 2026-12-02
Run (see the record linked in row 10): a fresh clone on a second kind cluster, with the working cluster paused.
Also checked on the working cluster: tool versions match the README (kind 0.33.0, kubectl 1.36, Docker 29), the scripts
pass `sh -n`, and `scripts/smoke_test.sh` passed (14 services, databases, ingress, register and log in, knowledge base
search).
Not run: the ingestion and scout jobs on the fresh cluster, Validate or Discover there, and another machine or operating
system. SET-004 stays in_progress. Asad Ahmad accepted these limits in chat on 2026-12-02.
