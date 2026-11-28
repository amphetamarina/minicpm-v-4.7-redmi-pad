#!/usr/bin/env bash
# Use a freshly built scheduling tree. Keep each candidate's shared library and exact kernel object.
set -euo pipefail
src=$(realpath "${1:?MNN patched scheduling source}")
build=$(realpath "${2:?its existing CMake build directory}")
out=$(realpath -m "${3:?candidate output directory}")
: "${ANDROID_NDK_HOME:?set to Android NDK r27c}"
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$out"
saved=$(mktemp -d)
conv=source/backend/cpu/compute/ConvInt8TiledExecutor.cpp
asm=source/backend/arm82/asm/arm64/low_memory/MNNGemmInt8AddBiasScale_ARMV82_Unit_FP16.S
cp "$src/$conv" "$saved/conv.cpp"
cp "$src/$asm" "$saved/kernel.S"
restore() {
    cp "$saved/conv.cpp" "$src/$conv"
    cp "$saved/kernel.S" "$src/$asm"
}
trap 'restore; rm -r "$saved"' EXIT
for distance in 0 128 512; do
    restore
    python3 "$here/patch-cache.py" "$src" --prefetch "$distance"
    nice -n 12 cmake --build "$build" --target MNN --parallel 2
    dir="$out/cache$distance"
    mkdir -p "$dir"
    cp "$build/OFF/arm64-v8a/libMNN.so" "$dir/libMNN.debug.so"
    cp "$build/CMakeFiles/MNN_Arm82.dir/$asm.o" "$dir/kernel.o"
    "$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-strip" \
        --strip-unneeded "$dir/libMNN.debug.so" -o "$dir/libMNN.so"
done
restore
nice -n 12 cmake --build "$build" --target MNN --parallel 2
