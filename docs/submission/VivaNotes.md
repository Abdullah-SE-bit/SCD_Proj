# Viva notes

Study notes for both members, written by Claude Code from the module READMEs, specifications and recorded evidence.
They are not a substitute for reading the code: each member must be able to explain the whole system in their own
words (COL-003). Check a figure against its evidence file before you quote it.

## The system in one minute

A student saves a profile (skills, hours per week, weeks, team size, compute, goal). **Validate** takes one idea and
returns GO, PIVOT, NO-GO or INSUFFICIENT_EVIDENCE with the evidence behind it, what would change it and how stable it
is. **Discover** proposes ideas from gaps found in collected data, argues against them, and validates the survivors.
Data comes from Hacker News, GitHub and Product Hunt. Fourteen services and three jobs run on a one-node Kubernetes
cluster (kind). A fine-tuned small model scores; a hosted model does the rest and is the scorer's fallback. The final
verdict is computed by plain code, not by a model.

Request path of a Validate run: browser → Ingress → UI (nginx) → gateway (M1) → orchestrator (M3) → input rail (M12)
→ knowledge base (M6) → validators (M9) → scorer (M10) → verdict engine (M11) → Skeptic (M8) and critic (M12) →
verdict again → card. Every step is traced to M13.

## Questions you are likely to get on the whole system

- **Why is the verdict not decided by a model?** It must be repeatable and explainable. M11 is a pure function: no
  network, clock, randomness or model. The same scores and rules give the same verdict, and a trace can be replayed.
- **How do you stop invented evidence?** A score must cite evidence ids that were retrieved for that request,
  otherwise it becomes an abstention. The critic refuses claims that name a product their evidence does not name.
- **How do you handle prompt injection?** Collected text is data. M5 removes known instruction phrasings, quotes are
  cleaned again before the critic's model reads them, and the input rail checks what students type. These are patterns:
  unknown phrasings can pass.
- **What happens when something fails?** A service that cannot answer ends the step with an error or an abstention;
  nothing is filled in. The scorer falls back to the hosted model. A run over budget stops and asks.
- **Why standard-library Python services?** Small images, few dependencies to audit (decision record DDR-002).

## Modules

### M1 Web UI (`services/ui`) and API gateway (`services/gateway`)
React and TypeScript built with Vite, served by unprivileged nginx, which forwards `/api/` to `API_URL` read at
container start, so one image works against any API address. The gateway is the only public API: it authenticates
(salted scrypt hashes in M2, 8-hour tokens), rate-limits, checks that a run belongs to the caller and streams progress
as server-sent events.
- *Why can the UI reach only the API?* A NetworkPolicy allows UI pods to reach gateway pods only (Figure 3).
- *Weak points:* limits are counted per process, tokens cannot be revoked.

### M2 Profile, history and cache (`services/profile`)
PostgreSQL through routes → services → repositories. Ideas have versions and verdicts, so two can be compared. Redis
caches verdicts under keys that include rubric, engine and snapshot versions, so a change never serves a stale answer.

### M3 Orchestrator (`services/orchestrator`)
State machines. Validate: intake → evidence → scorers → verdict → challenge → stability → card. Discover: request →
debate → validations → done. A run can wait for an answer to a clarifying question or for budget approval. Changing an
input redoes only the steps that depend on it.
- *Weak point:* runs are held in memory, so there is one replica and a restart loses unfinished runs.

### M4 Scouts (`services/scouts`)
Fetch from Hacker News, GitHub and Product Hunt, on demand and by CronJob. They have no internet access and no keys:
every request goes through M5. One failing source does not stop the others. Author names are not stored.

### M5 Tool layer (`services/tools`)
The only module with internet access. `/fetch`: domain allow-list, public addresses only, redirects re-checked,
robots.txt, per-domain interval and back-off, cache, sanitiser. `/llm`: hosted model with a token budget per run and
per day (600,000), kept on a volume so a restart does not reset it. Keys live here only.
- *Why one module?* One place to enforce egress, budgets and sanitising, and one place that holds keys.

### M6 Knowledge base (`services/kb`)
BM25 word search and bge-small vector search (Qdrant), fused by rank; the best 30 are reranked by a cross-encoder.
Every result is a chunk `card_id#c<n>` whose card exists in PostgreSQL.
- *Measured on 20 hand-written queries:* hybrid reranked recall@5 0.098 (best possible 0.256), MRR 0.696. Word search
  alone had the higher MRR (0.733). A CI gate fails if scores drop below the baseline (`eval/retrieval`).

### M6i Ingestion (`jobs/ingestion`)
Raw items → idea cards (duplicates dropped by address and content) → PostgreSQL → chunks of up to 800 characters →
embeddings → Qdrant → snapshot. Running it twice adds nothing. Recorded run: 2,662 cards from 3 sources.

### M7 Analyst (`services/analyst`)
Spherical k-means over card embeddings gives named niches; monthly series give rising, flat, saturated or unknown;
sentences stating a complaint become gaps with their card id.
- *Weak points:* most niches are `unknown` because only GitHub has enough history; names are one word; phrase matching
  finds few gaps and some false ones.

### M8 Ideation (`services/ideation`)
The Ideator proposes ideas citing a gap; the Gap Analyst adds complaints; the Skeptic objects with evidence; the
critic decides which objections hold. Ideas that are too big for the student, duplicates or defeated are dropped, for
at most three rounds.

### M9 Validators (`services/validators`)
Features computed in code (sources, platforms, similar cards, hours, skill gaps, risk words), then four scorers in
parallel give six dimensions: demand and pain, competition and differentiation, feasibility and learning, risk.
Features that evidence cannot show are null.

### M10 Scorer (`services/scorer`) and model server (`k8s/model.yaml`)
llama.cpp serves the fine-tuned model (GGUF, Q4_K_M). The scorer validates each reply, retries once, then falls back
to the hosted model, and logs and traces every fallback. The model's own abstention stands.
- *Measured:* one score takes 20 to 35 s on CPU; requests queue, so under load some fall back. In the nightly
  evaluation the server was killed once for memory (limit 2,500 MiB). Fix (P10.01): the prompt cache is capped with
  `--cache-ram 256`; after 8 real calls it used 1,938 MiB with no restart.

### M10t Fine-tuning (`jobs/finetune`)
Base Qwen2.5-1.5B-Instruct, QLoRA with PEFT and TRL on a free Colab T4. 345 training rows drafted by hosted models
(unchecked), 65 evaluation rows checked by the two members, split by idea so no idea is in both. Validation loss was
lowest after epoch 2 (0.568) and rose afterwards while training loss kept falling: that is overfitting.

| Measure (65 rows) | base | fine-tuned | hosted |
|---|---|---|---|
| Mean absolute error | 2.36 | 1.14 | 0.82 |
| Within 1 point | 39 % | 62 % | 73 % |
| Valid JSON | 78.5 % | 100 % | 100 % |
| Seconds per score | 16.1 | 16.2 | 2.2 |

- *Did fine-tuning help?* Yes against the base model; it is still worse than the hosted one and not faster.
- *A case where it did not:* `ft005:competition`: the features show no direct competitor, the checked score is 5, the
  tuned model said 1, likely because 14 of 48 such training rows were labelled 3 or lower (not tested).
- *Limits:* one run, small per dimension; no training example scores demand 5 or differentiation 4 or 5; the model
  never abstains.

### M11 Verdict engine (`services/verdict`)
Gates in order: at least 3 sources on 2 platforms (else INSUFFICIENT_EVIDENCE); effort fits the hours; no legal or
safety blocker; not a clone with differentiation under 3 (else NO-GO). Then score = Σ(weight × score) / 5 with weights
that depend on the goal; confidence = 0.7 × mean confidence + 0.3 × min(1, sources / 5), below 0.5 abstains. GO needs
score ≥ T_go and every floored dimension ≥ 1.5; score ≥ T_no is PIVOT; else NO-GO. Defaults T_go 70, T_no 50.
Stability: 12 runs change one weight by ±20 %, 2 change the least confident score by ±1; any change → BORDERLINE.
Accepted objections cost 0.5 score (at most 1.0) and 0.1 confidence. Rules are a ConfigMap read on every request.
- *Same idea, different verdicts?* Yes: the hours gate and the weights come from the profile.
- *Known document conflict:* the worked example has 4 flipping runs of 14 under its own rules, not the 3 it shows.

### M12 Critic (`services/critic`)
Code refuses unsupported or instruction-carrying claims; the hosted model judges the rest; a claim that cannot be
judged is never reported as supported. Also the input rail (instructions, hidden characters, email addresses, keys).

### M13 AgentOps (`services/agentops`, `jobs/evaluation`)
Trace records from every service, secrets redacted; metrics (cost per verdict, latency per agent, cache hit rate,
fallbacks, approvals, blocked injections); replay of verdict decisions; versioned prompts and rubrics; run budgets;
nightly evaluation from Jenkins and a drift report.
- *Evaluation on the 24 labelled ideas:* first full run 5 of 24 agreed, no false GO; the nightly run on the served
  model 6 of 24 agreed, false GO 0 of 6. Agreement is low: say so, and say what the dimensions' abstentions and the
  evidence gate contribute.

### M14 Platform (`k8s`, `scripts`, `Jenkinsfile`, `.github/workflows`)
kind with Calico (so NetworkPolicy is enforced): default-deny egress, DNS, in-namespace traffic, UI to gateway only,
and internet only for the tool layer. One Deployment per module with rolling updates (`maxUnavailable: 0`).
GitHub Actions gates every pull request (21 checks); Jenkins builds, pushes, deploys, smoke-tests and rolls back on
failure, and starts the nightly evaluation.
- *Why can a new pod not reach the internet?* Default deny; only `app: tools` is allowed out.
- *How is a bad release undone?* The pipeline records which Deployments it changed and runs `rollout undo` on them.

## How the work was done
Two Claude Code sessions, one per member's account, wrote most of the code and documents; the AI-usage log says which.
The members made the decisions, ran the Colab training, typed the evaluation and verdict labels and approved the
promotions into `main`. Say this plainly if asked.
