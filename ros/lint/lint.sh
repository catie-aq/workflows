#!/usr/bin/env bash
# Static checks of the ROS 2 packages of a source tree, without building them:
# package.xml against its schema (ament_xmllint) and CMakeLists.txt style
# (ament_lint_cmake). Trees marked COLCON_IGNORE or AMENT_IGNORE are skipped.
#
# Environment:
#   LINT_PATH     source tree to check (default: ws/src)
#   DISTRIBUTION  ROS distribution (default: $ROS_DISTRO)
set -euo pipefail
# shellcheck source=ros/setup/common.sh disable=SC1091
source "$(dirname "$0")/../setup/common.sh"

lint_path="${LINT_PATH:-ws/src}"
distro="$(resolve_distro "${DISTRIBUTION:-}")" ||
  fail lint "No ROS distribution: set the distribution input or ROS_DISTRO."
[ -f "$(ros_setup_file "${distro}")" ] ||
  fail lint "$(ros_setup_file "${distro}") is missing: run in a ros:${distro} image."
source_setup "$(ros_setup_file "${distro}")"
[ -d "${lint_path}" ] || fail lint "LINT_PATH ${lint_path} is not a directory: run ros/setup first."

tree_packages "${lint_path}"
packages=("${TREE_PACKAGES[@]}")
echo "${#packages[@]} packages under ${lint_path}"

status=0
results=()
report() {
  local name="$1" code="$2"
  if [ "${code}" -eq 0 ]; then
    results+=("| \`${name}\` | :white_check_mark: |")
  else
    results+=("| \`${name}\` | :x: |")
    echo "::error title=ros-lint::${name} reported errors."
    status=1
  fi
}

if [ "${#packages[@]}" -gt 0 ]; then
  group "ament_xmllint (package.xml)"
  set +e
  ament_xmllint "${packages[@]/%//package.xml}"
  code=$?
  set -e
  endgroup
  report "ament_xmllint" "${code}"
fi

cmake_files=()
for dir in "${packages[@]}"; do
  if [ -f "${dir}/CMakeLists.txt" ]; then
    cmake_files+=("${dir}/CMakeLists.txt")
  fi
done
if [ "${#cmake_files[@]}" -gt 0 ]; then
  group "ament_lint_cmake (CMakeLists.txt)"
  set +e
  ament_lint_cmake "${cmake_files[@]}"
  code=$?
  set -e
  endgroup
  report "ament_lint_cmake" "${code}"
fi

summary="$(
  printf '## Lint ROS 2\n\n| Outil | Résultat |\n| ----- | -------- |\n'
  printf '%s\n' "${results[@]}"
)"
echo "${summary}"
if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
  printf '%s\n\n' "${summary}" >>"${GITHUB_STEP_SUMMARY}"
fi
exit "${status}"
