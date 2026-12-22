#!/usr/bin/env bash
# Prepare the colcon workspace `ws`: sources copied to ws/src/project, upstream
# repositories imported into ws/src, system dependencies with rosdep.
# Runs from the root of the repository (GITHUB_WORKSPACE).
#
# Environment:
#   SOURCE_DIRECTORY  required, relative path of the sources inside the repository
#   REPOS_FILE        optional, relative path of a .repos file imported with vcs
#   DISTRIBUTION      ROS distribution (default: $ROS_DISTRO of the image)
#   GIT_TOKEN         token for private https://github.com/ repositories; it reaches
#                     `vcs import` only, as an HTTP header
set -euo pipefail
# shellcheck source=ros/setup/common.sh disable=SC1091
source "$(dirname "$0")/common.sh"

workspace=ws
token="${GIT_TOKEN:-}"
# Nothing started from here on (rosdep, apt) inherits the token.
unset GIT_TOKEN

# A relative path that stays inside the repository: no absolute path, no ".." part.
inside_repository() {
  case "$1" in
    "" | /* | .. | ../* | */.. | */../*) return 1 ;;
  esac
}

source_directory="${SOURCE_DIRECTORY:-}"
repos_file="${REPOS_FILE:-}"
if [ -z "${source_directory}" ]; then
  fail setup "SOURCE_DIRECTORY is required and must be a relative path inside the repository."
fi
inside_repository "${source_directory}" ||
  fail setup "SOURCE_DIRECTORY '${source_directory}' must be a relative path inside the repository."
if [ -n "${repos_file}" ]; then
  inside_repository "${repos_file}" ||
    fail setup "REPOS_FILE '${repos_file}' must be a relative path inside the repository."
fi
# Resolved, so that every spelling ("./ws", "ws/./src") is recognised.
resolved_source="$(realpath -m -- "${source_directory}")"
resolved_workspace="$(realpath -m -- "${workspace}")"
case "${resolved_source}/" in
  "${resolved_workspace}/"*)
    fail setup "SOURCE_DIRECTORY '${source_directory}' is inside the workspace ${workspace}, which this action writes: choose the directory of the sources."
    ;;
esac
[ -d "${source_directory}" ] || fail setup "SOURCE_DIRECTORY '${source_directory}' is not a directory."
if [ -n "${repos_file}" ] && [ ! -f "${repos_file}" ]; then
  fail setup "REPOS_FILE '${repos_file}' does not exist."
fi

# colcon would succeed without building anything on a tree with no package.
tree_packages "${source_directory}"
if [ "${#TREE_PACKAGES[@]}" -eq 0 ]; then
  fail setup "No ROS package in ${source_directory}."
fi

distro="$(resolve_distro "${DISTRIBUTION:-}")" ||
  fail setup "No ROS distribution: set the distribution input or ROS_DISTRO."
export ROS_DISTRO="${distro}"
if [ ! -f "$(ros_setup_file "${distro}")" ]; then
  fail setup "$(ros_setup_file "${distro}") is missing: run in a ros:${distro} image."
fi

mkdir -p "${workspace}/src/project"
# The repository root holds the workspace itself and the ccache directory: leave
# those two out, or the workspace would be copied into itself.
copy_sources() {
  if [ "${resolved_source}" = "$(pwd -P)" ]; then
    find "${source_directory}/" -mindepth 1 -maxdepth 1 ! -name "${workspace}" ! -name .ccache \
      -exec cp -a -t "${workspace}/src/project/" {} +
  else
    cp -a "${source_directory}/." "${workspace}/src/project/"
  fi
}
copy_sources ||
  fail setup "Cannot copy ${source_directory} into ${workspace}/src/project: check its permissions."

if [ -n "${repos_file}" ]; then
  # A repository imported over a folder of the workspace would merge into it.
  clashes="$(python3 - "${repos_file}" "${workspace}/src" <<'PY'
import sys
from pathlib import Path

import yaml

try:
    data = yaml.safe_load(Path(sys.argv[1]).read_text(encoding="utf-8")) or {}
    repositories = data.get("repositories") or {}
    if not isinstance(repositories, dict):
        raise ValueError("'repositories' must be a mapping")
except (yaml.YAMLError, AttributeError, ValueError) as error:
    sys.exit(f"{sys.argv[1]} is not a valid .repos file ({error}): expected 'repositories:' with one entry per repository.")
print(", ".join(name for name in repositories if (Path(sys.argv[2]) / name).exists()))
PY
  )" || fail setup "REPOS_FILE '${repos_file}' is not a valid .repos file: expected a 'repositories:' mapping with one entry per repository."
  if [ -n "${clashes}" ]; then
    fail setup "REPOS_FILE '${repos_file}' lists folders already in ${workspace}/src: ${clashes}."
  fi

  group "Import ${repos_file}"
  # Sources checked out by another user (actions/checkout on the host) stay usable by git.
  git config --global --add safe.directory '*'
  import_env=(GIT_TERMINAL_PROMPT=0)
  if [ -n "${token}" ]; then
    header="$(printf 'x-access-token:%s' "${token}" | base64 -w0)"
    echo "::add-mask::${token}"
    echo "::add-mask::${header}"
    import_env+=(
      GIT_CONFIG_COUNT=1
      GIT_CONFIG_KEY_0=http.https://github.com/.extraheader
      "GIT_CONFIG_VALUE_0=AUTHORIZATION: basic ${header}"
    )
  fi
  # Exported in a subshell: the arguments of a process are visible to all the others.
  if ! (
    export "${import_env[@]}"
    vcs import --recursive --shallow --input "${repos_file}" "${workspace}/src"
  ); then
    endgroup
    if [ -z "${token}" ]; then
      fail setup "vcs import failed: wrong url or version in ${repos_file}, or a private dependency. A private one needs the organisation secret CI_ROS_RO, shared with this repository and passed with 'secrets: inherit'."
    fi
    fail setup "vcs import of ${repos_file} failed."
  fi
  endgroup
fi

# rosdep only sees the packages colcon builds: ignored trees (COLCON_IGNORE,
# AMENT_IGNORE) and vendored sources are left out.
source_setup "$(ros_setup_file "${distro}")"
package_paths "${workspace}/src" ||
  fail setup "No ROS package found under ${workspace}/src after the import: check SOURCE_DIRECTORY and the .repos file."
paths=("${PACKAGE_PATHS[@]}")
printf 'rosdep paths:\n'
printf '  %s\n' "${paths[@]}"

group "rosdep install (${distro})"
if [ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]; then
  as_root rosdep init || fail setup "rosdep init failed: check network access and permissions."
fi
rosdep_update "${distro}" ||
  fail setup "rosdep update failed after 3 attempts: check access to raw.githubusercontent.com."
apt_update_once || fail setup "apt-get update failed: check the apt mirrors."
# Through as_root (sudo -E off root): rosdep's own sudo would drop DEBIAN_FRONTEND.
as_root rosdep install --from-paths "${paths[@]}" --ignore-src -y -q --rosdistro "${distro}" ||
  fail setup "rosdep install failed: a dependency has no rosdep key or cannot be installed; check the package.xml files and the .repos file."
endgroup

group "rosdep check"
rosdep check --from-paths "${paths[@]}" --ignore-src --rosdistro "${distro}" ||
  fail setup "rosdep check failed: some dependencies are still missing after the install; check the package.xml files."
endgroup
