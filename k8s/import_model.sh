#!/usr/bin/env sh
# Copies the trained model into the cluster's model volume through the model-import Job, which checks it against the
# checksum in model.yaml before the model server may load it (K8S-003, FT-007). Safe to run again.
# usage: import_model.sh path/to/scorer-q4_k_m.gguf [CLUSTER]   Needs kubectl. On Windows use Git Bash.
set -eu
export MSYS_NO_PATHCONV=1   # Git Bash must not rewrite paths on their way into a container
file=${1:?usage: import_model.sh path/to/model.gguf [cluster]}
[ -f "$file" ] || { echo "no such file: $file" >&2; exit 1; }
folder=$(cd "$(dirname "$file")" && pwd)
name=$(basename "$file")
cluster=${2:-idea-validator}
cd "$(dirname "$0")"
k() { kubectl --context "kind-$cluster" -n idea-validator "$@"; }

k apply -f namespace.yaml -f model.yaml >/dev/null
k delete job model-import --ignore-not-found >/dev/null
k apply -f model-import.yaml >/dev/null
k wait --for=condition=Ready pod -l job-name=model-import --timeout=300s
pod=$(k get pod -l job-name=model-import -o name)
pod=${pod#pod/}
echo "copying $name (about a gigabyte; a few minutes)"
# a relative source path: kubectl cp reads a drive letter such as C: as a pod name
(cd "$folder" && k cp "$name" "$pod:/models/incoming.gguf")
k exec "$pod" -- touch /tmp/copied
k wait --for=condition=complete job/model-import --timeout=600s || { k logs job/model-import >&2; exit 1; }
k logs job/model-import
k rollout restart deploy/model-server >/dev/null
k rollout status deploy/model-server --timeout=600s
