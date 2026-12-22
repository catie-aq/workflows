#!/usr/bin/env bash
# Test the built colcon workspace `ws`, then summarise results and coverage
# (pytest-cov for Python, gcovr for C and C++). Runs from the root of the repository.
#
# Environment:
#   DISTRIBUTION  ROS distribution (default: $ROS_DISTRO)
#   REPORT_TITLE  title of the Markdown summary (default: Tests ROS 2 (<distribution>))
#   REPORT_DIR    directory receiving JUnit and coverage files, relative to the
#                 starting directory (default: ws/test-reports)
set -euo pipefail
# shellcheck source=ros/setup/common.sh disable=SC1091
source "$(dirname "$0")/../setup/common.sh"
scripts="$(cd "$(dirname "$0")" && pwd)"

workspace=ws
distro="$(resolve_distro "${DISTRIBUTION:-}")" ||
  fail test "No ROS distribution: set the distribution input or ROS_DISTRO."
# Relative to the directory the script is started from, not to the workspace.
report_dir="${REPORT_DIR:-${workspace}/test-reports}"
case "${report_dir}" in
  /*) ;;
  *) report_dir="$(pwd)/${report_dir}" ;;
esac

group "Install test tools"
apt_install python3-pytest-cov gcovr || fail test "Cannot install python3-pytest-cov and gcovr: check the apt mirrors."
endgroup

# ROS node logs stay in the workspace, which is where the logs are collected from.
export ROS_LOG_DIR="${PWD}/${workspace}/log/ros"
mkdir -p "${ROS_LOG_DIR}"

[ -f "$(ros_setup_file "${distro}")" ] ||
  fail test "$(ros_setup_file "${distro}") is missing: run in a ros:${distro} image."
[ -f "${workspace}/install/setup.bash" ] ||
  fail test "${workspace}/install/setup.bash not found: run ros/build first."
cd "${workspace}"
source_setup "$(ros_setup_file "${distro}")"
source_setup install/setup.bash

# pytest is forced: colcon runs unittest on a Python package whose setup.py does not
# declare pytest, and unittest does not see pytest tests. It then succeeds without
# running any (Python 3.11 and older) or exits with 5 (3.12 and newer).
args=(test --python-testing pytest --event-handlers console_cohesion+ summary+ status- desktop_notification- --pytest-with-coverage)
echo "+ colcon ${args[*]}"
set +e
colcon "${args[@]}"
test_code=$?
set -e

group "C/C++ coverage (gcovr)"
# gcovr 5 (Ubuntu 22.04, Humble) only knows --xml; --cobertura came later.
cobertura_option=--cobertura
gcovr --help | grep -q -- '--cobertura' || cobertura_option=--xml
while read -r name path type; do
  if [ "${type}" != "(ros.ament_cmake)" ] && [ "${type}" != "(cmake)" ]; then
    continue
  fi
  if [ -z "$(find "build/${name}" -name '*.gcda' -print -quit 2>/dev/null)" ]; then
    continue
  fi
  source_dir="$(cd "${path}" && pwd)"
  gcovr --root "${source_dir}" --filter "${source_dir}/" --exclude "${source_dir}/test/" \
    "${cobertura_option}" "build/${name}/coverage-gcovr.xml" --print-summary "build/${name}" ||
    echo "::warning::gcovr failed for ${name}"
done < <(colcon list)
endgroup

summary_args=(--build-base build --title "${REPORT_TITLE:-Tests ROS 2 (${distro})}" --collect "${report_dir}"
  --output "${report_dir}/summary.md")
if [ -n "${GITHUB_ACTIONS:-}" ]; then
  summary_args+=(--github)
fi
python3 "${scripts}/report.py" "${summary_args[@]}" ||
  fail test "Cannot summarise the test results (report.py failed): check the build directory ws/build."

group "colcon test-result"
set +e
colcon test-result --test-result-base build --verbose
result_code=$?
set -e
endgroup

if [ "${test_code}" -ne 0 ]; then
  echo "::error title=ros-test::colcon test exited with ${test_code}."
  exit "${test_code}"
fi
if [ "${result_code}" -ne 0 ]; then
  echo "::error title=ros-test::colcon test-result reports failed tests."
fi
exit "${result_code}"
