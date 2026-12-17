#!/usr/bin/env bash
# Environment: IMAGE (image to test), TEST_FILE (Compose file), PROJECT
# (Compose project name, unique to the run: two jobs of a run share it, which
# is safe because each runner has its own Docker).
set -euo pipefail

if [ ! -f "$TEST_FILE" ]; then
  echo "::error title=docker-test::No file $TEST_FILE in the repository (test-file)."
  exit 1
fi

if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  echo "::error title=docker-test::The image $IMAGE is not in the Docker of the runner: build it with load: \"true\" in docker-build before this step."
  exit 1
fi

compose() { docker compose --project-name "$PROJECT" --file "$TEST_FILE" "$@"; }

trap 'compose down --volumes --remove-orphans --timeout 5 >/dev/null 2>&1 || true' EXIT

if ! compose up --detach --no-build --pull missing --wait --wait-timeout 120; then
  compose ps --all || true
  compose logs --no-color || true
  echo "::error title=docker-test::Compose could not start the image, or it did not become healthy (stopped, unhealthy, or no healthy status within 2 minutes): see the output above."
  exit 1
fi

# Without a healthcheck, --wait accepts a container that stops a second later.
checked=false
ids=$(compose ps --quiet)
for id in $ids; do
  seen=$(docker inspect --format '{{.Config.Image}} {{if .State.Health}}{{.State.Health.Status}}{{end}}' "$id")
  if [ "$seen" = "$IMAGE healthy" ]; then checked=true; fi
done
if [ "$checked" = false ]; then
  echo "::error title=docker-test::No service of $TEST_FILE runs the image $IMAGE with a healthcheck: nothing was tested."
  exit 1
fi
echo "$IMAGE is healthy."
