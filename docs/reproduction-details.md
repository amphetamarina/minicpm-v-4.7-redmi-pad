# Reproduction details

Start with the [photo test](../README.md). All commands below run from the repository root after `./prepare.sh`.

## Contents

- [Settings behind the measurements](#settings-behind-the-measurements)
- [Storage and source versions](#storage-and-source-versions)
- [What we would test next](#what-we-would-test-next)
- [OpenBMB Android sample settings](#openbmb-android-sample-settings)
- [Open-ended answers on whole photos](#open-ended-answers-on-whole-photos)
- [Recognizing a hand in any order](#recognizing-a-hand-in-any-order)

| Question | Command | Result |
|---|---|---|
| Can the default model read corners and five-card rows? | `python3 benchmark.py all` | [Q4 control](../results/vision.jsonl) |
| What did the original full-image run cost? | `./baseline.sh > baseline.log 2>&1` | [Timed runs](notes/2026-11-27.md) |
| Does the OCR model read these suits? | `./prepare.sh ocr`, then `python3 benchmark.py corners --ocr` | [OCR](../results/ocr.jsonl) |
| Can we reuse an unchanged card? | `python3 benchmark.py growing` | [Whole-frame and per-corner reads](../results/growing.jsonl) |
| Does a square grid help? | `python3 benchmark.py grid` | [Four-card grid](../results/grid.jsonl) |
| Does higher language-model precision help? | `./prepare.sh q8`, then `python3 benchmark.py --q8 all` | [Q8 decoder](../results/decoder-q8.jsonl) |
| Does one targeted retry help? | `python3 benchmark.py selective` | [Initial and corrected hands](../results/selective.jsonl) |
| Does a smaller input with lighter compression help? | Run `./baseline.sh`, then `./prepare.sh 4x-224` and `python3 benchmark.py --fourfold rows`. Substitute `grid` to test a 2×2 layout. | [Rows](../results/224-4x-rows.jsonl) · [Grid](../results/224-4x-grid.jsonl) |
| Which wording works? | `python3 benchmark.py hand-prompts` and `python3 benchmark.py hand-holdout --prompts transcribe copy_order copy_five cookbook` | [Exact prompt text](../hand_prompts.py) |
| Does thinking help at a fixed output budget? | `./prepare.sh thinking`, then `python3 benchmark.py decoding` | [Thinking and temperature](../results/decoding.jsonl) |
| Does sampling change the photo result? | `python3 benchmark.py photos --photo-temperature 0.7` | [Ten full scenes](../results/photos-warm.jsonl) |
| Do two fast cores beat six threads? | `python3 benchmark.py photos --redmi-big-cores` | [CPU comparison](../results/photos-affinity.jsonl) |

## Settings behind the measurements

- **Projector** means the part of the model that turns an image into input the language model can read. The default uses the official 16× vision projector, converts supported weights to Q8_0, keeps its position embedding at F32 and changes its base image size from 448 to 336. “16×” refers to vision-token compression. “Q4” in the tables refers to the separate language model.
- **Speed** usually means one complete HTTP response over USB with the model already loaded. The original baseline starts a fresh process. A timeout gives a lower bound. The baseline and single-corner tasks differ in input, prompt, output length and server lifetime.
- **Accuracy** for a hand uses the five rank-and-suit identities in any order. The older ordered-score field is retained for comparisons with earlier experiments. On the generated scenes, use the visible corner indices for the answer key. Center pip patterns can contain generation errors. All prompts in the screening run used the same five-card output grammar and temperature zero.
- **Runtime** is llama.cpp b12818 for Android arm64. The default uses six CPU threads, a 1,024-token context and one server slot. The host sends images over a temporary ADB forward. The benchmark stops its server at the end. Keep only one benchmark running at a time.
- **GPU and verification** are separate research tracks. Two early Mali Vulkan OCR inputs took 57.83 and 61.01 seconds and gave incorrect results. OCR-Jev would score a candidate against a crop. Its error rate and total latency on these cards remain unmeasured.

## Storage and source versions

Weights are cached in `~/.cache/minicpm-v-poker` or under `XDG_CACHE_HOME`. Device files live in `/data/local/tmp/minicpm-v-poker-b12818` and its `-ocr` sibling. Allow extra space for optional variants. The scripts verify the SHA-256 hashes and keep the original projectors. After an interrupted setup, check that no installer is active before clearing an empty `setup.lock` directory.

[Android runtime](https://github.com/ggml-org/llama.cpp/releases/tag/b12818) · [MiniCPM-V weights](https://huggingface.co/openbmb/MiniCPM-V-4.7-1B-gguf) · [OpenBMB image example](https://huggingface.co/openbmb/MiniCPM-V-4.7-1B) · [OCR cookbook example](https://github.com/OpenSQZ/MiniCPM-V-CookBook/blob/main/inference/minicpm-v4_7_ocr.md) · [OCR weights](https://huggingface.co/openbmb/MiniCPM-OCR-1.0-gguf) · [OCR-Jev](https://huggingface.co/openbmb/MiniCPM-OCR-Jev)

## What we would test next

Agy-2 proposed splitting a fresh hand into a row of three cards and a row of two. This preserves left-to-right order and gives each card more pixels. Compare that with a single whole-image read on the same ten scenes. Count the entire time for both calls, and verify the crop boundaries before interpreting recognition accuracy. Include same-color suit swaps and hands one suit away from a flush. A color check alone misses a club read as a spade.

Two runtime leads are worth profiling after that comparison. An upstream report describes an ARM slowdown with F16 vision weights. A proposed CPU weight-layout change was benchmarked on another model. The MNN export uses a different vision quantization scheme. Speedups on this tablet and numerical agreement require direct tests. Verify an unquantized padded layer matches the original before changing its precision. [ARM regression report](https://github.com/ggml-org/llama.cpp/issues/32712) · [CPU repacking proposal](https://github.com/ggml-org/llama.cpp/pull/28563) · [MNN export](https://huggingface.co/taobao-mnn/MiniCPM-V-4.7-1B-MNN)

## OpenBMB Android sample settings

At revision `98d0029`, the linked sample lists MiniCPM-V 4 as its default model and also offers 4.6. Our benchmark uses 4.7 1B. The sample decodes the chosen image, encodes it as PNG, prefills the image, then sends the user's typed question. Its vision chat path supplies no default system instruction. [Model catalog](https://github.com/OpenBMB/MiniCPM-V-Apps/blob/98d0029d6c9caaa65d960842e26c8c63d2c47062/MiniCPM-V-demo-Android/app/src/main/java/com/example/minicpm_v_demo/ModelInfo.kt#L111-L145) · [Image and text input](https://github.com/OpenBMB/MiniCPM-V-Apps/blob/98d0029d6c9caaa65d960842e26c8c63d2c47062/MiniCPM-V-demo-Android/app/src/main/java/com/example/minicpm_v_demo/MainActivity.kt#L473-L505) · [System prompt handling](https://github.com/OpenBMB/MiniCPM-V-Apps/blob/98d0029d6c9caaa65d960842e26c8c63d2c47062/MiniCPM-V-demo-Android/app/src/main/cpp/llama_jni.cpp#L817-L831)

Chat allows 1,024 generated tokens per turn. Thinking defaults to off on models that support the switch. The image slice limit defaults to nine. Native chat uses four threads, temperature 0.7, top-k 0, top-p 1.0 and repetition penalty 1.0. The default context is 4,096 tokens, or 8,192 on the 4.6 path. The language model runs on CPU. Vision can use a GPU backend when detected. [Kotlin defaults](https://github.com/OpenBMB/MiniCPM-V-Apps/blob/98d0029d6c9caaa65d960842e26c8c63d2c47062/MiniCPM-V-demo-Android/app/src/main/java/com/example/minicpm_v_demo/LlamaEngine.kt#L57-L85) · [Runtime and sampler](https://github.com/OpenBMB/MiniCPM-V-Apps/blob/98d0029d6c9caaa65d960842e26c8c63d2c47062/MiniCPM-V-demo-Android/app/src/main/cpp/llama_jni.cpp#L189-L206) · [Context selection](https://github.com/OpenBMB/MiniCPM-V-Apps/blob/98d0029d6c9caaa65d960842e26c8c63d2c47062/MiniCPM-V-demo-Android/app/src/main/cpp/llama_jni.cpp#L303-L329)

## Open-ended answers on whole photos

Run `python3 benchmark.py describe-list` to repeat the short English card-list test on all ten images. It uses “List the visible cards from left to right, one per line. Give the rank and suit of each. Stop after the last card.” Thinking is off, temperature is zero, and the model can write up to 1,536 tokens. Each output line must identify a card. An extra line or a wrong suit costs the whole hand. This prompt recovered the diamond flush and missed the other nine hands. [Full-set answers](../results/describe-list.jsonl)

Run `describe` in place of `describe-list` for the 256-token validity trial, including two four-card controls. Run `describe-long` for four longer-budget prompts on the same three selected photos. Run `describe-short` for short codes and one-line validity verdicts. All three selected hands are valid. The one-line prompt called all three invalid. On a four-card control it answered no but listed five cards. The detailed validity question stopped naturally on all three at the larger budget and gave one correct validity verdict. [256-token responses](../results/describe.jsonl) · [Larger budget](../results/describe-long.jsonl) · [Short variants](../results/describe-short.jsonl)

## Recognizing a hand in any order

An exact answer names each of the five visible cards once. To score partial answers, match each prediction to one unused rank-and-suit pair. For example, reporting two sevens of hearts when the table shows a seven of hearts and a seven of clubs earns one match, leaves one card missing, and adds one extra. The same scoring also counts a clear card name split over two lines. An ambiguous color such as “six of black” earns no rank-and-suit match.

The full-photo control and the crop experiments use the same ten original ImageGen photos. The corner locations were marked by hand. The computer crops the original pixels, and the tablet runs the model. This isolates recognition when the card locations are known. Finding them in a new camera image remains a separate problem. [See all fifty corner crops](corner-inputs.jpg).

| Command after setup | Input per hand | Exact hands | Cards identified | Median seconds |
|---|---|---:|---:|---:|
| `python3 benchmark.py any-order` | Whole photo, prompt explicitly permits any order | 1/10 | 22/50 | 8.42 |
| `python3 benchmark.py mask-indices` | Only the five corners visible at their original size and position | 0/10 | 15/50 | 8.39 |
| `python3 benchmark.py pack-indices` | Five enlarged corners in one 448 × 224 image | 6/10 | 43/50 | 8.30 |
| `python3 benchmark.py split-indices` | Same enlarged corners, first three and last two in separate calls | 6/10 | 45/50 | 15.75 |
| `python3 benchmark.py single-indices` | Five isolated corner reads | 10/10 | 50/50 | 38.19 |
| `python3 benchmark.py packed-codes` | Five enlarged corners together with a five-code output rule | 4/10 | 42/50 | 8.18 |

The table includes host-side image preparation and all requests with the model already loaded. All three corner layouts used exactly the same English list prompt. Output order never affected the score. Processing two groups recovered both black sevens on photo 3, but it failed to distinguish the black suit on other photos. See the [whole-photo responses](../results/any-order.jsonl), [masked scenes](../results/mask-indices.jsonl), [enlarged corners](../results/pack-indices.jsonl) and [two-call results](../results/split-indices.jsonl).
