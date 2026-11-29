"""P05 gate demonstration on the cluster: one real Validate run through the public entry point, watched live, ending
in a card whose scores link to the evidence they cite (VAL-006).

usage, from the repository root:  python docs/evidence/phase5/gate-demo.py [CONTEXT]
Port-forwards the ingress, signs up a throw-away student (random password, never printed) and stops at the first
failed expectation. The verdict can be any of the four; one run measures no quality.
"""

import json
import secrets
import subprocess
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
CONTEXT = sys.argv[1] if len(sys.argv) > 1 else "kind-idea-validator"
KUBE = ["kubectl", "--context", CONTEXT]
PORT = 18081
BASE = f"http://127.0.0.1:{PORT}/api"
IDEA = "An AI tool that screens job candidates and schedules interviews for small businesses"
PROFILE = {"skills": ["python", "react"], "interests": ["machine learning"], "compute": "laptop", "goal": "portfolio",
           "hours_per_week": 12, "weeks_available": 12, "team_size": 2}


def expect(truth, what):
    if not truth:
        sys.exit(f"FAIL: {what}")
    print(f"OK: {what}", flush=True)


def request(method, path, body=None, token=None):
    data = None if body is None else json.dumps(body).encode()
    headers = {"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})}
    return urllib.request.Request(BASE + path, data, headers, method=method)


def call(method, path, body=None, token=None):
    with urllib.request.urlopen(request(method, path, body, token), timeout=60) as reply:
        return reply.status, json.load(reply)


def watch(run_id, token):
    """Every progress event of the stream, printed as it arrives."""
    began, seen, view = time.monotonic(), [], None
    with urllib.request.urlopen(request("GET", f"/runs/{run_id}/events", token=token), timeout=300) as stream:
        for line in stream:
            if not line.startswith(b"data:"):
                continue
            view = json.loads(line[5:])
            spend = view.get("spend") or {}
            now = (view.get("state"), spend.get("model_calls"), spend.get("tokens"))
            if not seen or seen[-1][1] != now:
                seen.append((round(time.monotonic() - began, 1), now))
                print(f"  +{seen[-1][0]:>6}s state={now[0]} model_calls={now[1]} tokens={now[2]}", flush=True)
    return seen, view


def main():
    forward = subprocess.Popen([*KUBE, "-n", "ingress", "port-forward", "svc/traefik", f"{PORT}:80"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
        status, started = call("POST", "/validate", {"idea": IDEA}, token)
        expect(status == 200 and started.get("run_id"), f"a Validate run starts for: {IDEA}")
        run_id = started["run_id"]
        print(f"run {run_id}")
        seen, view = watch(run_id, token)
        expect(view and view["state"] == "done", f"the run ends done (state {view and view['state']}, "
                                                 f"error {view and view.get('error')})")
        expect(len({state for _, (state, _, _) in seen}) >= 3, "progress arrived while the run worked")
        card = view["card"]
        verdict = card["verdict"]
        print(f"verdict {verdict['verdict']} score {verdict['score']} confidence {verdict['confidence']} "
              f"{verdict['stability']}")
        print(f"reasons {verdict['reasons']}")
        print("gates", verdict["gate_reasons"])
        evidence = {item["evidence_id"]: item for item in card["evidence"]}
        for score in verdict["scores"]:
            print(f"  {score['dimension']}: {score['score']} ({score['model']}) cites")
            for cited in score["evidence_ids"]:
                print(f"      {cited} {evidence.get(cited, {}).get('url')}")
        print("abstained", [(a["dimension"], a["reason"][:120]) for a in card["abstained"]])
        print("challenge notes", card["challenge"]["notes"])
        expect(len(verdict["scores"]) >= 1, f"{len(verdict['scores'])} of 6 dimensions are scored")
        expect(all(cited in evidence and evidence[cited]["url"].startswith("http")
                   for score in verdict["scores"] for cited in score["evidence_ids"]),
               "every score cites retrieved evidence with a web address")
        status, history = call("GET", "/ideas", token=token)
        expect(history["ideas"][0]["verdict"]["verdict"] == verdict["verdict"], "the verdict is in the history")
        replay = subprocess.run([*KUBE, "-n", "idea-validator", "exec", "deploy/agentops", "--", "python", "-m",
                                 "scd_agentops.replay", run_id], capture_output=True, text=True, timeout=120)
        decisions = [json.loads(line) for line in replay.stdout.splitlines()
                     if line.startswith("{") and '"decision"' in line]
        expect(replay.returncode == 0 and decisions and all(d["result"] == "same" for d in decisions),
               "the traced verdict decision replays to the same answer")
        print("PASS: P05 gate demonstration")
    finally:
        forward.terminate()


if __name__ == "__main__":
    main()
