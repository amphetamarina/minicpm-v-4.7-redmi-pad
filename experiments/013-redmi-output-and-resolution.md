# 013 — Bound a five-card reply and test the camera input

A native-448, two-A76 MNN run on marked corners produced five parseable rank-and-suit pairs for all ten hands with a constrained sampler. Only five of those hands were correct. The same inputs with ordinary greedy decoding gave seven automatically parsed and correct hands. The wide row includes all five corners in one model request. Experiment 012 awarded ten exact hands after a person interpreted longer free-form replies. This experiment awards only automatic exact matches.

The constrained sampler masks the next token against the tokenizer's real encodings of 52 legal card names. It allows repeat predictions and stops after the fifth newline. The model sees no card labels. The narrowest spelling policy writes each line as `Queen of hearts`. It reduced photo07 from 358 generated tokens to 22 but answered with the wrong cards. Several mistaken hands start with a ten followed by ascending ranks. A second candidate lets the model use its usual list numbering, bullet points, face-card initials and capitalized suits. The experiment tests whether that freedom helps it read the image.

## Inputs and measurements

All runs keep the published eight-bit vision and four-bit language weights, MNN 3.6.2 CPU backend, low memory and precision, high power, greedy output, thinking disabled and two workers on CPU 6 and 7. The native control allows nine views. The other settings cap the image at one view with internal sizes of 448, 392, 364 and 336. The uploaded general photograph stays 448 pixels wide. Check the prompt tokens and the internal vision time for each image to see whether a slice was actually removed.

The marked suite compares the full photo, the five marked corners in one wide row and, at 336 and 392, five corners in a square grid with a blank sixth cell. The four angle fixtures use detected corners only. If the detector returns five quadrilaterals the benchmark packs their indices into one image. Any other count routes to the original whole photograph. Its timer includes rotation correction, cropping or fallback, PNG transfer, Android inference and receiving the answer. A separate whole-photo control uses the same angle fixture. One group of five recognized cards must match the five expected identities, including multiplicity, in any order. The standard scorer removes only known list markup. The stricter literal spelling measure is also present in each raw row under `parsed`.

The general caption check uses [visible facts for each image](mnn/redmi/scene-rubric.md). Timing starts before host preparation. Each process has one excluded warmup. Reversed comparison blocks give at least six measurements of the repeated case. Ten consecutive requests per sustained block measure peak process RSS, CPU cluster frequencies, Android thermal status and battery temperature after each response. Frequency readings are instantaneous and the battery temperature is a different sensor from CPU die temperature.

## Reproduce

Use the Android NDK, MNN SDK, published model and two-thread high-power configuration from [008](008-mnn.md) and [009](009-mnn-cpu.md). Install OpenCV with Python bindings, NumPy and FFmpeg on the host. Set `repo` to this checkout, `src` to a fresh complete MNN 3.6.2 source checkout, `sdk` to the published Android arm64-v8a library directory, `model` to the host copy of the model configuration directory, `ndkbin` to the NDK LLVM bin directory, and `work` to a scratch directory.

```bash
mkdir -p "$work"
cd "$repo"
python3 experiments/mnn/redmi/patch-grammar.py "$src"
CXX="$ndkbin/clang++" bash experiments/mnn/scheduling/build.sh "$src" "$sdk" "$work/frontend"
device=/data/local/tmp/poker-mnn
adb shell mkdir -p "$device/grammar-lib" "$device/natural-lib"
adb push "$work/frontend/libllm.so" "$device/grammar-lib/"
adb push "$work/frontend/libllm.so" "$device/natural-lib/"
"$ndkbin/clang++" --target=aarch64-linux-android28 -std=c++17 -O2 \
    -I"$src/include" -I"$src/transformers/llm/engine/include" \
    experiments/mnn/poker/reader.cpp -L"$sdk" -Wl,--allow-shlib-undefined -lllm -o "$work/study-reader"
adb push "$work/study-reader" "$device/"
adb shell chmod 700 "$device/study-reader"
python3 experiments/mnn/redmi/scenes.py "$work/scenes"
python3 experiments/mnn/redmi/policy-plan.py "$work/scenes" > "$work/policy.json"
python3 experiments/mnn/redmi/study.py "$model" "$work/scenes" "$work/policy.json" "$work/runs"
python3 experiments/mnn/redmi/policy-followup.py "$work/policy.json" > "$work/followup.json"
python3 experiments/mnn/redmi/study.py "$model" "$work/scenes" "$work/followup.json" "$work/followup"
python3 experiments/mnn/redmi/report.py poker "$work/runs" "$work/followup"
```

One warmup is discarded per new resident process. The model resets its context for every image. The first study collected 16 caption scenes in the main runs and the street exposure pair in the follow-up. A reproduction with all 18 scene files present at the start should run the exposure pair just once.
