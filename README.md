# Can a Redmi Pad 2 read five playing cards?

We give MiniCPM-V 4.7 1B one picture and ask it to identify the five cards. It runs on the tablet’s CPU. Our target is **all five cards correct in under eight seconds**, starting with a fresh hand.

**The tablet read all ten marked five-card hands in under five seconds each.** We packed the five corners into one picture, processed it at one-view 448 on the CPU, and scored the model's five-line reply automatically. Eight workers for the image and prompt, two for decoding, and the fused GELU graph gave **4.63 s median and 4.82 s maximum**. All four camera-angle fixtures also passed. On untouched photos the original graph with the same worker settings did better: **8/10 hands in 4.97 s median**. GELU got 7/10. The earlier two-core reference took 5.92 s on packed hands and 6.15 s on untouched photos in the same verification. [Final results and reproduction](experiments/019-redmi-final-verification.md)

**For a general image caption, record whether the screen is on.** With the same SDK on two big CPU cores, the rocket caption took **6.08 s with the display on** and **7.56 s with it off**. The same image, weights and prompt produced the same answer. [Display test and reproduction](experiments/016-redmi-display-state.md)

In the earlier 576-request scheduling study, two big cores led the tested configurations. In the new **screen-on** comparison, using all eight cores to process the image and prompt, then two big cores to generate the answer, took **4.88 s**. Two big cores throughout took **6.15 s**. These six paired timing rounds used the rocket caption. The poker accuracy and timings above come from a separate test. [Original scheduling study](experiments/014-redmi-phase-scheduling.md) · [Power-controlled results](experiments/017-redmi-phase-review.md)

In the earlier free-form MNN run, a human identified all 50 cards from the replies at 6.09 seconds median. Only seven replies passed the list parser and two exceeded eight seconds. [Earlier poker comparison](experiments/012-mnn-poker.md)

The earlier llama.cpp run needed five separate corner requests to reach 10/10 hands, taking 38.19 seconds median. With the five corners together it reached 6/10 in 8.30 seconds. Both runtimes saw the same ten photographs.

An **exact hand** contains the same five rank-and-suit pairs as the photo, in any order. A repeated answer can only earn credit once for a card in a standard deck. If the last card is a nine of hearts and the model says nine of spades, it scores 4/5 cards and zero exact hands. That single error can turn a missed flush into a flush.

[See the ten test images and their labels](fixtures/photos/README.md) · [Inspect all 50 isolated reads](results/single-indices.jsonl)

**Current inference benchmark.** Describe one rocket photo in a short sentence. Compare the same image and prompt across runtime changes. Record prompt processing, output generation and complete request latency. Run `python3 benchmark.py image-description` with the prepared tablet.

On the Redmi, padding and quantizing 27 vision matrices reduced the same three-view request from 22.32 s to 16.25 s. Processing one smaller view of the same upload produced a useful rocket caption in 4.89 s. Both timings exclude model load. [Results and reproduction](experiments/006-projector.md)

**MNN on the same tablet.** Native 448 describes the rocket in 6.05 s with two CPU threads. A 336 overview took 3.44 s across eight photographs and retained the astronaut and star field. A 280 overview took 2.82 s but misidentified both. Model load is separate. [Eight-scene comparison and CPU measurements](experiments/009-mnn-cpu.md)

[Optimization experiment notebook](experiments/README.md)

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

## Experiment timeline

| Step | What we changed | What happened on the tablet |
|---|---|---|
| 1. Start with a full image | Asked the original model to read cards, identify the poker hand and read the table number. | The fresh process reached the 180 s timeout. [Baseline notes](docs/notes/2026-11-27.md) |
| 2. Make image processing cheaper | Stored eligible vision weights in 8 bits. Repeated step 1 with the same image and prompt. | Image encoding fell from 172.55 s to 33.28 s on the repeat run. The second process finished in 45 s. |
| 3. Ask for a single card | Used a 336-pixel vision model, stronger image compression, six CPU threads, a loaded server and a cropped corner. | 8/8 corners correct in 7.44–7.67 s. Five-card text rows with the original prompt scored 2/6. [Measurements](results/vision.jsonl) |
| 4. Compare OCR and separate corners | Tried MiniCPM-OCR and tried reading one corner at a time. | OCR got 2/8 corners in about 15 s each. Four fresh separate reads got both four-card hands right in about 30 s each. Reusing unchanged corners helped on fixed synthetic frames. [OCR](results/ocr.jsonl) · [Growing hands](results/growing.jsonl) |
| 5. Test precision, retries and layout | Tried a higher-precision language model, one retry on suspect cards, and a different image compressor. | Q8 tied Q4 at 2/6 five-card rows. Three retries repaired three cards but left whole-hand accuracy unchanged. The 224-pixel model also got 2/6 and took over 10 s. [Research controls](docs/reproduction-details.md) |
| 6. Change the question | Compared nine prompts under identical settings. | “Transcribe the five cards exactly.” got 3/6 printed rows and 2/4 new corner arrangements. The original prompt got 2/6 and 1/4. [Prompt trials](results/hand-prompts.jsonl) · [Held-out hands](results/hand-holdout.jsonl) |
| 7. Test thinking and temperature | Ran the same six printed hands with thinking on and off, at temperatures 0 and 0.7. | Every group scored 0/6 under free-text symbol scoring. Thinking raised median time from about 7 s to 16–17 s. [Measurements](results/decoding.jsonl) |
| 8. Try full scenes | Tested ten photo-like hands at two temperatures, using the short five-card prompt. | Both temperatures got 0/10 complete hands. Temperature zero recovered 13/50 cards in position and 0.7 recovered 9/50. [Greedy answers](results/photos.jsonl) · [Temperature 0.7](results/photos-warm.jsonl) |
| 9. Try the two fastest CPU cores | Ran the ten scenes on cores 6 and 7. | All ten predictions matched the six-thread run. Median time rose from 8.24 to 9.48 s. [Measurements](results/photos-affinity.jsonl) |
| 10. Give the model more pixels | Uploaded each photo at 672 pixels wide. The encoder used an overview and two detail tiles. | 0/10 hands, 9/50 cards in position, 22.06 s median. We returned to 448 pixels. [Measurements](results/photos-672.jsonl) |
| 11. Ask for a short answer | At 448 pixels, asked for one rank and suit per line with thinking off. Allowed up to 1,536 tokens. | 1/10 exact hands (the diamond flush), 8.85 s median. All ten stopped on their own. [Short answers](results/describe-list.jsonl) |
| 12. Score in any order and enlarge the labels | Preserved the corner pixels and tested the same photos with different layouts. | One enlarged row got 6/10 hands and 43/50 cards, 8.30 s median. [Compare layouts](docs/reproduction-details.md#recognizing-a-hand-in-any-order) |
| 13. Read each located card separately | Made five fresh requests from the same photo. | 10/10 hands and 50/50 cards in 38.19 s median. [Individual answers](results/single-indices.jsonl) |
| 14. Repeat the poker test after CPU optimization | Used the published MNN encoder at native 448, two CPU workers, and one image of five enlarged corners. | The model named all five on 10/10 hands, 6.09 s median, with 8/10 under eight seconds. The automatic list scorer accepted 7/10. [Poker benchmark](experiments/012-mnn-poker.md) |
| 14. Require five compact codes | Sent the five enlarged corners together and constrained the answer to five rank-and-suit codes. | 4/10 hands and 42/50 cards in 8.18 s median. Two hands were correct in under eight seconds. [Answers and timings](results/packed-codes.jsonl) |

The seven-second single-card result and the original 180-second timeout involved different tasks. Steps 1 and 2 are the matched comparison. For exact commands, runtime settings and known limits, see the [reproduction details](docs/reproduction-details.md).

### Automatic corner detection on new camera angles

Four generated photos show four different hands. The host detector found all five card outlines in the overhead, oblique and portrait scenes. It found zero in the overlapping fan. The [visual results](docs/angle-detections.jpg) show every detected outline beside its crop. One oblique seven has a broken printed stroke in the generated photo.

Install the optional host dependency with `python3 -m pip install opencv-python-headless==5.1.0.95` in a virtual environment. To inspect the crops without a tablet, run:

```sh
python3 auto_corners.py fixtures/angles/*.png --out /tmp/poker-angle-crops
```

With the prepared tablet connected, run `python3 benchmark.py angle-hands`. It compares the whole photo with one request per detected corner, scores the hand in any order, and counts missed cards when detection fails. Tablet recognition and latency for this suite are pending.
