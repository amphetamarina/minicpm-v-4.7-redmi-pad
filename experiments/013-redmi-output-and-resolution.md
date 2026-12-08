# 013 — Bound a five-card reply and test the camera input

**Status.** Kept: natural-list grammar with one-view 448.
**Headline.** The natural-list grammar read 10/10 marked hands, all under eight seconds, with 50/50 cards; one-view 448 later gave 5.96 s median.
**Raw results.** [Natural quality](../results/redmi-policy/followup/005-natural-quality.jsonl) · [One-view 448](../results/redmi-policy/followup/033-natural448-quality.jsonl) · [Caption audit](../results/redmi-policy/caption-audit.tsv)

**The natural-list grammar read 10/10 marked hands correctly, with every hand under eight seconds.** It accepts face-card initials, capitals and optional list numbering or bullets, and still stops after exactly five card names. The automatic scorer gave full credit to 50/50 cards in a median of 7.31 s, with a 7.75 s maximum. Each hand was one uploaded image and one model request.

| Native 448 input, natural-list grammar | Parsed | Exact hands | Correct cards | Median | Maximum | Exact under 8 s |
|---|---:|---:|---:|---:|---:|---:|
| Five marked corners packed together | 10/10 | 10/10 | 50/50 | 7.31 s | 7.75 s | 10/10 |
| Untouched marked-hand photos | 10/10 | 8/10 | 48/50 | 7.65 s | 8.07 s | 7/10 |
| Four angles with detection and fallback | 4/4 | 4/4 | 20/20 | 7.17 s | 7.37 s | 4/4 |
| Same four angles, always use the whole photo | 4/4 | 2/4 | 15/20 | 7.58 s | 19.51 s | 2/4 |

The host detector returned five corners for the overhead, oblique and portrait photos and zero for the overlapping fan. The fan took the whole-photo route and all five cards were correct. Model inference ran on the tablet. This test measures fixture-to-answer time over USB. [Raw answers, routes and individual timings](../results/redmi-policy/followup/005-natural-quality.jsonl)

With the general caption prompt, a one-view 448 cap reduced the Hopper portrait from 18.11 s to 7.12 s. Vision time fell from 13.18 s to 4.34 s and prompt length fell from 217 to 92 tokens. Both answers identified the uniform and flag. Across the initial 16 images, both policies recognized 14 main subjects and each produced five captions with a material unsupported or incorrect detail. [Native captions](../results/redmi-policy/runs/002-native-captions.jsonl) · [One-view captions](../results/redmi-policy/runs/004-cap448-captions.jsonl)

## What changed during the experiment

A native-448, two-A76 MNN run on marked corners produced five parseable rank-and-suit pairs for all ten hands with a constrained sampler. Only five of those hands were correct. The same inputs with ordinary greedy decoding gave seven automatically parsed and correct hands. The wide row includes all five corners in one model request. Experiment 012 awarded ten exact hands after a person interpreted longer free-form replies. This experiment awards only automatic exact matches.

The constrained sampler masks the next token against the tokenizer's real encodings of 52 legal card names. It allows repeat predictions and stops after the fifth newline. The model sees no card labels. The narrowest spelling policy writes each line as `Queen of hearts`. It reduced photo07 from 358 generated tokens to 22 but answered with the wrong cards. Several mistaken hands start with a ten followed by ascending ranks. A second candidate lets the model use its usual list numbering, bullet points, face-card initials and capitalized suits. Those extra spellings let the model identify all five cards in each of the same ten inputs.

## Inputs and measurements

All runs keep the published eight-bit vision and four-bit language weights, MNN 3.6.2 CPU backend, low memory and precision, high power, greedy output, thinking disabled and two workers on CPU 6 and 7. The native control allows nine views. The other settings cap the image at one view with internal sizes of 448, 392, 364 and 336. The uploaded general photograph stays 448 pixels wide. Check the prompt tokens and the internal vision time for each image to see whether a slice was actually removed.

The marked suite compares the full photo, the five marked corners in one wide row and, at 336 and 392, five corners in a square grid with a blank sixth cell. The four angle fixtures use detected corners only. If the detector returns five quadrilaterals the benchmark packs their indices into one image. Any other count routes to the original whole photograph. Its timer includes rotation correction, cropping or fallback, PNG transfer, Android inference and receiving the answer. A separate whole-photo control uses the same angle fixture. One group of five recognized cards must match the five expected identities, including multiplicity, in any order. The standard scorer removes only known list markup. The stricter literal spelling measure is also present in each raw row under `parsed`.

The general caption check uses [visible facts for each image](mnn/redmi/scene-rubric.md). Timing starts before host preparation. Each process has one excluded warmup. Reversed comparison blocks give at least six measurements of the repeated case. Ten consecutive requests per sustained block measure peak process RSS, CPU cluster frequencies, Android thermal status and battery temperature after each response. Frequency readings are instantaneous and the battery temperature is a different sensor from CPU die temperature.

## Repeated resolution tests

All 44 process blocks in the first sweep completed, with 444 measured requests after discarded warmups. Each setting had ten consecutive requests on the same rocket. A separate first pass used 16 different scenes. The photo and crop timings above come from the hand suites and have their own variability.

| Image policy | Rocket vision median | Rocket end-to-end median | Max of ten | Main subjects on initial 16 | Captions with a material error |
|---|---:|---:|---:|---:|---:|
| Native 448, up to nine views | 3.83 s | 6.06 s | 6.51 s | 14 | 5 |
| 448, one view | 3.84 s | 6.09 s | 6.17 s | 14 | 5 |
| 392, one view | 2.81 s | 4.84 s | 4.87 s | 13 | 5 |
| 364, one view | 1.99 s | 3.56 s | 3.59 s | 12 | 9 |
| 336, one view | 1.72 s | 3.30 s | 3.35 s | 13 | 9 |

The rocket already took one view at native 448, so a view cap barely changed its time. The Hopper portrait did cross the slicing threshold. At 392, the model renamed the boxes as framed artwork. At 364, it lost the lunar surface and added a second motorcycle. These errors make 392 a speed–detail trade-off and rule out treating a single fast rocket caption as general quality parity. Android reported thermal status zero throughout the sustained blocks. Core frequencies were sampled after each response and the temperature series measures the battery.

In the strict-grammar controls, the 3-by-2 square improved neither exact-hand count nor speed over the row. At 392 it scored 6/10 in 5.72 s against the row's 7/10 in 5.75 s. At 336 the grid scored 3/10 in 3.56 s against 4/10 in 3.56 s. Both layouts used the same five previously marked corners. [Raw responses, timings and thermal observations](../results/redmi-policy/runs) · [Caption judgments keyed to the response text](../results/redmi-policy/caption-audit.tsv)

## Single-view 448 with the successful five-line grammar

Capping the natural-list reader at one view preserved **10/10 exact marked hands and 50/50 cards**. All ten were under eight seconds, with a **5.96 s median and 6.25 s maximum**. On untouched photos it preserved 8/10 hands and 48/50 cards in 6.11 s median. The detector and fallback kept all four angle hands correct in 5.72 s median. Across the six paired repeats on the previously rambling photo07, the natural grammar finished in 5.74 s median. On ten consecutive photo01 requests it took 6.08 s median.

The ten marked row images already fit in one native view. The faster times compared with the earlier 7.31 s session therefore do not establish a cap-induced speedup on those rows. The cap's measurable advantage is on images such as the whole portrait, which otherwise cross the slicing threshold. [All 24 answers for single-view 448](../results/redmi-policy/followup/033-natural448-quality.jsonl)

At 392 with the natural grammar, the marked row took 4.64 s median and the square grid took 4.60 s. Both scored **7/10 exact hands**. The grid recognized 47/50 cards, versus 45/50 for the row. At 364, the row also scored 7/10 in 4.39 s. These lower-resolution results do not reach the 10/10 hand target. [392 answers](../results/redmi-policy/followup/034-natural392-quality.jsonl) · [364 answers](../results/redmi-policy/followup/035-natural364-quality.jsonl)

The 336-pixel repeat after charging returned five parseable lines for every input. It read 5/10 marked hands from the row, 6/10 from the square and 0/10 from the untouched photos. Automatic camera routing produced 0/4 exact hands at this size. A second scorer interpreted each of the five legal card-name lines independently and compared the resulting multiset with the fixture manifest. Both scorers agree on exact hands, matched cards and completion under eight seconds across all 40 constrained-decoder quality groups. [336-pixel replies](../results/redmi-policy/followup/036-natural336-quality.jsonl) · [Independent scorer](mnn/redmi/check-hands.py)

## All 18 scene inputs

The exposure pair extends the suite to 18 inputs from 17 source photographs. The native and capped 448 policies each identified 16/18 main subjects, with five captions containing a material error. At 392 the model identified 15/18, also with five captions containing an error. At 364 and 336, 11/18 captions had a material error. A darkened daytime street became an evening street at both small sizes. The lighting treatment makes the time-of-day claim unsupported.

| Policy | Main subjects | Captions with an error | Median across 18 inputs | Slowest |
|---|---:|---:|---:|---:|
| Native 448 | 16/18 | 5 | 7.04 s | 18.11 s |
| 448, one view | 16/18 | 5 | 6.94 s | 7.73 s |
| 392, one view | 15/18 | 5 | 4.55 s | 4.91 s |
| 364, one view | 14/18 | 11 | 3.68 s | 4.40 s |
| 336, one view | 15/18 | 11 | 3.43 s | 4.03 s |

Each image is a different workload observed once per setting. The sustained rocket series above supplies the repeatability control. [Exposure-pair replies](../results/redmi-policy/followup) · [Input hashes](../results/redmi-policy/scene-images.sha256)

## Completed verification

The two reconstructed plans matched the plans used on the tablet. The verifier found 760 measured requests across 99 complete process blocks, including every expected image in order and the thermal, RSS and clock samples for every sustained request. The interrupted block was rerun with a discarded warmup.

For photo01, the ten consecutive post-charge requests with the natural grammar took 7.56 s median at 448, 5.72 s for the 392 row, 5.64 s for the 392 grid, 5.86 s for the 364 row, 4.87 s for the 336 row and 4.80 s for the 336 grid. The 5.96 s figure above is the median across ten **different hands** in the earlier 448 quality block. These are different samples. Keep the one-view 448 configuration for the five-card application on these fixtures. The smaller inputs sacrifice exact hands. [Post-charge sustained series](../results/redmi-policy/followup)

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
python3 experiments/mnn/redmi/policy-plan.py "$work/scenes" --street-in-followup > "$work/policy.json"
python3 experiments/mnn/redmi/study.py "$model" "$work/scenes" "$work/policy.json" "$work/runs"
python3 experiments/mnn/redmi/policy-followup.py "$work/policy.json" > "$work/followup.json"
python3 experiments/mnn/redmi/study.py "$model" "$work/scenes" "$work/followup.json" "$work/followup"
python3 experiments/mnn/redmi/report.py poker "$work/runs" "$work/followup"
```

One warmup is discarded per new resident process. The model resets its context for every image. The first study collected 16 caption scenes in the main runs and the street exposure pair in the follow-up. The follow-up generator skips both street inputs when the main run already includes them.

Check the exact process matrices and re-score the five-line replies from the raw text:

```bash
python3 experiments/mnn/redmi/verify.py matrix "$work/policy.json" results/redmi-policy/runs
python3 experiments/mnn/redmi/verify.py matrix "$work/followup.json" results/redmi-policy/followup
python3 experiments/mnn/redmi/check-hands.py results/redmi-policy/runs results/redmi-policy/followup
```
