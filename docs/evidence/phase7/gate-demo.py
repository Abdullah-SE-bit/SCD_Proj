"""P07 gate demonstration on the cluster: one real Discover run through the public entry point, ending in ranked
gap-based ideas that each carry a verdict card with cited evidence.

usage, from the repository root:  python docs/evidence/phase7/gate-demo.py [CONTEXT]
Port-forwards the ingress, signs up a throw-away student (random password, never printed) and stops at the first
failed expectation. A verdict can be any of the four; one run measures no quality.
"""

import json
import secrets
import subprocess
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
CONTEXT = sys.argv[1] if len(sys.argv) > 1 else "kind-idea-validator"
PORT = 18082
BASE = f"http://127.0.0.1:{PORT}/api"
PROFILE = {"skills": ["python", "react"], "interests": ["developer tools", "education"], "compute": "laptop",
           "goal": "portfolio", "hours_per_week": 12, "weeks_available": 12, "team_size": 2}


def expect(truth, what):
    if not truth:
        sys.exit(f"FAIL: {what}")
    print(f"OK: {what}", flush=True)


def call(method, path, body=None, token=None):
    data = None if body is None else json.dumps(body).encode()
    headers = {"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})}
    request = urllib.request.Request(BASE + path, data, headers, method=method)
    with urllib.request.urlopen(request, timeout=90) as reply:
        return reply.status, json.load(reply)


def main():
    forward = subprocess.Popen(["kubectl", "--context", CONTEXT, "-n", "ingress", "port-forward", "svc/traefik",
                                f"{PORT}:80"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                call("GET", "/health")
                break
            except OSError:
                time.sleep(0.5)
        login = {"email": f"gate-{secrets.token_hex(6)}@example.org", "password": secrets.token_urlsafe(18)}
        expect(call("POST", "/auth/register", login)[0] == 201, "a student registers through the ingress")
        token = call("POST", "/auth/login", login)[1]["token"]
        expect(call("PUT", "/profile", PROFILE, token)[0] == 200, "the student saves a profile")
        status, started = call("POST", "/discover", {}, token)
        expect(status == 200 and started.get("run_id"), "a Discover run starts with the niche left open")
        run_id = started["run_id"]
        print(f"run {run_id}")
        began, last, view = time.monotonic(), None, {}
        while time.monotonic() - began < 1800:
            view = call("GET", f"/runs/{run_id}", token=token)[1]
            now = (view.get("state"), len(view.get("debate") or []))
            if now != last:
                last = now
                print(f"  +{time.monotonic() - began:6.0f}s state={now[0]} debate_entries={now[1]}", flush=True)
            if view.get("state") in ("done", "failed"):
                break
            time.sleep(10)
        print(json.dumps({"state": view.get("state"), "error": view.get("error"), "usage": view.get("usage")}))
        expect(view.get("state") == "done", "the run ends done")
        found = view.get("discover") or {}
        ideas = found.get("ideas") or []
        print("niches", json.dumps(found.get("niches")), "rounds", found.get("rounds"))
        expect(ideas, f"{len(ideas)} ranked ideas")
        cards = 0
        for idea in ideas:
            print(json.dumps({k: idea.get(k) for k in ("rank", "title", "run_id", "state", "verdict", "gaps",
                                                       "error")}, ensure_ascii=False))
            if not idea.get("run_id"):
                continue
            card = call("GET", f"/runs/{idea['run_id']}", token=token)[1].get("card")
            if not card:
                continue
            cards += 1
            evidence = {item["evidence_id"]: item for item in card["evidence"]}
            for score in card["verdict"]["scores"]:
                links = [evidence.get(cited, {}).get("url") for cited in score["evidence_ids"]]
                print(f"    {score['dimension']}: {score['score']} ({score['model']}) {links}")
                expect(all(link and link.startswith("http") for link in links), "the score cites web evidence")
            print("    abstained", [(a["dimension"], a["reason"][:100]) for a in card["abstained"]])
        expect(cards >= 1, f"{cards} ideas carry a verdict card")
        expect(all(idea.get("gaps") for idea in ideas), "every ranked idea names the gap it comes from")
        print("PASS: P07 gate demonstration")
    finally:
        forward.terminate()


if __name__ == "__main__":
    main()
