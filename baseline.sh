#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
cache=${XDG_CACHE_HOME:-$HOME/.cache}/minicpm-v-poker
device=/data/local/tmp/minicpm-v-poker-b12818
file=$cache/projector-4x.gguf
sha=1e0ab439877e6896ded59ff24cdd242fdffb236394f6fc4a5b019cbd60bb5f4a
url=https://huggingface.co/openbmb/MiniCPM-V-4.7-1B-gguf/resolve/e81247fa2eac0d99e43aeac55da199221959af15/mmproj-model-f16-4x.gguf
adb shell "test -f $device/model.gguf"
if ! echo "$sha  $file" | sha256sum --check --status; then
    curl -fL --retry 3 -o "$file.part" "$url"
    echo "$sha  $file.part" | sha256sum --check
    mv "$file.part" "$file"
fi
adb push "$file" fixtures/baseline.png "$device/"
runner="cd $device/llama-b12818 && export LD_LIBRARY_PATH=."
adb shell "$runner && ./llama-quantize --max-buffer-size 32 --tensor-type position_embd=f32 ../projector-4x.gguf ../vision-4x-q8.gguf Q8_0 2"
for projector in projector-4x.gguf vision-4x-q8.gguf; do
    printf 'Projector: %s\n' "$projector"
    start=$SECONDS
    status=0
    adb shell "$runner && timeout 180 ./llama-mtmd-cli -m ../model.gguf --mmproj ../$projector --image ../baseline.png -t 4 -ngl 0 --no-mmproj-offload -c 2048 -n 60 --temp 0 -p 'List the five cards from left to right, name the poker hand and read the table number.' </dev/null" || status=$?
    printf 'Wall time: %ss; exit status: %s\n' "$((SECONDS-start))" "$status"
    if [[ $status != 0 && $status != 124 && $status != 143 ]]; then exit "$status"; fi
done
