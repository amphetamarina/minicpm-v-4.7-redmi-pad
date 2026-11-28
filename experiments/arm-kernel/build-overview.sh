#!/usr/bin/env bash
# Build the optional overview planner against the exact preprocessing ABI.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
cd "$build"
curl -fsSL https://codeload.github.com/ggml-org/llama.cpp/tar.gz/refs/tags/b12818 -o source.tgz
echo 'd6c6b55efa23fca11ba5b98428dbb97606720348737b5ab7fef269f0e6bcfd42  source.tgz' | sha256sum -c -
tar -xf source.tgz --wildcards '*/tools/mtmd/*.h' '*/ggml/include/*.h' '*/include/*.h'
upstream=llama.cpp-b12818
device=/data/local/tmp/minicpm-v-poker-b12818/llama-b12818
adb pull "$device/libmtmd.so" .
adb pull /apex/com.android.runtime/lib64/bionic/libc.so .
# Interpose only the MiniCPM slice planner. The rest of the process uses stock libc++.
echo '{ global: _ZNK32mtmd_image_preprocessor_minicpmv22get_slice_instructionsERK15mtmd_image_size; local: *; };' > exports
zig c++ -target aarch64-linux-musl -std=c++17 -O3 -fPIC -fno-rtti -fno-stack-protector \
    -ffunction-sections -fdata-sections -I"$upstream/tools/mtmd" -I"$upstream/ggml/include" \
    -I"$upstream/include" -c "$src/overview.cpp" -o overview.o
zig cc -target aarch64-linux-musl -nostdlib -shared -Wl,--version-script=exports,--gc-sections \
    overview.o libc.so libmtmd.so -o overview.so
adb push overview.so /data/local/tmp/poker-overview.new
adb shell mv /data/local/tmp/poker-overview.new /data/local/tmp/poker-overview.so
