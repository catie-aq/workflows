#!/bin/sh
# Prepare the files of the release pull request, before tagpr raises the version.
#
# For a Python project, the version of the last tag is put back in pyproject.toml.
# tagpr replaces the version of the last tag by the next one. When the file holds
# another version (a release merged but never published, a manual edit), it would
# find nothing to replace and keep that version, whatever the labels say.
# Without any tag the file is left alone: its version is the first release.
# For a Zephyr application, tagpr has no version file: the next version is written
# in VERSION, even without any tag.
# A repository of actions and a Docker image have no version file: nothing else
# to prepare.
#
# Usage: prepare.sh <uv|poetry|zephyr|actions|docker> <directory>; tagpr sets TAGPR_CURRENT_VERSION
# and TAGPR_NEXT_VERSION, and passes TAGPR_RELEASE_BRANCH. It runs this only
# outside of a release.
set -eu
# tagpr builds its commit on the tip of the branch, from the files found here. A
# merge made since the checkout would be undone: start from the same files.
git reset --quiet --hard "origin/$TAGPR_RELEASE_BRANCH"
# Without a configuration of the release notes, the project gets ours. GitHub reads
# it on the branch: it counts once this pull request is merged.
if [ ! -e .github/release.yml ] && [ ! -e .github/release.yaml ]; then
  mkdir -p .github
  cp "$(dirname "$0")/release.yml" .github/release.yml
  git add -f .github/release.yml
fi
if [ "$1" = zephyr ]; then
  exec python3 -I "$(dirname "$0")/write_version.py" "$2"
fi
case "$1" in actions | docker) exit 0 ;; esac
[ "$TAGPR_CURRENT_VERSION" != 0.0.0 ] || exit 0
cd "$2"
case "$1" in
  uv) uv version --frozen "$TAGPR_CURRENT_VERSION" ;;
  poetry) poetry version "$TAGPR_CURRENT_VERSION" ;;
esac
