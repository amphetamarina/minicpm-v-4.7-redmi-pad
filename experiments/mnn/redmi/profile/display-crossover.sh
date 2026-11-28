#!/usr/bin/env bash
# Compare the identical published runtime and clock collector with the display on/off.
set -euo pipefail
out=${1:?output directory}
mkdir -p "$out"
phone=/data/local/tmp/poker-mnn
original=$(adb shell settings get global stay_on_while_plugged_in | tr -d '\r')
screen() { adb shell dumpsys power | sed -n 's/^  mWakefulness=//p' | head -1 | tr -d '\r'; }
original_screen=$(screen)
case "$original_screen" in Awake|Asleep) ;; *) echo "Unexpected initial wakefulness: $original_screen" >&2; exit 1;; esac
restore() {
    if [[ "$original" == null ]]; then adb shell settings delete global stay_on_while_plugged_in >/dev/null
    else adb shell settings put global stay_on_while_plugged_in "$original"; fi
    if [[ "$original_screen" == Awake ]]; then adb shell input keyevent KEYCODE_WAKEUP
    else adb shell input keyevent KEYCODE_SLEEP; fi
}
trap restore EXIT
printf 'initial stay_on=%s wakefulness=%s\n' "$original" "$original_screen" > "$out/initial.txt"
adb shell 'cd /data/local/tmp/poker-mnn && sha256sum cpu-caption clock-sample lib/libMNN.so lib/libllm.so rocket.png model/bench-cpu-2-native-high-power.json' > "$out/hashes.txt"
for block in 1-Awake 2-Asleep 3-Asleep 4-Awake; do
    state=${block#*-}
    if [[ "$state" == Awake ]]; then
        adb shell 'svc power stayon usb && input keyevent KEYCODE_WAKEUP'
    else
        adb shell 'svc power stayon false && input keyevent KEYCODE_SLEEP'
    fi
    sleep 4
    test "$(screen)" = "$state"
    adb shell 'dumpsys power | grep -E "mWakefulness=|mStayOn="; dumpsys display | grep -m1 mScreenState=; dumpsys battery | grep -E "^  (level|temperature):"; dumpsys thermalservice | grep "^Thermal Status:"' > "$out/$block.state"
    # Keep ownership of the sampler inside the caption shell and clean it up on every exit.
    adb shell 'cd /data/local/tmp/poker-mnn || exit 1
        taskset 1 ./clock-sample >power-clocks.txt & sampler=$!
        trap "kill $sampler 2>/dev/null" EXIT
        CAPTION_STAGES=1 CAPTION_RUNS=3 LD_LIBRARY_PATH=./lib taskset c0 ./cpu-caption model/bench-cpu-2-native-high-power.json "$PWD/rocket.png" >power-captions.tsv 2>power-stages.txt'
    for pair in clocks.txt:clocks captions.tsv:tsv stages.txt:stats; do
        adb pull "$phone/power-${pair%:*}" "$out/$block.${pair#*:}" >/dev/null 2>&1
    done
    test "$(screen)" = "$state"
done
