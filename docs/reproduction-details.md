# Reproduction details

Start with the [photo test](../README.md). All commands below run from the repository root after `./prepare.sh`.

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
- **Accuracy** for a hand requires every rank and suit in the correct position. On the generated scenes, use the visible corner indices for the answer key. Center pip patterns can contain generation errors. All prompts in the screening run used the same five-card output grammar and temperature zero.
- **Runtime** is llama.cpp b12818 for Android arm64. The default uses six CPU threads, a 1,024-token context and one server slot. The host sends images over a temporary ADB forward. The benchmark stops its server at the end. Keep only one benchmark running at a time.
- **GPU and verification** are separate research tracks. Two early Mali Vulkan OCR inputs took 57.83 and 61.01 seconds and gave incorrect results. OCR-Jev would score a candidate against a crop. Its error rate and total latency on these cards remain unmeasured.

## Storage and source versions

Weights are cached in `~/.cache/minicpm-v-poker` or under `XDG_CACHE_HOME`. Device files live in `/data/local/tmp/minicpm-v-poker-b12818` and its `-ocr` sibling. Allow extra space for optional variants. The scripts verify the SHA-256 hashes and keep the original projectors. After an interrupted setup, check that no installer is active before clearing an empty `setup.lock` directory.

[Android runtime](https://github.com/ggml-org/llama.cpp/releases/tag/b12818) · [MiniCPM-V weights](https://huggingface.co/openbmb/MiniCPM-V-4.7-1B-gguf) · [OpenBMB image example](https://huggingface.co/openbmb/MiniCPM-V-4.7-1B) · [OCR cookbook example](https://github.com/OpenSQZ/MiniCPM-V-CookBook/blob/main/inference/minicpm-v4_7_ocr.md) · [OCR weights](https://huggingface.co/openbmb/MiniCPM-OCR-1.0-gguf) · [OCR-Jev](https://huggingface.co/openbmb/MiniCPM-OCR-Jev)

## What we would test next

Agy-2 proposed splitting a fresh hand into a row of three cards and a row of two. This preserves left-to-right order and gives each card more pixels. Compare that with a single whole-image read on the same ten scenes. Count the entire time for both calls, and verify the crop boundaries before interpreting recognition accuracy. Include same-color suit swaps and hands one suit away from a flush. A color check alone misses a club read as a spade.

Two runtime leads are worth profiling after that comparison. An upstream report describes an ARM slowdown with F16 vision weights. A proposed CPU weight-layout change was benchmarked on another model. The MNN export uses a different vision quantization scheme. Speedups on this tablet and numerical agreement require direct tests. Verify an unquantized padded layer matches the original before changing its precision. [ARM regression report](https://github.com/ggml-org/llama.cpp/issues/32712) · [CPU repacking proposal](https://github.com/ggml-org/llama.cpp/pull/28563) · [MNN export](https://huggingface.co/taobao-mnn/MiniCPM-V-4.7-1B-MNN)
