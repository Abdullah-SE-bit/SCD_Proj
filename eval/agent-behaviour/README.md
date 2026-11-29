# eval/agent-behaviour

Behaviour tests (P08.01, OPS-009): a Validate run with recorded model replies, no live model and no network.

```
pytest eval/agent-behaviour -q
```

| Case | What must happen |
|---|---|
| Invalid scorer JSON | The scorer asks once more; a second bad reply makes only that dimension abstain |
| Tool timeout | A slow model call abstains one dimension; a slow source gives a card that names it |
| Empty source | No model is asked and the verdict is INSUFFICIENT_EVIDENCE |
| Poisoned page | Its orders are removed, the page reaches the model as data only, and no reply can set the verdict |

Real code: orchestrator, validators, scorer, scouts, tool layer, verdict engine. Stand-ins: the model route
(`recordings/`), the internet, the knowledge base, critic, skeptic and profile service.

`recordings/validate-gpt-oss-20b.json` is cut from the trace of one real run. Its first differentiation reply was
refused by the scorer and asked again, as recorded. Replies written by hand say so in the test file.

Limits: a replay shows what the code does with a reply. It says nothing about how a live model scores, or whether it
resists a poisoned page.
