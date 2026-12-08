# 012 — Read five poker cards with the optimized MNN CPU runtime

**Status.** Kept: packed corners on MNN.
**Headline.** Packed corners read 10/10 marked hands at 6.09 s median; untouched photos gave 7/10 at 6.21 s.
**Raw results.** [Native packed answers](../results/mnn-poker/w8-native.jsonl) · [Reviewed results](../results/mnn-poker/review-summary.tsv) · [Automatic scores](../results/mnn-poker/summary.tsv)

**One image can be enough.** At native 448, giving the Redmi one row of all five enlarged corners produced all five correct cards on 10/10 hands. Median time until the reply was **6.09 seconds per hand**. This uses the ten marked research photos. Reviewing the untouched photos as they came from the camera gave **7/10 exact hands at 6.21 seconds**.

## Same photographs and same question

The values below count the cards named in the answers. We independently transcribed the three joint-input MNN methods, including explanations and final lists, and reviewed the archived whole and packed answers. The individual-corner method uses the same scorer as the archived run. A rank paired with an invented suit such as “Clots” is unresolved. A repeated or extra card prevents an exact hand.

| What MNN saw | Requests per hand | Archived llama.cpp | Native MNN, two A76s | MNN cards identified | Exact and under 8 s |
|---|---:|---:|---:|---:|---:|
| The original photograph with five cards | 1 | 1/10 in 8.85 s | **7/10 in 6.21 s** | 48/50 | 5/10 |
| All five enlarged corners together in one row | 1 | 6/10 in 8.30 s | **10/10 in 6.09 s** | 50/50 | 8/10 |
| Three enlarged corners, then the other two | 2 | 6/10 in 15.75 s | 10/10 in 11.00 s | 50/50 | 0/10 |
| Each enlarged corner separately | 5 | 10/10 in 38.19 s | 8/10 in 23.62 s | 48/50 | 0/10 |

On the untouched photos, the model added a sixth card on photo02, omitted a queen on photo06 and called the king of clubs a king of spades on photo08. Packed corners fixed those three hands. On the packed run eight replies finished below eight seconds. Photo02 took 8.61 s and photo07 took 19.16 s, including 358 generated tokens before the latter's correct final list. [Raw answers and timings](../results/mnn-poker/w8-native.jsonl) · [Per-hand transcriptions](../results/mnn-poker/readable-native.tsv) · [Reviewed results](../results/mnn-poker/review-summary.tsv)

**Recognition and parsing are separate requirements.** The automatic scorer with list markup removed accepted 7/10 native packed hands and 3/10 untouched photos. Three of the correctly named packed hands used numbered entries with parenthetical notes or repeated their final list. The hand review credits the cards the model explicitly named. The 6.09 seconds measures time until the model finished its answer. It excludes human review. The strict original parser and list-markup results are both available for integration work. [Automatic scores](../results/mnn-poker/summary.tsv)

## How resolution changes the result

At overview 336, five separate corner requests took **13.60 s**, with 48/50 cards and 8/10 exact hands. Both errors were invalid suit names. At 280, the same method took **10.22 s** and recovered just 21/50 cards and 1/10 hands. The small overview that worked well on the rocket lost important detail in suits. Faster image encoding alone did not improve poker accuracy. [336 outputs](../results/mnn-poker/w8-336.jsonl) · [280 outputs](../results/mnn-poker/w8-280.jsonl)

At 224, the five single-card reads finished in 7.24 s median, but only 7/50 cards were correct and no hand was exact. Colors such as “red” appeared in place of specific suits. Smaller inputs crossed the time target at the expense of recognizing the cards. [224 corner readings](../results/mnn-poker/w8-224.jsonl)

We repeated the packed and single methods with the eight-worker equal partition from experiment 011. The packed final lists still named 50/50 cards. Completion took 6.30 s median with seven exact hands below eight seconds. Native two-worker MNN remains preferable for the packed hands on this tablet. [Eight-worker measurements](../results/mnn-poker/w8-native-eight-equal.jsonl) · [Worker experiment](011-mnn-scheduling.md)

Finally we ran an actual selective rescan in one resident process. A 336 single-corner answer triggered one native retry only when it failed to yield one legal card. Two of 50 answers triggered it. The nine of clubs on photo09 was recovered. The queen of clubs on photo06 still came back as “Queen, Clots”. This gave **9/10 hands, 49/50 cards, 13.58 s median**. The two hands requiring a retry took 18.24 and 18.36 s. The retry uses the same pixels with a larger internal vision grid, and cannot detect a confidently wrong legal card. [Initial answers, retry reasons and final outputs](../results/mnn-poker/w8-336-rescan.jsonl)

## How to read the numbers

The dataset is the same ten previously labeled five-card hands. Each test sees pixels and the original English prompt. The tablet receives PNG bytes and the question. Each temporary filename uses a process ID and request number. The labels stay on the host for scoring. An exact hand contains the five expected rank-and-suit pairs in any order, with no missing, extra or repeated predictions. The card score counts matching pairs with their multiplicity. For the reported comparison we strip leading Markdown bullets, list numbers and paired bold markers before passing the answers to the historical scorer. The original strict scores are also saved. Removing list markup leaves all four archived baseline scores identical.

For **whole**, the model sees the full 448-pixel-wide photograph. For **packed**, the same five manually located corners fill one row. **Split** sends the first three and last two corners as separate images. **Single** sends five enlarged corners, one at a time. The crop boundaries and FFmpeg filters are the same as the archived llama.cpp benchmark. This measures recognition given those coordinates. A camera app would also need to locate them.

MNN used the published eight-bit vision graph and four-bit language graph, greedy sampling, thinking off, a maximum of 1,536 tokens, and a fresh context per request. The model stayed resident and received an excluded rocket warmup. Within a run we rotated method order for each hand. Each timed hand includes FFmpeg, PNG transfer over USB, inference and receipt of the text. The earlier whole-photo log retained request time only. The table compares request latency in that row. Differences in runtime, transport and output length all contribute to a deployment comparison.

## Reproduce

Set up the published MNN CPU runtime from [experiment 008](008-mnn.md). In its SDK working directory, keep the tablet connected by ADB. The earlier linked crop code and ten fixtures live in this checkout.

```bash
"$ndkbin/clang++" --target=aarch64-linux-android28 -std=c++17 -O2 \
    -IMNN-3.6.2/include -IMNN-3.6.2/transformers/llm/engine/include \
    "$repo/experiments/mnn/poker/reader.cpp" -L"$sdk/arm64-v8a" \
    -Wl,--allow-shlib-undefined -lllm -o poker-reader
adb push poker-reader "$device/"
adb shell "chmod 700 $device/poker-reader"
adb push poker-reader "$device/poker-reader-rescan"
adb shell "chmod 700 $device/poker-reader-rescan"
for size in native 336 280 224; do
    flags=()
    if [[ $size != native ]]; then flags=(--overview "$size"); fi
    python3 "$repo/experiments/mnn/configure.py" model cpu --threads 2 --power high "${flags[@]}"
done
adb push model/bench-cpu-*.json model/metadata-cpu-*.json "$device/model/"
cd "$repo"
mkdir -p /tmp/mnn-poker
for size in 336 280 native; do
    python3 experiments/mnn/poker/run.py "$size" > "/tmp/mnn-poker/w8-$size.jsonl"
done
python3 experiments/mnn/poker/run.py 224 --modes single > /tmp/mnn-poker/w8-224.jsonl
# Prepare the optional eight-worker frontend and its native rate-100 config from experiment 011 first.
python3 experiments/mnn/poker/run.py native --eight-equal --modes packed single > /tmp/mnn-poker/w8-native-eight-equal.jsonl
python3 experiments/mnn/poker/run.py 336 --modes single --retry-native > /tmp/mnn-poker/w8-336-rescan.jsonl
python3 experiments/mnn/poker/report.py /tmp/mnn-poker/*.jsonl
python3 experiments/mnn/poker/review.py results/mnn-poker/readable-native.tsv
```
