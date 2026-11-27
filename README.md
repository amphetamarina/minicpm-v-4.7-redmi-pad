# Reproducing the MiniCPM poker benchmark on a Redmi Pad 2

![How we reached seven seconds per card](docs/seven-seconds.jpg)

## What the seven seconds measures

Given one tightly cropped, synthetic playing-card corner and a resident
MiniCPM-V 4.7 1B server, measure the time to receive the complete rank
and suit over USB. On a Redmi Pad 2 (25040RP0AG, Android 16, arm64,
8 GB RAM), eight of eight corners were correct in 7.42 to 7.93 seconds.
Six five-card rows took 7.30 to 7.76 seconds each, but only two were
fully correct in reading order. A one-suit error can reverse a poker
decision. Ask the player to confirm the cards before scoring.

Model loading, camera capture, corner detection, retries and any
verification model are outside that latency boundary. The sample is
small. Record the exact answers as well as the times on your hardware.

## Run on your tablet

Use a Linux host with Bash, curl, GNU sha256sum, tar, Python 3.9 or
newer and Android platform-tools (adb) on PATH. Allow about 4 GB free
on both host and tablet for the vision suite. Budget an additional
3 GB on each for OCR and 2 GB for the optional baseline. All model
inference and GGUF conversion run on the tablet CPU. Model downloads
go to the host first. No Android app or root access is required.

In Android Developer options, enable USB debugging. Connect the
tablet, unlock it and approve the computer's RSA fingerprint.
Run adb devices -l and check that the tablet state is device.
If multiple devices appear, set ANDROID_SERIAL to the tablet serial.

From the repository root, prepare the pinned runtime and model.
The first run downloads approximately 1.9 GB. Subsequent runs verify
and reuse the downloads, then copy and prepare the files on the device.

```bash
./prepare.sh
```

Run the two acceptance scenarios. Keep the tablet idle, record battery
and temperature, and avoid running suites concurrently. The script
starts a loopback server on device port 19284, creates a temporary ADB
forward, waits for the model, and stops its server and removes the
forward when finished. Leave this port free. Each JSON line includes
the fixture, label, answer, wall time, correctness and server timings.

```bash
python3 benchmark.py all > vision-results.jsonl
```

Run corners or rows in place of all to isolate one scenario. The first
measured request is included. Each image is distinct, prompt caching
is disabled, and the setup uses temperature zero. Inspect timings.cache_n
to confirm zero reused input tokens. Wall time includes the USB HTTP
request, image encoding, prompt processing and complete response.
A run may complete successfully while accuracy or latency misses the
target. Inspect correct and correct_under_8s per fixture.

## Reproduce the optimization stages

The optional baseline downloads the matching 4x projector, converts a
copy to mixed Q8 and runs both copies sequentially with four threads.
Both receive the same baseline.png and prompt and use a fresh process.
Allow up to three minutes per invocation. A timeout is a censored
measurement. For a successful run read the image-encoding duration
from the mtmd batch log and the complete wall time from the wrapper.

```bash
./baseline.sh > baseline.log 2>&1
```

Originally the stock 4x projector timed out after 180 seconds. The
mixed-Q8 4x projector encoded that image in 32.89 seconds and took
about 46 seconds through the output cap. The optimized scenario
changes the input, prompt, projector, vision resolution, thread count
and server lifetime. Dividing these numbers does not measure a
controlled speedup.

Preparation verifies the content hashes of the b12818 Android arm64
release, the Q4_K_M language model and its official 16x vision
projector. The source filename for the latter is mmproj-model-f16.gguf.
The tablet quantizer retains the F32 positional embedding, converts
eligible matrices to Q8_0 and falls back for unsupported shapes.
Preparation changes the GGUF clip.vision.image_size field from 448
to 336 in the converted copy. The stored source file stays available
for comparison. Six generation and batch threads, a 1024-token
context, one server slot and CPU-only vision reproduce the final trial.

## Compare OCR

Use the same fixtures, six threads, resident server and 336-pixel
base with MiniCPM-OCR 1.0. This model uses its own 4x projector and
OCR transcription prompt. The comparison evaluates each configured
pipeline on the same task. It does not isolate model architecture.

```bash
./prepare.sh ocr
python3 benchmark.py corners --ocr > ocr-results.jsonl
```

For corner scoring, accept a standard suit symbol or its English name
and the matching rank. Whitespace and capitalization do not matter.
A generic filled diamond is recorded separately from an exact printed
diamond suit. For rows the output grammar allows every rank and suit
and checks the entire ordered row against the fixture. The model never
receives the label. The output grammar can produce well-formed wrong
answers.

The measured Mali Vulkan path took 61.01 and 57.83 seconds on two
reduced OCR inputs and produced errors. The CPU suite is the verified
path shipped here. OCR-Jev is an optional research direction: it
scores a crop and candidate OCR result, using a rendering of that
candidate. Measure card-specific false accepts and total latency
before using it to trigger one retry.

## Artifacts and storage

The concise forum summary is [seven-seconds.jpg](docs/seven-seconds.jpg), with a [timing breakdown](docs/optimization.jpg). Reference device
outputs are under results/. The fixtures are the exact PNG inputs.
The launch scripts pin source versions and SHA-256 values. No weights,
user credentials or Android serial numbers are stored in Git.

Downloads are cached under XDG_CACHE_HOME/minicpm-v-poker (default
~/.cache/minicpm-v-poker). The two device directories are
/data/local/tmp/minicpm-v-poker-b12818 and its -ocr sibling.
Removing these benchmark directories after the server stops reclaims
the device copies. If preparation is interrupted, inspect setup.lock
in the affected directory and remove the empty lock directory once
you confirm that no preparation is active.

Sources: [llama.cpp b12818](https://github.com/ggml-org/llama.cpp/releases/tag/b12818), [MiniCPM-V 4.7 1B](https://huggingface.co/openbmb/MiniCPM-V-4.7-1B-gguf), [MiniCPM-OCR 1.0](https://huggingface.co/openbmb/MiniCPM-OCR-1.0-gguf) and [MiniCPM-OCR-Jev](https://huggingface.co/openbmb/MiniCPM-OCR-Jev).

## One-round verification experiment

A proposed OCR-Jev workflow and the matched CPU comparison are in the [session notes](docs/notes/2026-11-27.md). The benchmark runs the recognizers. Jev quality and latency on the tablet remain unmeasured.

## Read a growing hand

Install FFmpeg on the host for this suite. The host uses it to decode the small input PNGs. The tablet runs MiniCPM-V.

```bash
python3 benchmark.py growing > growing-results.jsonl
```

The suite builds two sequences with one, two, three and four visible cards, followed by a suit change at an existing position. Both approaches see the same frame. The whole-frame reader answers once. The split reader crops each 100 × 135 pixel slot, asks for its rank and suit, and reuses a previous answer only when the decoded pixels at that slot are identical. Labels are used for evaluation only. Each four-card frame also gets a fresh split run with no saved answers. JSON records include actual model calls, individual replies and correctness of the entire ordered hand.

These clean fixtures have known slot boundaries. A live camera needs a way to locate corners, handle movement and invalidate stale readings. Pixel-exact reuse will miss on noisy images; treating two similar-looking cards as identical can hide a suit change.

| Visible cards | Whole frame, exact hands | Separate corners, exact hands |
|---|---:|---:|
| 1 | 2/2 | 2/2 |
| 2 | 2/2 | 2/2 |
| 3 | 2/2 | 2/2 |
| 4 on the initial deal | 0/2 | 2/2 |
| 4 after a suit change | 0/2 | 2/2 |

Fresh four-card split scans took 30.19 and 30.27 s. Reusing unchanged slots yielded one model call per frame, including both suit changes, and all ten incremental answers completed in 7.50–7.64 s. See [the measured frames](results/growing.jsonl).

## Packed-corner control

Run `python3 benchmark.py grid` to test agy-2's single-pass collage idea on the same four-card hands and their suit changes. Each corner is scaled to 80 × 108 pixels and centered in a 112-pixel square with a thin divider. The model reads the top row, then the bottom row. This 2 × 2 layout produced **0/4 exact hands** in 8.65–9.00 s. The [raw answers](results/grid.jsonl) show rank, suit and ordering errors. Keep this as a control when testing further layouts.

## Q8 language model

After the standard vision setup, run `./prepare.sh q8` and `python3 benchmark.py --q8 all`. This installs the pinned 1,081,517,920-byte Q8_0 decoder alongside Q4_K_M. Both runs used the same CPU server configuration, 336-pixel mixed-Q8 vision projector, prompts and fixtures.

| Decoder | Correct corners | Median corner time | Exact five-card rows | Median row time |
|---|---:|---:|---:|---:|
| Q4_K_M | 8/8 | 7.55 s | 2/6 | 7.54 s |
| Q8_0 | 8/8 | 7.40 s | 2/6 | 7.68 s |

Q8 recovered row 5 and lost row 6. Both decoders read row 3 correctly. These are single passes per fixture from separate sessions, so the small timing differences do not establish a speed advantage. Compare the [Q4 measurements](results/vision.jsonl) and [Q8 measurements](results/decoder-q8.jsonl).

## One selective rescan

Run `python3 benchmark.py selective` with the default Q4 language model. The first pass reads a row. The checker looks for a predicted suit that disagrees with the ink color in its known slot, then for duplicate cards. At most one flagged crop goes back to the same model. The checker uses only predictions and pixels. This experiment covers clean synthetic two-color cards in fixed slots.

Across eight frames, three retries corrected three cards. Correct slots rose from 19/26 to 22/26. Exact hands stayed at 4/8. All two- and three-card frames were correct on the first pass, and all four four-card frames still had an error. A club read as a spade passed the color check. One correction exposed a duplicate king of hearts. A hand with no color conflict can still need player confirmation.

Requests with a retry took 14.68–15.11 s end to end from the start of frame encoding. This tests one color-triggered retry. It does not measure a token-confidence trigger, camera localization or OCR-Jev. See the [per-frame results](results/selective.jsonl).

## Lower resolution with lighter token compression

After the standard installation and `./baseline.sh` have created the mixed-Q8 4× projector, run `./prepare.sh 4x-224`. Use `python3 benchmark.py --fourfold rows` or `python3 benchmark.py --fourfold grid` to repeat codex-sol-1's comparison. Both configurations use the same Q4_K_M decoder and six CPU threads.

The [224/4× five-card run](results/224-4x-rows.jsonl) got 2/6 exact in 10.20–11.04 s. The [336/16× control](results/vision.jsonl) also got 2/6, in 7.39–7.73 s. They solved different hands. On the four-card grid, 224/4× got [1/4](results/224-4x-grid.jsonl), while 336/16× got [0/4](results/grid.jsonl). Times measure USB request to complete answer with the model loaded. Server prompt timing includes both image processing and text prefill.

## Five-card prompt comparison

Run `python3 benchmark.py hand-prompts` to test nine wordings on six images of five printed card labels. Run `python3 benchmark.py hand-holdout --prompts transcribe copy_order copy_five cookbook` for the four new arrangements of stacked rank and suit corners. Each request uses a fresh image, the same five-card output grammar, Q4_K_M, 336/16×, temperature zero and disabled thinking. Slots count only when both rank and suit match in the right position. The small dataset contains closely related suit-change pairs.

| Prompt variant | Exact hands / 6 | Correct slots / 30 | Median seconds |
|---|---:|---:|---:|
| Transcribe the image exactly. | 2 | 25 | 7.51 |
| Explicit left-to-right order | 0 | 12 | 8.00 |
| Read the adjacent suit | 0 | 8 | 8.27 |
| Name the five positions | 0 | 4 | 8.20 |
| Inspect each suit shape | 0 | 11 | 8.16 |
| Preserve repeats and dealt order | 3 | 26 | 7.91 |
| OCR: | 1 | 23 | 7.53 |
| Transcribe the five cards exactly. | 3 | 27 | 7.51 |
| What is the text in the picture? | 0 | 18 | 7.68 |

On the four held-out arrangements, “Transcribe the five cards exactly.” got 2/4 hands and 18/20 slots. The original transcription prompt got 1/4 hands and 12/20 slots. The longer dealt-order prompt got 2/4 and 16/20. The cookbook question got 0/4 and 5/20. All comparisons used whole images with known labels. See the [exact prompts](hand_prompts.py), [54 screening responses](results/hand-prompts.jsonl), and [16 validation responses](results/hand-holdout.jsonl).

The [OpenBMB model card](https://huggingface.co/openbmb/MiniCPM-V-4.7-1B) supplies a user image and question without a custom system prompt. Its linked [OCR cookbook](https://github.com/OpenSQZ/MiniCPM-V-CookBook/blob/main/inference/minicpm-v4_7_ocr.md) uses the last prompt above. These results measure those words with our fixed grammar and greedy sampling.
