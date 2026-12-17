# shellcheck shell=bash
# Builds the Helm chart and values options shared by helm-template and
# helm-upgrade, so that the check and the deployment never diverge.
#
#   source "$GITHUB_ACTION_PATH/../helm-setup/chart-args.sh"; chart_args
#
# Reads:  CHART (required), CHART_REPOSITORY, CHART_VERSION, VALUES_FILE,
#         VALUES (YAML block, secret), IMAGE_REPOSITORY, IMAGE_TAG
# Fills:  CHART_ARGS (array): chart, --repo, --version, --values, --set-string
# Sets:   CHART_WORK, a private temporary directory (mode 700) that holds the
#         VALUES block. It is removed by the EXIT trap set here, which is the
#         only one of the step: the caller must not set another.
#
# Sourcing this file runs nothing. Errors are `::error` lines and exit 1.

chart_fail() {
  echo "::error title=helm chart::$1"
  exit 1
}

# Print an ::add-mask:: line for every line of every string of the JSON on stdin.
# The runner decodes % and CR in the command, so both are escaped. Texts shorter
# than 4 characters are not masked: they would make the logs unreadable.
chart_masks() {
  jq -r '.. | strings | split("\n")[] | select(length >= 4)' \
    | sed -e 's/%/%25/g' -e 's/\r/%0D/g' -e 's/^/::add-mask::/'
}

# Print "E<key>" for each explicit null (`null`, `~`, as toJSON writes it) and
# "I<parent>" for each implicit one (empty value, bare word in braces), reading
# the YAML block on stdin. An implicit null never names its own key: a bare
# word in braces can be a secret.
chart_null_report() {
  yq -o=json -I0 '[.. | select(tag == "!!null") | {"path": path, "text": to_yaml}]' 2>/dev/null \
    | jq -r '.[] | if (.text | length) > 1
        then "E" + (.path | map(tostring) | join("."))
        else "I" + (.path[:-1] | map(tostring) | join(".")) end'
}

# Refuse the nulls and the numbers of the block, naming keys and never values.
# Called after the masks are printed, with the block converted to JSON in $1.
chart_refuse_bad_values() {
  local json="$1" report="" entry="" numbers="" key="" where="" problems=0
  numbers=$(printf '%s' "$json" | jq -r 'paths(type == "number") | map(tostring | gsub("[\r\n]"; " ")) | join(".")')
  report=$(printf '%s' "$VALUES" | chart_null_report | sort -u) \
    || chart_fail "yq could not read the values block."
  while IFS= read -r entry; do
    [ -n "$entry" ] || continue
    key="${entry:1}"
    key="${key//[$'\r\n']/ }"
    problems=1
    if [ "${entry:0:1}" = "E" ]; then
      echo "::error title=helm chart::The value of $key is null: the GitHub secret behind it does not exist or is not shared with this repository. Write toJSON(secrets.X || '') if it is optional."
    else
      where="at the top level of the block"
      [ -z "$key" ] || where="under $key"
      echo "::error title=helm chart::A value $where is null (an empty value or a bare word in braces); its own key is not shown, as it could be a secret. Write toJSON(secrets.X || '') for a secret that may be missing."
    fi
  done <<<"$report"
  while IFS= read -r key; do
    [ -n "$key" ] || continue
    problems=1
    echo "::error title=helm chart::The value of $key is a number: Helm could print it unmasked and YAML may alter it. A secret is a text, write toJSON(secrets.X); a number that is not a secret belongs in values-file."
  done <<<"$numbers"
  [ "$problems" = 0 ] || exit 1
}

# Validate the VALUES block, print its masks, and write it to CHART_WORK.
# Fills CHART_ARGS with the --values option when there is a block.
chart_values_block() {
  local block="$VALUES" json="" documents=""

  command -v yq >/dev/null 2>&1 \
    || chart_fail "yq is not installed: run deploy/helm-setup before this action."
  # yq errors are not shown: they quote the document.
  json=$(printf '%s' "$block" | yq -o=json 2>/dev/null) \
    || chart_fail "The values block is not valid YAML. Write a mapping whose values come from toJSON, for example password: \${{ toJSON(secrets.X) }}."
  documents=$(printf '%s' "$json" | jq -s 'length')
  [ "$documents" = 1 ] \
    || chart_fail "The values block must be exactly one YAML document (a leading --- is fine, a second document or a trailing --- is not)."
  case "$(printf '%s' "$json" | jq -r 'type')" in
    object) ;;
    null)
      # Nothing but blanks and comments is no block; an explicit null is a missing secret.
      if ! printf '%s\n' "$block" | grep -qvE '^[[:space:]]*(#.*)?$'; then
        return 0
      fi
      chart_fail "The values block is null: the GitHub secret behind it does not exist or is not shared with this repository. Write toJSON(secrets.X || '') if it is optional."
      ;;
    *)
      chart_fail "The values block is not a YAML mapping. Write a mapping whose values come from toJSON, for example password: \${{ toJSON(secrets.X) }}, not a bare value."
      ;;
  esac

  printf '%s' "$json" | chart_masks
  chart_refuse_bad_values "$json"
  (
    umask 077
    printf '%s\n' "$block" >"$CHART_WORK/values-block.yaml"
  )
  CHART_ARGS+=(--values "$CHART_WORK/values-block.yaml")
}

# Compose CHART_ARGS from the environment, and write the VALUES block to a file.
chart_args() {
  local chart="${CHART:-}" repository="${CHART_REPOSITORY:-}" version="${CHART_VERSION:-}"
  local values_file="${VALUES_FILE:-}" VALUES="${VALUES:-}"
  local image_repository="${IMAGE_REPOSITORY:-}" image_tag="${IMAGE_TAG:-}"
  local remote=false

  [ -n "$chart" ] || chart_fail "The chart input is empty."
  if [ -n "$repository" ] || [[ "$chart" == oci://* ]]; then
    remote=true
  fi
  if [ -n "$repository" ] && [[ "$chart" == oci://* ]]; then
    chart_fail "chart-repository cannot be set with an oci:// chart: the registry is in the chart reference."
  fi
  if [ -n "$repository" ] && [ -e "$chart" ]; then
    chart_fail "chart-repository is set but a file or folder named $chart exists in the checkout: Helm 3 would take it instead of the chart of the repository and ignore chart-version. Use another chart name, or rename or remove that path."
  fi
  if $remote && [ -z "$version" ]; then
    chart_fail "A remote chart needs chart-version: without it the check and the deployment could take two different versions."
  fi
  if ! $remote && [ -n "$version" ]; then
    chart_fail "chart-version is set but the chart is in the repository: Helm would ignore it. Remove chart-version, or give chart-repository or an oci:// chart."
  fi
  if [ -n "$image_repository" ] && [ -z "$image_tag" ]; then
    chart_fail "image-repository is set without image-tag: the deployment would keep the image tag of the chart."
  fi

  # The step's only EXIT trap: the directory goes away after a success or a failure.
  CHART_WORK=$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/chart.XXXXXX")
  trap 'rm -rf -- "$CHART_WORK"' EXIT

  CHART_ARGS=("$chart")
  [ -z "$repository" ] || CHART_ARGS+=(--repo "$repository")
  [ -z "$version" ] || CHART_ARGS+=(--version "$version")
  [ -z "$values_file" ] || CHART_ARGS+=(--values "$values_file")
  [ -z "$VALUES" ] || chart_values_block
  [ -z "$image_repository" ] || CHART_ARGS+=(--set-string "image.repository=$image_repository")
  [ -z "$image_tag" ] || CHART_ARGS+=(--set-string "image.tag=$image_tag")
}
