#!/usr/bin/env bash
# Build the MNN 3.6.2 language frontend against the published Android libraries.
set -euo pipefail
src=${1:?MNN 3.6.2 source directory}
sdk=${2:?directory containing libMNN.so}
out=${3:?build directory}
compiler=${CXX:?NDK clang++}
mkdir -p "$out"
root="$src/transformers/llm/engine"
incs=("$src/include" "$src/source" "$src/schema/current" "$src/3rd_party" "$src/3rd_party/flatbuffers/include"
      "$src/3rd_party/half" "$src/express" "$src/tools" "$src/tools/cv/include" "$src/tools/audio/include"
      "$src/apps/frameworks/3rd_party/include" "$root/include" "$root/src")
flags=(--target=aarch64-linux-android28 -std=c++17 -O2 -fPIC -DLLM_USE_JINJA -DLLM_SUPPORT_VISION -DMNN_IMGCODECS -DLLM_SUPPORT_AUDIO)
for inc in "${incs[@]}"; do flags+=("-I$inc"); done
# The stock rate is 50. Expose it through the existing per-runtime hint before module loading.
python3 - "$root/src/llm.cpp" "$out/llm.cpp" <<'PY'
from pathlib import Path
import sys
source = Path(sys.argv[1]).read_text()
marker = "    rtg->setHint(MNN::Interpreter::CPU_SME2_NEON_DIVISION_RATIO"
if source.count(marker) != 1:
    raise ValueError("unexpected MNN source revision")
hint = '    rtg->setHint(MNN::Interpreter::CPU_LITTLECORE_DECREASE_RATE, mConfig->config_.value("little_core_rate", 50));\n'
Path(sys.argv[2]).write_text(source.replace(marker, hint + marker))
PY
objects=()
while IFS= read -r -d '' file; do
    object="$out/$(basename "${file%.cpp}").o"
    if [[ $file == "$root/src/llm.cpp" ]]; then file="$out/llm.cpp"; fi
    "$compiler" "${flags[@]}" -c "$file" -o "$object"
    objects+=("$object")
done < <(find "$root/src" -name '*.cpp' -print0 | sort -z)
"$compiler" --target=aarch64-linux-android28 -shared "${objects[@]}" -L"$sdk" \
    -Wl,-soname,libllm.so -Wl,--no-undefined -lMNNOpenCV -lMNNAudio -lMNN_Express -lMNN -llog -landroid -o "$out/libllm.so"
