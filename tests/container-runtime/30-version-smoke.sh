#!/usr/bin/env bash
# Version smoke: runs the BUILT image's `ggen --version`.
# Exit taxonomy: 0 ALIVE | 1 FAIL (assertion refused) | 2 usage/subject error | 3 LOUD_SKIP
# Image: $GGEN_ECOSYSTEM_IMAGE (default ggen-ecosystem:test, as tests/test_container_smoke.sh).
# Runtime: docker, else podman. This script never builds; build is the designated owner's step.
set -euo pipefail
root="${1:-.}"
subject="$root/Dockerfile"
image="${GGEN_ECOSYSTEM_IMAGE:-ggen-ecosystem:test}"

if [ ! -f "$subject" ]; then
  printf '%s\n' "ERROR container-runtime-contract version-smoke: missing $subject" >&2
  exit 2
fi

# The Dockerfile must not mask the build-time smoke with `|| true`.
if grep -Eq '^[[:space:]]*RUN[[:space:]]+ggen[[:space:]]+--version[[:space:]]*\|\|[[:space:]]*true' "$subject"; then
  printf '%s\n' "FAIL container-runtime-contract version-smoke: Dockerfile masks 'ggen --version' with '|| true'" >&2
  exit 1
fi

rt=""
for cand in docker podman; do
  if command -v "$cand" >/dev/null 2>&1 && "$cand" info >/dev/null 2>&1; then
    rt="$cand"
    break
  fi
done
if [ -z "$rt" ]; then
  printf '%s\n' "LOUD_SKIP container-runtime-contract version-smoke: requires a reachable docker or podman daemon (\`docker info\` or \`podman info\` exit 0) and image '$image' (build: docker build --load -t $image $root)" >&2
  exit 3
fi

if ! "$rt" image inspect "$image" >/dev/null 2>&1; then
  printf '%s\n' "LOUD_SKIP container-runtime-contract version-smoke: image '$image' not present in $rt (build: $rt build -t $image $root, or set GGEN_ECOSYSTEM_IMAGE)" >&2
  exit 3
fi

rc=0
out="$("$rt" run --rm "$image" ggen --version 2>&1)" || rc=$?
if [ "$rc" -ne 0 ]; then
  printf '%s\n' "FAIL container-runtime-contract version-smoke: '$rt run $image ggen --version' exit $rc: $out" >&2
  exit 1
fi
if ! printf '%s\n' "$out" | grep -Eq '[0-9]+\.[0-9]+(\.[0-9]+)?'; then
  printf '%s\n' "FAIL container-runtime-contract version-smoke: output not version-like: $out" >&2
  exit 1
fi
printf '%s\n' "ALIVE container-runtime-contract version-smoke ($rt $image: $out)"
