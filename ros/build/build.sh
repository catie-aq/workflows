#!/usr/bin/env bash
# Build the colcon workspace `ws`: RelWithDebInfo, C and C++ compiled with
# --coverage (gcov), through ccache. Runs from the root of the repository.
#
# Environment:
#   DISTRIBUTION  ROS distribution (default: $ROS_DISTRO)
#   CCACHE_DIR    ccache directory (default: ./.ccache)
set -euo pipefail
# shellcheck source=ros/setup/common.sh disable=SC1091
source "$(dirname "$0")/../setup/common.sh"

workspace=ws
distro="$(resolve_distro "${DISTRIBUTION:-}")" ||
  fail build "No ROS distribution: set the distribution input or ROS_DISTRO."
[ -f "$(ros_setup_file "${distro}")" ] ||
  fail build "$(ros_setup_file "${distro}") is missing: run in a ros:${distro} image."
[ -d "${workspace}" ] || fail build "Workspace ${workspace} not found: run ros/setup first."
source_setup "$(ros_setup_file "${distro}")"

apt_install ccache || fail build "Cannot install ccache: check the apt mirrors."
CCACHE_DIR="${CCACHE_DIR:-$(pwd)/.ccache}"
export CCACHE_DIR
CCACHE_BASEDIR="$(cd "${workspace}" && pwd)"
export CCACHE_BASEDIR
export CCACHE_MAXSIZE=500M
ccache --zero-stats >/dev/null || fail build "ccache failed to start: check CCACHE_DIR."

args=(build --event-handlers console_cohesion+ summary+ status- desktop_notification-)
# --cmake-args takes every following argument: keep it last.
args+=(
  --cmake-args
  -DCMAKE_BUILD_TYPE=RelWithDebInfo
  "-DCMAKE_C_FLAGS=--coverage"
  "-DCMAKE_CXX_FLAGS=--coverage"
  "-DCMAKE_EXE_LINKER_FLAGS=--coverage"
  "-DCMAKE_SHARED_LINKER_FLAGS=--coverage"
  -DCMAKE_C_COMPILER_LAUNCHER=ccache
  -DCMAKE_CXX_COMPILER_LAUNCHER=ccache
)

cd "${workspace}"
echo "+ colcon ${args[*]}"
if ! colcon "${args[@]}"; then
  echo "::error title=ros-build::colcon build failed."
  exit 1
fi

group "ccache statistics"
ccache --show-stats
endgroup
