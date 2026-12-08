# 006 — Pad the feed-forward weights and measure native image sizing

**Status.** Kept: padded Q8 projector and native 448 metadata.
**Headline.** Padding plus Q8 reduced the three-view request from 22.32 to 16.25 s, and native 448 metadata took it to 16.16 s.
**Raw results.** [Padded full Q8](../results/padded/full-q8.jsonl) · [Native 448](../results/padded/native448.jsonl) · [Overview 280 Q8](../results/padded/overview280-q8.jsonl)

We changed the projector representation on the Redmi Pad 2. The 27 vision feed-forward down matrices originally have 4,304 inputs. A Q8_0 block holds 32 weights. Extending the hidden width to 4,320 adds 16 zeros per down-weight row and 16 zero output channels to each up projection and its bias. This leaves the mathematical result unchanged before quantizing. The conversion preserves the original file and checks its SHA-256. Reading the three output headers confirmed all 27 down matrices were F16, Q8_0 and Q4_0 respectively.

Each row is a median of three requests on the same 448 × 298 rocket upload with b12818, 16× compression, Q4_K_M language model, greedy decoding and six CPU threads unless specified. The column marked prompt includes vision encoding and language prefill. The small timing differences between adjacent settings need a counterbalanced repeat. One scene can establish a useful example but cannot establish recognition quality across scenes.

| Change | Views | Prompt | Complete request | Caption observation |
|---|---:|---:|---:|---|
| [Original, size 336](../results/rocket/448-ref.jsonl) | 3 | 20.94 s | 22.32 s | Rocket, towers, lights |
| [Padded, down still F16](../results/padded/full-f16.jsonl) | 3 | 21.16 s | 22.52 s | Same text as the original |
| [Padded Q8_0](../results/padded/full-q8.jsonl) | 3 | 15.08 s | 16.25 s | Rocket and lights, towers called cranes |
| [Padded Q4_0](../results/padded/full-q4.jsonl) | 3 | 15.43 s | 16.92 s | Rocket, lights, cranes and towers |
| [Padded Q8_0, eight threads](../results/padded/eight-q8.jsonl) | 3 | 14.68 s | 15.91 s | Same text as six threads |
| [Original weights, native size 448](../results/padded/native448.jsonl) | 1 | 14.64 s | 16.16 s | Upright rocket, launchpad, towers, streetlights |
| [Padded Q8_0, overview 336](../results/padded/overview-q8.jsonl) | 1 | 5.34 s | 6.59 s | Rocket, towers and lights |
| [Padded Q8_0, overview 280](../results/padded/overview280-q8.jsonl) | 1 | 3.88 s | 4.89 s | Central rocket, supports and ground lights |
| [Padded Q8_0, overview 252](../results/padded/overview252-q8.jsonl) | 1 | 3.89 s | 4.93 s | Same text and prompt-token count as 280 |
| [Padded Q4_0, overview 280](../results/padded/overview280-q4.jsonl) | 1 | 3.94 s | 5.08 s | Rocket, support structures and lights |

Padding plus Q8 reduced the original three-view request by 6.07 seconds using stock CPU kernels. The projector shrank from about 694 MiB to 576 MiB. On the smaller overview the model reported four supports. The acceptance check covers the rocket, surrounding structures and lights. It does not verify that count. The equal caption from the padded F16 control checks output on this scene only. We have not compared final embeddings.

Restoring the original 448 metadata independently changed the ordinary planner from three graphs of 560 initial positions to one graph of 1,120. Median batch encoding fell from 19.08 s to 13.31 s, a factor of 1.43. The traced graph and encode timers are nested. [Native trace](../results/padded/native448-stages.tsv) · [336-projector trace with the same upload](../results/rocket/448-stages.tsv)

## Reproduce

Use the stock setup from the main README, Zig 0.16.0, ADB and FFmpeg. Run from the repository root.

```sh
./prepare.sh native-448
python3 benchmark.py image-description --native-448
python3 experiments/padded-projector/prepare.py
python3 benchmark.py image-description --padded-projector f16
python3 benchmark.py image-description --padded-projector q8
python3 benchmark.py image-description --padded-projector q4
experiments/arm-kernel/build-overview.sh
python3 benchmark.py image-description --padded-projector q8 --overview-size 280
```

Use `--caption-threads 8` for the eight-thread comparison. The native-size control restores only the image-size metadata on a copy of the original Q8 projector. Only an explicit overview setting loads the experimental planner.


## Native 448 with the padded Q8 projector

On the same 448 × 298 rocket PNG, this combination took **12.52 s** at six threads and **13.65 s** at two threads pinned to the A76s, after an excluded warmup. Prompt times were 10.92 and 12.08 s. Both used 99 prompt tokens and identified the rocket, towers and lights. A second series including the first request gave 12.59 and 13.65 s. MNN at the same native size and two pinned cores took 6.05 s. The comparison matches the image, question, greedy decoding, native planner and nominal weight widths. GGUF uses Q8_0 vision and Q4_K_M language while the MNN deployment uses its own weights, kernels and direct API. This is a deployment comparison. [Six-thread warm run](../results/mnn-cpu/llama-warm-six.jsonl) · [Two-thread warm run](../results/mnn-cpu/llama-warm-two.jsonl) · [MNN](009-mnn-cpu.md)

The padding utility now writes the extra feed-forward rows and bias elements explicitly. Regenerating the previous padded F16 and Q8 files produced identical SHA-256 hashes. The native test then changed the image-size metadata in a separate Q8 copy. [Before and after hashes](../results/mnn-cpu/gguf-padding.sha256)

```bash
python3 experiments/padded-projector/prepare.py
./prepare.sh native-448-padded-q8
python3 benchmark.py image-description --native-448 --padded-projector q8 --caption-warmup --caption-threads 6
python3 benchmark.py image-description --native-448 --padded-projector q8 --caption-warmup --caption-threads 2 --redmi-big-cores
```
