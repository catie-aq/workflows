#!/usr/bin/env bash
# Compares the Secret of a deployed fixture release with expected-secret.json,
# next to this script: same keys, same bytes. The values are FAKE test values
# (see internal.yml), yet only key names are printed.
#
# Usage: check-secret.sh RELEASE      (namespace: NAMESPACE, default ci-workflows)
# Needs kubectl (with access to the cluster) and jq.
#
# The bytes are compared through files, with cmp: $(...) would drop a trailing
# newline and hide a difference.
set -euo pipefail

release="${1:?usage: check-secret.sh RELEASE}"
namespace="${NAMESPACE:-ci-workflows}"
expected_file="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/expected-secret.json"

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT

kubectl -n "$namespace" get secret "$release" -o json >"$work/secret.json"

expected=$(jq -r 'keys | length' "$expected_file")
deployed=$(jq -r '.data // {} | keys | length' "$work/secret.json")
echo "keys: expected $expected, deployed $deployed"
if [ "$deployed" != "$expected" ]; then
  echo "::error title=internal::The Secret $release has $deployed keys, $expected expected."
  exit 1
fi

for key in $(jq -r 'keys[]' "$expected_file"); do
  jq -j --arg k "$key" '.[$k]' "$expected_file" >"$work/expected"
  # A missing key is null: error() fails on it, with no value to show.
  if ! jq -j --arg k "$key" '(.data[$k] // error("missing")) | @base64d' "$work/secret.json" >"$work/actual" 2>/dev/null; then
    echo "::error title=internal::The Secret $release has no key $key, or its value is not base64."
    exit 1
  fi
  if cmp -s "$work/expected" "$work/actual"; then
    echo "$key: identical ($(wc -c <"$work/expected") bytes)"
  else
    echo "::error title=internal::The Secret $release differs from the expected value for key $key."
    exit 1
  fi
done
