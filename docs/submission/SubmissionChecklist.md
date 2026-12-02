# Submission checklist (Description section 6)

| # | Item | Requirement | Task | State |
|---|---|---|---|---|
| 1 | GitHub link opens for markers | SUB-002 | P10.04 | not verified |
| 2 | Source code | SUB-001 | all | on dev; the final promotion to main waits for the other account's approval |
| 3 | Dockerfiles | DKR-001 | P01.02 | 18 Dockerfiles on dev; docker-build and image-scan run in CI |
| 4 | Workflows | M14-002 | P00.05 | `.github/workflows/pr-checks.yml` runs the required checks on every pull request |
| 5 | Jenkinsfile | JNK-001 | P01.05 | `Jenkinsfile` ran green and failing builds (jenkins-green.png, jenkins-fail.png); no stored baseline, so the comparison stage never ran |
| 6 | k8s/ | K8S-001 | P01 | manifests for every service, jobs, autoscaler and policies; measured limits (P10.01) |
| 7 | Fine-tuning data and scripts | M10T-001 | P06 | `jobs/finetune/` (data, scripts, notebooks, tests) |
| 8 | Rubrics | RUB-001 | P03.03 | `rubrics/`: six dimension files and a test |
| 9 | Evaluation sets | TUN-001, M06-006 | P04.05, P09.01 | 20 retrieval queries and 24 joint verdict labels, with scoring and behaviour sets under `eval/` |
| 10 | README that starts the system | SET-004 | P01.04 | written ("Start it on Kubernetes"); not yet run on a fresh machine |
| 11 | Report PDF, 10 pages max | SUB-003, SUB-004 | P10.03 | draft in docs/submission/report (5 pages, screenshots after); members review and export |
| 12 | Screenshots | SUB-005..008 | various | see ScreenshotChecklist |
| 13 | AI-usage log | SUB-009 | every PR | started |
| 14 | 3+ decision records | DDR-001 | ongoing | 4 (DDR-001 to DDR-004); DDR-004 awaits both members' review |
| 15 | Signed contribution table | SUB-010 | P10.04 | signed by both members (their own entries) |

Submitted through GCR by the students.
