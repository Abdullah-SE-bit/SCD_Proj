#!/usr/bin/env sh
# usage: load_test.sh [SECONDS] [THREADS] [CLUSTER]   (first: cluster_up.sh and deploy.sh)
# Loads the API gateway from a short-lived pod inside the namespace and prints the autoscaler and the gateway pods
# every 15 seconds, then for 60 seconds more. Fails unless the autoscaler added a replica and requests succeeded.
set -eu
export MSYS_NO_PATHCONV=1
seconds=${1:-180}
threads=${2:-32}
cluster=${3:-idea-validator}
k() { kubectl --context "kind-$cluster" -n idea-validator "$@"; }
image=$(k get deploy gateway -o jsonpath='{.spec.template.spec.containers[0].image}')
k delete pod load-test --ignore-not-found >/dev/null
trap 'k delete pod load-test --ignore-not-found >/dev/null' EXIT

k apply -f - >/dev/null <<EOF
apiVersion: v1
kind: Pod
metadata: { name: load-test, labels: { app: load-test } }
spec:
  restartPolicy: Never
  automountServiceAccountToken: false
  enableServiceLinks: false
  securityContext: { runAsNonRoot: true, runAsUser: 10001, runAsGroup: 10001, seccompProfile: { type: RuntimeDefault } }
  containers:
    - name: load
      image: $image
      imagePullPolicy: IfNotPresent
      command:
        - python
        - -c
        - |
          import collections, threading, time, urllib.request
          seen, lock, end = collections.Counter(), threading.Lock(), time.monotonic() + $seconds
          def ask():
              while time.monotonic() < end:
                  try:
                      urllib.request.urlopen("http://gateway:8000/health", timeout=10).read()
                      outcome = "ok"
                  except OSError as error:
                      outcome = type(error).__name__
                  with lock:
                      seen[outcome] += 1
          workers = [threading.Thread(target=ask) for _ in range($threads)]
          for worker in workers: worker.start()
          for worker in workers: worker.join()
          print(f"load: {sum(seen.values())} requests in $seconds s with $threads threads: {dict(seen)}")
      resources:
        requests: { cpu: 100m, memory: 64Mi }
        limits: { cpu: "1", memory: 256Mi }
      securityContext:
        allowPrivilegeEscalation: false
        capabilities: { drop: [ALL] }
        readOnlyRootFilesystem: true
EOF

sample() {
  echo "--- $(date -u +%FT%TZ)"
  k get hpa gateway --no-headers
  k top pods -l app=gateway --no-headers || true
}
peak=0
sample
end=$(($(date +%s) + seconds + 60))
while [ "$(date +%s)" -lt "$end" ]; do
  sleep 15
  sample
  now=$(k get deploy gateway -o jsonpath='{.status.readyReplicas}')
  [ "${now:-0}" -le "$peak" ] || peak=$now
done
k wait --for=jsonpath='{.status.phase}'=Succeeded pod/load-test --timeout=120s >/dev/null
result=$(k logs load-test)
echo "$result"
echo "most ready gateway replicas: $peak"
k describe hpa gateway | sed -n '/Events:/,$p'
case $result in *"'ok'"*) ;; *) echo "FAIL: no request succeeded" >&2; exit 1 ;; esac
[ "$peak" -ge 2 ] || { echo "FAIL: the autoscaler added no replica" >&2; exit 1; }
echo "PASS: load test"
