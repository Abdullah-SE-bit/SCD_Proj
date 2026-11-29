"""Record one live run of the search into snapshot.json, from inside the cluster's knowledge base pod.

It stores card and chunk ids, text lengths, counts of the query words, the vector ranking and the rerank scores,
never the collected text. The live search's own results are kept so the replay can be checked against them.

usage, from the repository root (the cluster must be running):  python eval/retrieval/record.py
"""

import datetime
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
KUBECTL = ["kubectl", "--context", "kind-idea-validator", "-n", "idea-validator"]
# Runs inside the pod, which has the service code, the models and access to both stores.
IN_POD = """
import json, sys
from collections import Counter
from scd_kb import app, models, search
asked = json.load(sys.stdin)
chunks = app.engine.corpus.chunks()
vocabulary = {word for query in asked for word in search.words(query["query"])}
rows = []
for chunk in sorted(chunks, key=lambda c: c.chunk_id):
    found = search.words(chunk.text)
    rows.append([chunk.chunk_id, chunk.card_id, len(found),
                 dict(sorted(Counter(w for w in found if w in vocabulary).items()))])
recorded = {}
for query in asked:
    text = query["query"]
    dense = app.engine.corpus.nearest(models.embed(text), {}, search.CANDIDATES)
    union = {c.chunk_id: c for c in dense + search.by_words(text, chunks, search.CANDIDATES)}
    scores = models.rerank(text, [c.text for c in union.values()])
    recorded[query["query_id"]] = {
        "query": text, "dense": [c.chunk_id for c in dense], "rerank": dict(zip(union, scores)),
        "live": [item["evidence_id"] for item in app.engine.query(text)]}
json.dump({"models": [models.EMBEDDER, models.RERANKER], "queries": recorded, "chunks": rows}, sys.stdout)
"""


def run(command: list[str], send: str | None = None) -> str:
    done = subprocess.run(command, input=send, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        sys.exit(f"FAIL: {' '.join(command[:6])}...\n{done.stderr.strip()[-2000:]}")
    return done.stdout


def main() -> None:
    asked = [json.loads(line) for line in (HERE / "queries.jsonl").read_text("utf-8").splitlines() if line.strip()]
    image = run([*KUBECTL, "get", "deploy", "kb", "-o", "jsonpath={.spec.template.spec.containers[0].image}"])
    found = json.loads(run([*KUBECTL, "exec", "-i", "deploy/kb", "--", "python", "-c", IN_POD], json.dumps(asked)))
    recorded = {"date": datetime.date.today().isoformat(), "image": image, "models": found.pop("models"),
                "cards": len({row[1] for row in found["chunks"]}), "chunks": len(found["chunks"])}
    # one chunk or query per line, so a new recording gives a readable diff
    lines = [f'  {json.dumps(i)}: {json.dumps(q)}' for i, q in found["queries"].items()]
    rows = ["  " + json.dumps(row, separators=(",", ":")) for row in found["chunks"]]
    text = (f'{{\n "recorded": {json.dumps(recorded)},\n "queries": {{\n' + ",\n".join(lines)
            + '\n },\n "chunks": [\n' + ",\n".join(rows) + "\n ]\n}\n")
    json.loads(text)
    (HERE / "snapshot.json").write_text(text, "utf-8", newline="\n")
    print(f"recorded {recorded['cards']} cards, {recorded['chunks']} chunks, {len(asked)} queries from {image}")


if __name__ == "__main__":
    main()
