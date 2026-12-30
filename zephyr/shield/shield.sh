#!/usr/bin/env bash
# Build a sample with each shield of a repository. A shield is a file
# boards/shields/<directory>/<shield>.overlay. Those named *_alt are
# left aside: their macro takes pins that only a project can choose. A 6TRON
# shield defines a macro NAME(port): it is instantiated on port 1, so that its
# nodes are compiled. A macro that takes other parameters cannot be: the shield
# is then only loaded.
#
# Environment:
#   MANIFEST_DIR  repository of the shields, in a west workspace
#   BOARD         board to build for
#   SAMPLE        sample to build, relative to the workspace (default: blinky)
#   RUNNER_TEMP   directory of the builds
set -euo pipefail

cd "$MANIFEST_DIR"
shopt -s nullglob
overlays=()
alternates=()
for overlay in boards/shields/*/*.overlay; do
  case "$overlay" in
    *_alt.overlay) alternates+=("$(basename "$overlay" .overlay)") ;;
    *) overlays+=("$overlay") ;;
  esac
done
if [ ${#alternates[@]} -gt 0 ]; then
  echo "::notice title=zephyr-shield::Not built, pins chosen by the project: ${alternates[*]}."
fi
if [ ${#overlays[@]} -eq 0 ]; then
  echo "::error title=zephyr-shield::No shield (boards/shields/*/*.overlay, *_alt excluded) in '$MANIFEST_DIR'. See zephyr/shield/README.md in catie-aq/workflows."
  exit 1
fi
SAMPLE=${SAMPLE:-zephyr/samples/basic/blinky}
sample="$(west topdir)/$SAMPLE"
if [ ! -f "$sample/CMakeLists.txt" ]; then
  echo "::error title=zephyr-shield::No sample (CMakeLists.txt) in '$SAMPLE', relative to the west workspace. See zephyr/shield/README.md in catie-aq/workflows."
  exit 1
fi

failed=()
for overlay in "${overlays[@]}"; do
  shield=$(basename "$overlay" .overlay)
  macro=$(tr '[:lower:]' '[:upper:]' <<<"$shield" | tr -c 'A-Z0-9\n' '_')
  args=(build --pristine always --build-dir "$RUNNER_TEMP/zephyr-shield/$shield"
        --board "$BOARD" --shield "$shield" "$sample")
  if grep -qrE "^[[:space:]]*#define[[:space:]]+${macro}\([A-Za-z0-9_]+\)" "$(dirname "$overlay")"; then
    instance="$RUNNER_TEMP/zephyr-shield-$shield.overlay"
    echo "${macro}(1)" > "$instance"
    args+=(-- "-DEXTRA_DTC_OVERLAY_FILE=$instance")
  else
    echo "::notice title=zephyr-shield::Shield '$shield' is loaded but not instantiated: no macro ${macro}(port) with this single parameter."
  fi
  echo "::group::$shield"
  west "${args[@]}" || failed+=("$shield")
  echo "::endgroup::"
done

if [ ${#failed[@]} -gt 0 ]; then
  echo "::error title=zephyr-shield::These shields do not build: ${failed[*]}. See the group of each one in the log."
  exit 1
fi
echo "${#overlays[@]} shield(s) built."
