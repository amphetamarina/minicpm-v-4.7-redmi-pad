#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
# ADB honors ANDROID_SERIAL. Model conversion runs on the device.
cache=${XDG_CACHE_HOME:-$HOME/.cache}/minicpm-v-poker
mkdir -p "$cache"
rev=e81247fa2eac0d99e43aeac55da199221959af15
hf=https://huggingface.co/openbmb/MiniCPM-V-4.7-1B-gguf/resolve/$rev
device=/data/local/tmp/minicpm-v-poker-b12818
fetch() {
    local file=$cache/$1 url=$2 digest=$3
    if ! echo "$digest  $file" | sha256sum --check --status; then
        curl --fail --location --retry 3 --output "$file.part" "$url"
        echo "$digest  $file.part" | sha256sum --check
        mv "$file.part" "$file"
    fi
}
set_image_size() {
python3 - "$device" "$1" "$2" "${3:-448}" <<'PY'
import struct
import subprocess
import sys
folder, size, destination, original_size = sys.argv[1:]
header = subprocess.check_output(['adb', 'exec-out', 'head', '-c', '8192', folder+'/vision.tmp'])
key = b'clip.vision.image_size'
field = struct.pack('<Q', len(key)) + key + struct.pack('<II', 4, int(original_size))
if not header.startswith(b'GGUF') or header.count(field) != 1:
    raise SystemExit('Unexpected projector metadata. Check the model revision.')
offset = header.index(field) + len(field) - 4
subprocess.run(['adb','shell','-T', f'cd {folder} && dd of=vision.tmp bs=1 seek={offset} count=4 conv=notrunc && mv vision.tmp {destination}'], input=struct.pack('<I',int(size)), check=True)
PY
}
variant=${1:-vision}
case "$variant" in
vision)
    model_file=MiniCPM-V-4_7-1B-Q4_K_M.gguf
    model_sha=f18f594747e5317ab490cff9c06339c9cfb89acbe2f02ebc48a4e167bc23576d
    projector_file=mmproj-model-f16.gguf
    projector_sha=fb9cc047a3cdad5317fd8433a4aeda2d22f00f02ca4bd93b34ad84165b25a900
    ;;
native-448|native-448-padded-q8)
    source_projector=vision-336.gguf
    destination=vision-native448.gguf
    if [[ $variant == native-448-padded-q8 ]]; then
        source_projector=vision-padded-q8.gguf
        destination=vision-padded-q8-native448.gguf
    fi
    adb shell "cd $device && test -f $source_projector && mkdir setup.lock"
    trap 'adb shell "rmdir $device/setup.lock" >/dev/null' EXIT
    adb shell "cd $device && cp $source_projector vision.tmp"
    set_image_size 448 "$destination" 336
    exit 0
    ;;
4x-224)
    adb shell "cd $device && test -f model.gguf && test -f vision-4x-q8.gguf && mkdir setup.lock"
    trap 'adb shell "rmdir $device/setup.lock" >/dev/null' EXIT
    adb shell "cd $device && cp vision-4x-q8.gguf vision.tmp"
    set_image_size 224 vision-4x-224.gguf
    exit 0
    ;;
thinking)
    adb shell "test -f $device/vision-336.gguf"
    fetch thinking.gguf "$hf/thinking/MiniCPM-V-4_7-1B-Q4_K_M-thinking.gguf" 661dbcb39adff689c967460cda453e06f66554d87c7684673b937034ec6e9051
    adb push "$cache/thinking.gguf" "$device/thinking.tmp"
    adb shell "mv $device/thinking.tmp $device/thinking.gguf"
    exit 0
    ;;
q8)
    adb shell "test -f $device/vision-336.gguf"
    fetch decoder-q8.gguf "$hf/MiniCPM-V-4_7-1B-Q8_0.gguf" 32322779352e9c6e7b9748ecbf62c9b8a6570bb8630fa4dddb9d0394528ea7fa
    adb push "$cache/decoder-q8.gguf" "$device/decoder-q8.tmp"
    adb shell "mv $device/decoder-q8.tmp $device/decoder-q8.gguf"
    exit 0
    ;;
ocr)
    hf=https://huggingface.co/openbmb/MiniCPM-OCR-1.0-gguf/resolve/0133ad8db635210441a55dcf421e25bfb9915142
    model_file=MiniCPM-OCR-1_0-Q4_K_M.gguf
    model_sha=c80a703400633f298cc2fddf6d493a541be36918c0801c0b1bf3f14c5703ce49
    projector_file=mmproj-model-f16-4x.gguf
    projector_sha=ceed82261b3b1380c3165f8b37c10117a50093be1362cbfeeb692fa036444682
    device=$device-ocr
    ;;
*) echo 'Usage: ./prepare.sh [vision|q8|ocr|4x-224|thinking|native-448|native-448-padded-q8]' >&2; exit 2 ;;
esac
adb get-state >/dev/null
fetch runtime.tar.gz https://github.com/ggml-org/llama.cpp/releases/download/b12818/llama-b12818-bin-android-arm64.tar.gz e43759f5180b4c1e61a92799e9963ef2a81f0e10a2cfbf3d9d758a0e7adbfbde
mkdir -p "$cache/$variant"
fetch "$variant/model.gguf" "$hf/$model_file" "$model_sha"
fetch "$variant/projector.gguf" "$hf/$projector_file" "$projector_sha"
tar -xf "$cache/runtime.tar.gz" -C "$cache"
adb shell "mkdir -p $device && mkdir $device/setup.lock"
trap 'adb shell "rmdir $device/setup.lock" >/dev/null' EXIT
adb push "$cache/llama-b12818" "$device/"
adb push "$cache/$variant/model.gguf" "$cache/$variant/projector.gguf" "$device/"
adb shell "cd $device/llama-b12818 && LD_LIBRARY_PATH=. ./llama-quantize --max-buffer-size 32 --tensor-type position_embd=f32 ../projector.gguf ../vision.tmp Q8_0 2"
set_image_size 336 vision-336.gguf
