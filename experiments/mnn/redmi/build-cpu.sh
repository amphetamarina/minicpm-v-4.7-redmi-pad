#!/usr/bin/env bash
# Fresh source checkout after patch-grammar.py. Pass --schedule to apply scheduling controls first.
set -eu -o pipefail
src=$(realpath "${1:?MNN 3.6.2 source directory}")
out=$(realpath -m "${2:?output directory}")
: "${ANDROID_NDK_HOME:?set this to Android NDK r27c}"
if [[ ${3:-} == --schedule ]]; then
    patch --forward -d "$src" -p1 < "$(dirname "$0")/scheduling.patch"
fi
cpu_flags='-mcpu=cortex-a76 -march=armv8.2-a+fp16+dotprod'
cmake -S "$src" -B "$out" -G Ninja \
    -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" \
    -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-28 -DANDROID_STL=c++_shared \
    -DMNN_LOW_MEMORY=ON -DMNN_ARM82=ON -DMNN_USE_THREAD_POOL=ON -DMNN_BUILD_LLM=ON \
    -DMNN_BUILD_OPENCV=ON -DMNN_IMGCODECS=ON -DMNN_BUILD_AUDIO=ON -DMNN_SEP_BUILD=ON \
    -DMNN_BUILD_SHARED_LIBS=ON -DMNN_BUILD_TOOLS=OFF -DMNN_LLM_BUILD_DEMO=OFF \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_FLAGS="$cpu_flags" -DCMAKE_CXX_FLAGS="$cpu_flags"
nice -n 12 cmake --build "$out" --target llm --parallel 2
mkdir -p "$out/deploy"
find "$out" -path "$out/deploy" -prune -o -type f -name '*.so' -exec cp -t "$out/deploy" {} +
for lib in "$out"/deploy/*.so; do
    "$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-strip" --strip-unneeded "$lib"
done
