#!/usr/bin/env bash
# Environment: IMAGE (image name without tag), SOURCE_TAG (tag already pushed),
# VERSION (X.Y.Z tag to add), COMMIT (commit the image was built from).
# Docker must be logged in to the registry, with buildx set up.
set -euo pipefail

fail() {
  echo "::error title=docker-tag::$1"
  exit 1
}

if [[ ! "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  fail "\"$VERSION\" is not a version X.Y.Z."
fi
target="$IMAGE:$VERSION"

errors=$(mktemp)
trap 'rm -f "$errors"' EXIT

if ! image=$(docker buildx imagetools inspect "$target" --format '{{json .Image}}' 2>"$errors"); then
  error=$(<"$errors")
  # Only a missing tag may be created: any other failure says nothing about it.
  if [[ "$error" != *"$target: not found" ]]; then
    fail "Could not read $target: ${error//$'\n'/ }"
  fi
  # By default, a single-platform image is wrapped in a new index: the version
  # would not have the digest of the tag it numbers.
  docker buildx imagetools create --prefer-index=false --tag "$target" "$IMAGE:$SOURCE_TAG" ||
    fail "Could not add the tag $target to $IMAGE:$SOURCE_TAG: see the output above."
  echo "$IMAGE:$SOURCE_TAG published as $target."
  exit 0
fi

# An image gives one object, an index one per platform.
revision=$(jq -r '[.. | .Labels? // empty | .["org.opencontainers.image.revision"]? // empty] | unique | join(" ")' <<<"$image") ||
  fail "Could not read the revision of $target with jq: see the output above."

if [ "$revision" != "$COMMIT" ]; then
  fail "$target is already published from another commit (revision: ${revision:-none}, expected: $COMMIT). A published version is never replaced."
fi
echo "$target is already published from this commit."
