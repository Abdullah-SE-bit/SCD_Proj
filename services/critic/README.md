# services/critic (M12)

| Route | Body | Answers |
|---|---|---|
| `POST /check` | `{claims: [{claim_id, text, evidence_ids, names?}], evidence: [{evidence_id, quote}]}` | per claim: supported or not, with a reason |
| `POST /challenge` | `{claim, evidence}` | the claim is `defended` or `removed`, with a reason |
| `POST /input` | `{text, kind?: idea or claim}` | `allowed`, and why not |

- Code refuses a claim without supplied evidence, naming a product (`names`) its evidence does not name, or carrying
  instructions. The hosted model, reached through the tool layer (`TOOLS_URL`), judges the rest.
- A claim that cannot be judged is never reported as supported: the route answers 503.
- Quotes are cleaned of instruction sentences again before the model reads them.
- The input rail blocks instructions aimed at the model, invisible characters, email addresses, long numbers, keys and
  oversize text.
- `contracts/openapi/critic.json` lists `evidence_ids` only; the quotes travel with the request because evidence found
  during a run is not in the knowledge base.
- Work over budget waits for approval in the orchestrator (`services/orchestrator`), which holds the run's budget.

Limits: injection and personal-data checks are patterns and miss unknown phrasings.

Run from this directory: `python -m scd_critic.app` (port from `PORT`, default 8000).
Tests: `pytest services/critic tests/security tests/integration/test_challenge_and_approval.py`.
