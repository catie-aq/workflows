#!/usr/bin/env bash
# Environment: SOURCE_DIRECTORY (directory of the .md files, relative to the
# repository root), DOC_ENGINE (directory of the document engine, default
# /opt/doc-engine), SHA (commit, for the artifact name), GITHUB_OUTPUT.
#
# The engine reports some failures only in its log (a Mermaid diagram that
# cannot be drawn, an image that is not found) and gives the exit code 0 or
# leaves no PDF for others: this script checks the PDF of every document and
# reads the log. Every problem is printed before the exit, so that one broken
# document does not hide another.
set -euo pipefail

DOC_ENGINE=${DOC_ENGINE:-/opt/doc-engine}
SHA=${SHA:?SHA is not set}
dir=${SOURCE_DIRECTORY:-src}

problems=0
problem() {
  echo "::error title=doc-build::$1"
  problems=$((problems + 1))
}

# Normalise "./x/" to "x"; refuse anything that leaves the repository.
dir=${dir#./}
while [ "${dir%/}" != "$dir" ] && [ "$dir" != "/" ]; do dir=${dir%/}; done
dir=${dir:-.}
case "/$dir/" in
  //* | */../*)
    echo "::error title=doc-build::source-directory must be a relative path inside the repository (got '$dir')."
    exit 1
    ;;
esac

if [ ! -d "$dir" ]; then
  echo "::error title=doc-build::No directory $dir in the repository (source-directory)."
  exit 1
fi

shopt -s nullglob
documents=("$dir"/*.md)
shopt -u nullglob
if [ "${#documents[@]}" -eq 0 ]; then
  echo "::error title=doc-build::No .md file directly in $dir (source-directory)."
  exit 1
fi

if [ ! -f "$DOC_ENGINE/compile.sh" ]; then
  echo "::error title=doc-build::The document engine is not in $DOC_ENGINE: run this action in the document engine image."
  exit 1
fi
engine=$(cd "$DOC_ENGINE" && pwd)

# The engine of the image replaces the one the project may carry in .config.
rm -rf .config out .mermaid-cache
ln -s "$engine" .config

log=$(mktemp)
trap 'rm -f "$log"' EXIT

set +e
bash .config/compile.sh --src-dir="$dir" 2>&1 | tee "$log"
code=${PIPESTATUS[0]}
set -e

if [ "$code" -ne 0 ]; then
  problem "The document engine failed (exit code $code)."
fi

for document in "${documents[@]}"; do
  name=$(basename "$document" .md)
  if [ ! -s "out/$name.pdf" ]; then
    problem "No PDF for: $document"
  fi
done

if grep -qE '\[mermaid\] (Rendering failed|Output file not generated)' "$log"; then
  problem "A Mermaid diagram could not be drawn: the PDF shows its code instead (see the log above)."
fi

images=$(sed -n 's/.*Could not fetch resource \(.*\): replacing image with description.*/\1/p' "$log" | sort -u)
while IFS= read -r image; do
  [ -n "$image" ] && problem "Image not found: $image"
done <<<"$images"

characters=$(sed -n 's/.*Missing character: \(.*\)$/\1/p' "$log" | sort -u)
while IFS= read -r character; do
  [ -n "$character" ] && echo "::warning title=doc-build::Missing character in the font, shown as an empty box: $character"
done <<<"$characters"

if [ "$problems" -gt 0 ]; then
  exit 1
fi

name=${dir//\//-}
[ "$name" = "." ] && name=root
{
  echo "pdf-directory=out"
  echo "artifact-name=documents-$name-$SHA"
} >>"$GITHUB_OUTPUT"
echo "${#documents[@]} document(s) compiled to out/."
