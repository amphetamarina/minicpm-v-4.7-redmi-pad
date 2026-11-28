#!/usr/bin/env bash
# Build one optional library for the pinned stock Android server.
set -eu
variant=${1:?Specify a profiling or kernel variant}
case "$variant" in
    stages|trace) source_file=$variant.c ;;
    neon) source_file=neon-dot.c ;;
    tile) source_file=tile.c ;;
    check) source_file=check-tile.c ;;
    *) echo "Unknown profiling library: $variant" >&2; exit 2 ;;
esac

src=$(cd "$(dirname "$0")" && pwd)
build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT
device=/data/local/tmp/minicpm-v-poker-b12818/llama-b12818
libs=()
for lib in libc libdl; do
    adb pull "/apex/com.android.runtime/lib64/bionic/$lib.so" "$build/$lib.so" >/dev/null
    libs+=("$build/$lib.so")
done
if [[ $variant == trace || $variant == stages ]]; then
    curl -fsSL https://raw.githubusercontent.com/ggml-org/llama.cpp/b12818/ggml/include/ggml.h -o "$build/ggml.h"
    (cd "$build" && echo 'bfd8bc2c6e41a5f8affe50a2cb920c326fc54b5e2be9109975de2f1cf5fbe099  ggml.h' | sha256sum -c -) >&2
    adb pull "$device/libggml-base.so" "$build/libggml-base.so" >/dev/null
    libs+=("$build/libggml-base.so")
fi

# Zig supplies the Arm compiler. Dynamic references resolve against Redmi Bionic.
zig cc -target aarch64-linux-musl -O3 -fPIC -fno-stack-protector \
    -I"$build" -c "$src/$source_file" -o "$build/probe.o"
zig cc -target aarch64-linux-musl -nostdlib -shared "$build/probe.o" \
    "${libs[@]}" -o "$build/probe.so"
adb push "$build/probe.so" "/data/local/tmp/poker-001-$variant.so"
