# services/ideation (M8)

| Route | Body | Answers |
|---|---|---|
| `POST /debate` | `{profile, niche?, count?: 1 to 5}` | `ideas`, `dropped` with why, `rounds`, `niches`, `evidence` |
| `POST /objections` | `{idea, evidence, scores}` | the Skeptic's `objections` for a Validate run |

A debate (Description Figure 2, steps 1 to 6):

1. Niches from M7: the one asked for, otherwise those closest to the student's interests, then rising ones. Their gap
   sentences are the first evidence.
2. The Ideator proposes ideas; an idea that cites no supplied gap, names no given niche or has no effort estimate is
   thrown away.
3. The Gap Analyst adds complaints and missing features from M6 search results.
4. The Skeptic objects, citing evidence; the critic (M12) decides which objections are supported. A supported fatal
   objection drops the idea.
5. Ideas needing more hours than the student has, or copying a product in the knowledge base (same name, or the critic
   agrees it offers the same thing), are dropped.
6. Dropped ideas are replaced in a further round, three rounds at most.

Addresses: `TOOLS_URL` (hosted model through M5), `ANALYST_URL`, `KB_URL`, `CRITIC_URL`; `TRACE_URL` records each
round. A service that cannot answer ends the debate with 503; nothing is filled in. When the model refuses a call
and says how long to wait, the debate waits, at most 300 seconds per call, so a caller must allow several minutes.

Limits: effort is the model's estimate; duplicates are only found among the nearest search results; one gap per card
is used and its evidence id points at the card's first chunk.

Run from this directory: `python -m scd_ideation.app` (port from `PORT`, default 8000).
Tests: `pytest services/ideation`.
