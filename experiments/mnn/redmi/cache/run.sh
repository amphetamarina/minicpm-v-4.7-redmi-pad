#!/usr/bin/env bash
# Execute and verify one set of Android candidate builds through the regular reader.
set -euo pipefail
model=${1:?prepared MNN model directory on the host}
images=${2:?18 prepared input images}
variants=${3:?JSON list of deployed variants}
output=${4:?output directory}
shift 4
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$output"
for series in paired gates; do
    flags=()
    if [[ $series == gates ]]; then flags=(--gates "$@"); fi
    python3 "$here/plan.py" "$images" "$variants" "${flags[@]}" > "$output/$series-plan.json"
    python3 "$here/../study.py" "$model" "$images" "$output/$series-plan.json" "$output/$series"
    python3 "$here/../verify.py" matrix "$output/$series-plan.json" "$output/$series"
done
python3 "$here/../check-hands.py" "$output/gates"
