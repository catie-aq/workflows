#!/usr/bin/env bash
# Build the Zephyr tests and samples that suit each board of a repository, with
# Twister. The boards are the identifiers of the Twister files of the boards
# (boards/**/<board>.yaml), variants and cores included.
#
# Environment:
#   MANIFEST_DIR  repository of the boards, in a west workspace
#   RUNNER_TEMP   directory of the builds
set -euo pipefail

# Tests kept: one tag per peripheral that a board can declare as supported.
tags=(DAC ieee802154 counter gpio serial i2c i3c UART qspi pwm button usb spi
      lora i2s mipi_dbi wifi ethernet nvs uart dma clock_control usbc watchdog
      dac w1 input peci can bluetooth adc clock)

cd "$MANIFEST_DIR"
mapfile -t boards < <(
  find boards -name '*.yaml' -exec sed -nE "s/^identifier:[[:space:]]*[\"']?([^\"'#[:space:]]+).*/\1/p" {} + 2>/dev/null | sort -u
)
if [ ${#boards[@]} -eq 0 ]; then
  echo "::error title=zephyr-board::No board (identifier in boards/**/*.yaml) in '$MANIFEST_DIR'. See zephyr/board/README.md in catie-aq/workflows."
  exit 1
fi
echo "Boards: ${boards[*]}"

out="$RUNNER_TEMP/twister-out"
args=(twister)
for board in "${boards[@]}"; do args+=(--platform "$board"); done
for tag in "${tags[@]}"; do args+=(--tag "$tag"); done
args+=(--inline-logs --verbose --force-color --clobber-output --outdir "$out")
west "${args[@]}"

# Twister succeeds when its filters leave nothing to build: check each board.
# Its report gives full names: x/soc for the identifier x, x/soc/ns for x//ns.
missing=$(python3 - "$out/twister.json" "${boards[@]}" <<'PY'
import json
import re
import sys

report, *boards = sys.argv[1:]
with open(report) as file:
    suites = json.load(file)["testsuites"]
built = [
    re.sub("@[^/]*", "", suite["platform"])
    for suite in suites
    if suite.get("status") not in ("filtered", "skipped")
]


def full_name(board):
    name = re.sub("@[^/]*", "", board)
    pattern = re.escape(name).replace("//", "/[^/]+/")
    return pattern if "/" in name else pattern + "(/[^/]+)?"


print(*(b for b in boards if not any(re.fullmatch(full_name(b), p) for p in built)))
print(len(built), "test configuration(s) built.", file=sys.stderr)
PY
)
if [ -n "$missing" ]; then
  echo "::error title=zephyr-board::Twister built no test for $missing: check the supported list of the board. See zephyr/board/README.md in catie-aq/workflows."
  exit 1
fi
