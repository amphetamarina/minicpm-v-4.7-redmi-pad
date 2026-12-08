# MiniCPM-V optimization on a Redmi Pad 2

This repository measures and optimizes MiniCPM-V 4.7 1B on an 8 GB Android tablet running Android 16. The work covers the image encoder, projector representation, image planner, CPU worker placement, graph fusion and Arm assembly kernels across llama.cpp and MNN. Two end-to-end workloads exercise the changes: captioning one rocket photograph, and reading five playing cards.

## Start here

| Goal | Start with |
|---|---|
| Browse the optimization experiments | [Optimization notebook](experiments/README.md) |
| Read the project history | [Progress timeline](docs/progress-timeline.md) |
| Find raw measurements | [results](results/) |
| Run a benchmark on the tablet | [Try it on your tablet](#try-it-on-your-tablet) · [`benchmark.py`](benchmark.py) |
| See what the model receives | [What the tablet sees](#what-the-tablet-sees) |
| Reproduce a run or check runtime settings | [Reproduction details](docs/reproduction-details.md) |
| Look up a recurring term | [Glossary](docs/glossary.md) |
| Find a file or script | [Repository map](docs/repository-map.md) |

## Try it on your tablet

We tested a Redmi Pad 2, model 25040RP0AG, with 8 GB of RAM and Android 16. You need a Linux computer with Bash, curl, tar, GNU sha256sum, Python 3.9+, FFmpeg and Android platform-tools (`adb`). Allow about 4 GB free on each device for the standard setup.

1. Enable **USB debugging** in Android Developer options. Connect the tablet, unlock it and accept the USB authorization prompt.
2. From the repository directory, check that your tablet appears with the status `device`. If several devices appear, set `ANDROID_SERIAL` to the one you want.

   ```bash
   adb devices -l
   ```

3. Install the pinned runner and weights. The first download is about 1.9 GB. The tablet prepares the vision model locally.

   ```bash
   ./prepare.sh
   ```

4. Test the ten five-card scenes. Run one benchmark at a time and leave port 19284 free on the tablet.

   ```bash
   python3 benchmark.py single-indices > my-hands.jsonl
   ```

5. Read your score. This prints the number of exact hands, how many also met the eight-second target, and the median response time.

   ```bash
   python3 - <<'PY'
   import json
   from statistics import median

   with open("my-hands.jsonl") as file:
       hands = [json.loads(line) for line in file]
   exact = sum(hand["exact"] for hand in hands)
   fast = sum(hand["exact"] and hand["total_seconds"] < 8 for hand in hands)
   print(f"{exact}/{len(hands)} exact hands, {fast} exact under 8 seconds")
   print(f"Median response: {median(hand['total_seconds'] for hand in hands):.2f} seconds")
   PY
   ```

## What the tablet sees

The quick-start command reads five labeled corners from each source photograph. It sends one corner per request and collects the five answers. The timer covers host-side cropping, USB transfer and the tablet’s five complete replies. It assumes the corner coordinates are available. [Visual crop reference](docs/corner-inputs.jpg)

The original reference command, `python3 benchmark.py photos`, resizes the whole scene to 448 pixels wide, preserves its shape, and sends one image with the prompt **“Transcribe the five cards exactly.”** The runner loads the model once. A rule limits each answer to five legal rank-and-suit pairs. The rule fixes the answer format. The model still has to recognize the cards.

For that reference command, each timer starts when the computer sends a prepared image over USB and ends when the full answer arrives. Camera capture, host-side resizing and initial model loading happen outside that timer. Each photo is an independent hand. The ten scenes were generated with ImageGen. A person testing a physical deck can expect different lighting, motion and print styles.

## Results

### Latency and runtime

**Current inference benchmark.** Describe one rocket photo in a short sentence. Compare the same image and prompt across runtime changes. Record prompt processing, output generation and complete request latency. Run `python3 benchmark.py image-description` with the prepared tablet.

On the Redmi, padding and quantizing 27 vision matrices reduced the same three-view request from 22.32 s to 16.25 s. Processing one smaller view of the same upload produced a useful rocket caption in 4.89 s. Both timings exclude model load. [Results and reproduction](experiments/006-projector.md)

**For a general image caption, record whether the screen is on.** With the same SDK on two big CPU cores, the rocket caption took **6.08 s with the display on** and **7.56 s with it off**. The same image, weights and prompt produced the same answer. [Display test and reproduction](experiments/016-redmi-display-state.md)

In the earlier 576-request scheduling study, two big cores led the tested configurations. In the new **screen-on** comparison, using all eight cores to process the image and prompt, then two big cores to generate the answer, took **4.88 s**. Two big cores throughout took **6.15 s**. These six paired timing rounds used the rocket caption. The poker accuracy and timings above come from a separate test. [Original scheduling study](experiments/014-redmi-phase-scheduling.md) · [Power-controlled results](experiments/017-redmi-phase-review.md)

**MNN on the same tablet.** Native 448 describes the rocket in 6.05 s with two CPU threads. A 336 overview took 3.44 s across eight photographs and retained the astronaut and star field. A 280 overview took 2.82 s but misidentified both. Model load is separate. [Eight-scene comparison and CPU measurements](experiments/009-mnn-cpu.md)

### Reading hands

We give MiniCPM-V 4.7 1B one picture and ask it to identify the five cards. It runs on the tablet’s CPU. Our target is **all five cards correct in under eight seconds**, starting with a fresh hand.

**The tablet read all ten marked five-card hands in under five seconds each.** We packed the five corners into one picture, processed it at one-view 448 on the CPU, and scored the model's five-line reply automatically. Eight workers for the image and prompt, two for decoding, and the fused GELU graph gave **4.63 s median and 4.82 s maximum**. All four camera-angle fixtures also passed. On untouched photos the original graph with the same worker settings did better: **8/10 hands in 4.97 s median**. GELU got 7/10. The earlier two-core reference took 5.92 s on packed hands and 6.15 s on untouched photos in the same verification. [Final results and reproduction](experiments/019-redmi-final-verification.md)

An **exact hand** contains the same five rank-and-suit pairs as the photo, in any order. A repeated answer can only earn credit once for a card in a standard deck. If the last card is a nine of hearts and the model says nine of spades, it scores 4/5 cards and zero exact hands. That single error can turn a missed flush into a flush.

[See the ten test images and their labels](fixtures/photos/README.md) · [Inspect all 50 isolated reads](results/single-indices.jsonl)

The earlier llama.cpp run needed five separate corner requests to reach 10/10 hands, taking 38.19 seconds median. With the five corners together it reached 6/10 in 8.30 seconds. Both runtimes saw the same ten photographs.

In the earlier free-form MNN run, a human identified all 50 cards from the replies at 6.09 seconds median. Only seven replies passed the list parser and two exceeded eight seconds. [Earlier poker comparison](experiments/012-mnn-poker.md)

## Optimization notebook

| Phase | Experiments | Scope |
|---|---|---|
| llama.cpp kernels on the Redmi | 001–007 | Request profiling, NEON dot product, tiled projection, the single-image caption benchmark, one-overview planning, projector representation and a review |
| MNN runtime | 008–012 | CPU/OpenCL/Vulkan baseline, thread placement, four-bit vision, little-core rate and poker reading |
| Redmi policy, scheduling and graphs | 013–019 | Output grammar and resolution, phase scheduling, vision profile and blocking, display state, graph review, assembly kernels and final verification |

Each note opens with a status and headline. [Full experiment index](experiments/README.md).

## More detail

- [Progress timeline](docs/progress-timeline.md) covers the work before the optimization notebook.
- [Reproduction details](docs/reproduction-details.md) has exact commands, runtime settings and known limits.
- [Repository map](docs/repository-map.md) explains each script and directory, and the [glossary](docs/glossary.md) defines recurring terms.
