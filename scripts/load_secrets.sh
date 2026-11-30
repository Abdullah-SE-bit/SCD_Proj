#!/usr/bin/env sh
# Copy the external API keys from .env into the cluster secret "api-keys" without printing them.
# usage: load_secrets.sh [CLUSTER]      ENV_FILE=path (default .env), NAMESPACE=name (default idea-validator)
#
# Only the names below are copied; empty or missing ones are skipped and whatever the secret already holds is kept.
# Values go to kubectl on standard input only: no temporary file, no command argument, so the same script works in
# Git Bash on Windows (where kubectl cannot open Git Bash paths such as /tmp), Linux and macOS.
set -eu
cluster=${1:-idea-validator}
namespace=${NAMESPACE:-idea-validator}
secret=api-keys
names='HOSTED_LLM_BASE_URL HOSTED_LLM_API_KEY HOSTED_LLM_MODEL GEMINI_API_KEY GITHUB_API_TOKEN PRODUCT_HUNT_TOKEN JWT_SIGNING_KEY'

fail() { echo "FAIL: $1" >&2; exit 1; }
cd "$(dirname "$0")/.."
env_file=${ENV_FILE:-.env}
[ -r "$env_file" ] || fail "$env_file not found; copy .env.example to .env and fill it in"

k() { kubectl --context "kind-$cluster" -n "$namespace" "$@"; }

# The last assignment of $1 in the file, without a Windows carriage return or byte order mark.
value_of() {
  awk -v name="$1" 'NR == 1 { sub(/^\357\273\277/, "") }
    index($0, name "=") == 1 { value = substr($0, length(name) + 2); sub(/\r$/, "", value) }
    END { printf "%s", value }' "$env_file"
}

loaded=
for name in $names; do
  value=$(value_of "$name") || fail "cannot read $env_file"
  [ -n "$value" ] || continue
  # A secret written by plain "kubectl apply" carries a last-applied annotation (a copy of its values). While it is
  # there, a server-side apply takes over those keys and deletes the ones it does not send, so remove it first.
  if [ -z "$loaded" ] && k get secret "$secret" >/dev/null 2>&1; then
    k annotate secret "$secret" kubectl.kubernetes.io/last-applied-configuration- >/dev/null 2>&1 ||
      fail "could not prepare secret $secret"
  fi
  quoted=$(printf '%s' "$value" | sed "s/'/''/g")   # inside a single-quoted YAML string
  # One field manager per key: applying one key never removes another. printf is a shell builtin, so the value is
  # not visible in the process list. kubectl's own error text is dropped in case it repeats the input.
  printf "apiVersion: v1\nkind: Secret\nmetadata: { name: %s, namespace: %s }\nstringData:\n  %s: '%s'\n" \
    "$secret" "$namespace" "$name" "$quoted" |
    k apply --server-side --force-conflicts --field-manager="load-secrets-$(echo "$name" | tr _ -)" -f - \
      >/dev/null 2>&1 || fail "could not store $name; is cluster kind-$cluster running, namespace $namespace there?"
  loaded="$loaded $name"
done
unset value quoted
[ -n "$loaded" ] || fail "no API key has a value in $env_file; the cluster was not changed"

# Read back the key names only (never the values) and check each loaded key is there.
stored=$(k get secret "$secret" -o 'go-template={{range $key, $value := .data}}{{$key}} {{end}}') ||
  fail "could not read back secret $secret"
for name in $loaded; do
  case " $stored " in *" $name "*) ;; *) fail "$name is missing from secret $secret" ;; esac
done
echo "loaded:$loaded"
echo "secret $secret holds: $stored"
