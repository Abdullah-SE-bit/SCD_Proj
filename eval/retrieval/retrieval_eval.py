"""Measure recall@5 and MRR of the knowledge base search on the hand-written queries.

The real search code (`scd_kb.search`) runs over `snapshot.json`, a recording of one live run (see record.py): no
cluster, model or network is needed, and no collected text is stored in the repository.

usage, from the repository root:
  python eval/retrieval/retrieval_eval.py                  measure and write results.json
  python eval/retrieval/retrieval_eval.py --save-baseline  also store the full pipeline's scores as the baseline

ponytail: the replay holds only the query words of each card, and rerank scores only for the candidates seen while
recording (any other card scores last). A change to the models, the tokeniser, the candidate count or the corpus
needs a new recording.
"""

import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1] / "services" / "kb"))

from scd_kb import search  # noqa: E402
from scd_kb.corpus import Chunk  # noqa: E402

TOP = 5
GATED = "hybrid_reranked"
VARIANTS = {"words_only": None, "vectors_only": (False, False), "hybrid": (True, False),
            "vectors_reranked": (False, True), GATED: (True, True)}


def queries() -> list[dict[str, Any]]:
    return [json.loads(line) for line in (HERE / "queries.jsonl").read_text("utf-8").splitlines() if line.strip()]


def snapshot() -> dict[str, Any]:
    return json.loads((HERE / "snapshot.json").read_text("utf-8"))


class Replay:
    """The recorded corpus, vector search and reranker, behind the interfaces `search.Search` uses."""

    def __init__(self, recorded: dict[str, Any]) -> None:
        self.held, self.ids = [], {}
        for place, (chunk_id, card_id, length, counts) in enumerate(recorded["chunks"]):
            words = [word for word, count in counts.items() for _ in range(count)]
            words += ["qzx"] * (length - len(words))  # keeps the length BM25 saw
            text = " ".join(words) + " " + chr(0xE000 + place)  # not a word: only makes each text unique
            self.held.append(Chunk(chunk_id, card_id, text, "", "", [], "", ""))
            self.ids[text] = chunk_id
        self.by_id = {chunk.chunk_id: chunk for chunk in self.held}
        self.recorded = {query["query"]: query for query in recorded["queries"].values()}

    def chunks(self) -> list[Chunk]:
        return self.held

    def embed(self, text: str) -> Any:
        return text  # stands in for the vector: `nearest` looks the recorded ranking up by the query

    def nearest(self, text: Any, filters: dict[str, str], limit: int) -> list[Chunk]:
        return [self.by_id[i] for i in self.recorded[text]["dense"][:limit]]

    def rerank(self, text: str, texts: list[str]) -> list[float]:
        scores = self.recorded[text]["rerank"]
        return [scores.get(self.ids[t], float("-inf")) for t in texts]


def replay() -> search.Search:
    held = Replay(snapshot())
    return search.Search(held, held.embed, held.rerank)


def score(results: list[dict[str, Any]], relevant: set[str]) -> tuple[float, float]:
    """(recall@5, reciprocal rank) over the cards of the results, each card counted once."""
    cards = list(dict.fromkeys(result["card_id"] for result in results))
    recall = len(relevant.intersection(cards[:TOP])) / len(relevant)
    first = next((1 / place for place, card in enumerate(cards, 1) if card in relevant), 0.0)
    return recall, first


def measure() -> dict[str, Any]:
    """Mean recall@5 and MRR of every variant, with each query's values for the full pipeline."""
    engine = replay()
    asked = queries()
    report: dict[str, Any] = {}
    for name, switches in VARIANTS.items():
        rows = {}
        for query in asked:
            if switches is None:
                chunks = search.by_words(query["query"], engine.corpus.chunks(), search.RESULTS)
                results = [search.evidence(chunk) for chunk in chunks]
            else:
                results = engine.query(query["query"], hybrid=switches[0], reranked=switches[1])
            rows[query["query_id"]] = score(results, set(query["relevant_card_ids"]))
        recall, rank = (round(sum(column) / len(asked), 4) for column in zip(*rows.values(), strict=True))
        report[name] = {"recall_at_5": recall, "mrr": rank}
        if name == GATED:
            report["per_query"] = {i: {"recall_at_5": round(r, 4), "reciprocal_rank": round(m, 4)}
                                   for i, (r, m) in rows.items()}
    # a query with more than five relevant cards cannot reach recall 1 in five places
    report["best_possible_recall_at_5"] = round(
        sum(min(TOP, len(q["relevant_card_ids"])) / len(set(q["relevant_card_ids"])) for q in asked) / len(asked), 4)
    return report


def shortfalls(current: dict[str, float], stored: dict[str, Any]) -> list[str]:
    """Why the gate fails: every score below the baseline. No tolerance, the replay is deterministic (AMB-15)."""
    return [f"{name} {current[name]} is below the baseline {stored[name]}"
            for name in ("recall_at_5", "mrr") if current[name] < stored[name]]


def write(name: str, content: dict[str, Any]) -> None:
    (HERE / name).write_text(json.dumps(content, indent=1) + "\n", "utf-8", newline="\n")


def main() -> int:
    report = measure()
    recorded = snapshot()["recorded"]
    write("results.json", {"recorded": recorded, "queries": len(queries()), **report})
    for name in VARIANTS:
        print(f"{name:<18} recall@5 {report[name]['recall_at_5']:.4f}  MRR {report[name]['mrr']:.4f}")
    print(f"best possible recall@5: {report['best_possible_recall_at_5']:.4f}")
    if "--save-baseline" in sys.argv:
        write("baseline.json", {"variant": GATED, **report[GATED], "queries": len(queries()), "recorded": recorded})
        print("baseline stored")
        return 0
    wrong = shortfalls(report[GATED], json.loads((HERE / "baseline.json").read_text("utf-8")))
    print("\n".join(wrong) or "not below the baseline")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
