"""P04 gate demonstration on the cluster: cards, ingestion again, search with citations, quality, both scout triggers.

usage, from the repository root:  python docs/evidence/phase4/gate-demo.py [CONTEXT]
Creates one ingestion job and one temporary scouts CronJob (writing to scratch space only) and removes both.
Stops at the first failed expectation. Only counts, ids and public addresses are printed.
"""

import datetime
import json
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
CONTEXT = sys.argv[1] if len(sys.argv) > 1 else "kind-idea-validator"
KUBECTL = ["kubectl", "--context", CONTEXT, "-n", "idea-validator"]
CHECK = "scouts-schedule-check"
# Runs in the gateway pod: sends the requests it reads on stdin to services in the cluster.
CALL = """
import json, sys, urllib.request
out = []
for url, body in json.load(sys.stdin):
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        out.append([response.status, json.load(response)])
json.dump(out, sys.stdout)
"""


def k(*args, send=None):
    done = subprocess.run([*KUBECTL, *args], input=send, capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        sys.exit(f"FAIL: kubectl {' '.join(args[:4])}\n{done.stderr.strip()[-1500:]}")
    return done.stdout


def call(*requests):
    return json.loads(k("exec", "-i", "deploy/gateway", "--", "python", "-c", CALL, send=json.dumps(requests)))


def sql(query):
    return k("exec", "-i", "statefulset/postgres", "--", "psql", "-U", "app", "-d", "idea_validator", "-At", "-f", "-",
             send=query + "\n").strip()


def expect(truth, what):
    if not truth:
        sys.exit(f"FAIL: {what}")
    print(f"OK: {what}", flush=True)


def title(text):
    print(f"\n## {text}", flush=True)


print(f"# P04 gate demonstration, {datetime.datetime.now().astimezone().isoformat(timespec='seconds')}")
commit = subprocess.run(["git", "rev-parse", "--short", "origin/dev"], capture_output=True, text=True).stdout.strip()
print(f"origin/dev {commit}; images:")
for line in k("get", "deploy", "kb", "scouts", "tools", "-o",
              "jsonpath={range .items[*]}{.metadata.name} {.spec.template.spec.containers[0].image}{'\\n'}{end}"
              ).splitlines():
    print(f"  {line}")

title("Cards (M6I-003: at least 1,500 from at least 3 sources)")
by_source = dict(row.split("|") for row in sql("SELECT source, count(*) FROM cards GROUP BY 1 ORDER BY 1").split("\n"))
total, urls = map(int, sql("SELECT count(*), count(DISTINCT url) FROM cards").split("|"))
points = call(["http://qdrant:6333/collections/chunks/points/count", {"exact": True}])[0][1]["result"]["count"]
print(f"by source {by_source}; cards {total}; distinct addresses {urls}; indexed chunks {points}")
expect(total >= 1500 and len(by_source) >= 3 and urls == total, f"{total} cards from {len(by_source)} sources")

title("Ingestion again adds nothing (M6I-002)")
k("delete", "job", "ingest-gate", "--ignore-not-found")
k("create", "job", "--from=cronjob/ingestion", "ingest-gate")
k("wait", "--for=condition=complete", "job/ingest-gate", "--timeout=900s")
summary = json.loads(k("logs", "job/ingest-gate").strip().splitlines()[-1])
print(json.dumps(summary))
k("delete", "job", "ingest-gate")
expect(summary["added"] == 0 and int(sql("SELECT count(*) FROM cards")) == total, "no card was added")

title("Search with citations and filters (M06-001, M06-003, M06-004, ETH-004)")
status, held = call(["http://kb:8000/coverage", None])[0]
print(f"GET /coverage {status} {json.dumps(held)}")
searches = [{"query": "tool that helps students plan study time"}]
searches += [{"query": "tool that helps students plan study time", "filters": {"source": s}} for s in by_source]
searches += [{"query": "find broken links", "filters": {"date_from": "2025-01-01", "date_to": "2025-12-31"}}]
known = dict(row.split("|", 1) for row in sql("SELECT id, url FROM cards").split("\n"))
cited = 0
answers = call(*[["http://kb:8000/search", body] for body in searches])
for body, (status, items) in zip(searches, answers, strict=True):
    print(f"POST /search {json.dumps(body)} {status}, {len(items)} items")
    for item in items[:3]:
        print(f"  {item['evidence_id']} {item['source']} {item['url']}")
    expect(items and all(known.get(i["card_id"]) == i["url"] and i["evidence_id"].startswith(i["card_id"] + "#")
                         for i in items), "every result cites a stored card with the same address")
    wanted = body.get("filters", {}).get("source")
    if wanted:
        expect(all(i["source"] == wanted for i in items), f"only {wanted} results")
    cited += len(items)
print(f"{cited} cited results checked")

title("Retrieval quality (M06-006)")
recorded = json.load(open("eval/retrieval/snapshot.json", encoding="utf-8"))["queries"]
answers = call(*[["http://kb:8000/search", {"query": q["query"]}] for q in recorded.values()])
pairs = zip(recorded.values(), answers, strict=True)
same = sum([i["evidence_id"] for i in items] == q["live"] for q, (_, items) in pairs)
expect(same == len(recorded), f"the live search returns the recorded results for {same} of {len(recorded)} queries")
print("$ python eval/retrieval/retrieval_eval.py", flush=True)
measured = subprocess.run([sys.executable, "-B", "eval/retrieval/retrieval_eval.py"], capture_output=True, text=True)
print(measured.stdout.strip() or measured.stderr.strip()[-1500:])
expect(measured.returncode == 0, "scores are not below the baseline")

title("Scouts on demand (M04-002)")
body = {"source": "github", "limit": 3, "query": "study planner"}
status, answer = call(["http://scouts:8000/scout", body])[0]
print(f"POST /scout {json.dumps(body)} {status}, items {len(answer['items'])}, error {answer['error']}")
expect(status == 200 and answer["items"], "on-demand scouting returned items")

title("Scouts on a schedule (M04-002)")
cron = json.loads(k("get", "cronjob", "scouts", "-o", "json"))
print(f"deployed CronJob scouts: schedule '{cron['spec']['schedule']}'")
spec = cron["spec"]
spec["schedule"] = "* * * * *"
pod = spec["jobTemplate"]["spec"]["template"]["spec"]
pod["containers"][0]["command"] = ["python", "-m", "scd_scouts.run", "--limit", "3", "--out", "/data/raw"]
pod["volumes"] = [{"name": "raw-items", "emptyDir": {}}]  # nothing reaches the ingestion job's volume
copy = {"apiVersion": "batch/v1", "kind": "CronJob", "metadata": {"name": CHECK}, "spec": spec}
print(f"temporary copy {CHECK}: every minute, limit 3, scratch volume")
k("apply", "-f", "-", send=json.dumps(copy))
try:
    job = None
    for _ in range(60):
        jobs = json.loads(k("get", "jobs", "-o", "json"))["items"]
        job = next((j for j in jobs if any(o["name"] == CHECK for o in j["metadata"].get("ownerReferences", []))), None)
        if job:
            break
        time.sleep(3)
    expect(job, "the CronJob controller created a job on schedule")
    k("patch", "cronjob", CHECK, "-p", '{"spec":{"suspend":true}}')
    name = job["metadata"]["name"]
    print(f"job {name}, created {job['metadata']['creationTimestamp']}")
    k("wait", "--for=condition=complete", f"job/{name}", "--timeout=300s")
    logs = k("logs", f"job/{name}").strip()
    print(logs)
    expect(all(json.loads(line)["items"] for line in logs.splitlines()), "every source returned items")
finally:
    k("delete", "cronjob", CHECK)
print(k("get", "cronjob", "scouts", "ingestion").strip())
print("\nP04 gate demonstration passed")
