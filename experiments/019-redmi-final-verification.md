# 019 — Final Redmi caption and five-card verification

**Status.** Final verification.
**Headline.** The eight-worker queue with GELU was fastest: 4.63 s median for packed hands and 4.604 s sustained, but it missed the strict decode-regression gate.
**Raw results.** [Paired timings](../results/redmi-cache/final/paired) · [Hand scores](../results/redmi-cache/final/hands.tsv) · [Sustained](../results/redmi-cache/final/sustained.tsv)

All configurations use MNN 3.6.2 on the Redmi Pad 2 CPU, low precision and memory settings, eight-bit visual weights, four-bit language weights, thinking off, and a single 448-pixel view. The screen is on and the tablet is connected by USB. The two-core reference and the queue use the original visual graph. The combined candidate also uses the native GELU graph from experiment 017. All three use MNN's original assembly.

The queue uses eight pinned workers during vision and language prefill. Two A76 workers generate the answer. The reference uses the two A76 cores throughout. The card decoder accepts natural lists and stops after five cards. Each hand is read in one model request. A packed input contains five previously marked corners. An untouched input uses the original photograph. The four angle inputs use the automatic detector and its whole-photo fallback.

## Paired timing

Each setting ran in six independent processes with a discarded warmup. Each successive round reversed the order. Each caption described the same 448-pixel rocket image. The reference took 6.115 s median, the queue 4.854 s, and the queue with GELU 4.606 s. The combined candidate won all six end-to-end pairs with a median paired reduction of 24.81%. The medians for image encoding were 3.886, 3.063 and 2.770 s respectively. The reference generated 26 tokens and the combined configuration generated 27. [Individual timings and captions](../results/redmi-cache/final/paired)

## Reproduce the comparison

Prepare the eighteen scene inputs and the Phase 2 runtime as described in experiment 014. Install the 28-operation native GELU graph as described in experiment 017. The final manifest specifies the shared libraries, model override, worker placement, one-view cap and queue controls. From the repository root run the following commands in the environment with Android platform tools and the experiment's Python dependencies.

```sh
p=experiments/mnn/redmi
d=results/redmi-cache/final
bash "$p/cache/run.sh" "$model" "$scenes" "$d/variants.json" "$work/final" --whole-photos
python3 "$p/paired-rounds.py" "$work/final/paired-plan.json" "$work/final/paired" --control reference448
python3 "$p/verify.py" schedule "$work/final/gates" --control reference448
python3 "$p/report.py" poker "$work/final/gates"
python3 "$p/check-hands.py" "$work/final/gates"
```

A process block is complete once its expected set of JSONL records is committed by the runner. The matrix verifier checks their fixture order and timings. The two hand scorers evaluate raw answers against the five expected card identities, with multiplicity, in any order. Captions are checked against the image rubric using the fixture and the hash of the returned text. The scene set contains 18 inputs from 17 source photos, including a matched exposure pair. Reported hand accuracy is accuracy on these fixtures.

## Final accuracy and sustained timing

The full matrix contains 156 measured requests after warmups, in addition to the 18 paired timing requests above. Each build processed 18 caption inputs, 10 marked hands packed together, the same 10 original photos untouched, four camera-angle fixtures and 10 consecutive rocket captions. All five-card outputs parsed automatically using two independent scorers. The scene rubric records the fixture and text hash for all 33 distinct caption/fixture pairs.

| Measured outcome | Two A76 cores | Queue, original graph | Queue with GELU |
|---|---:|---:|---:|
| Scene main subjects correct | 16/18 | 16/18 | 17/18 |
| Captions with a material error | 5/18 | 5/18 | 4/18 |
| Scene caption median / maximum | 5.58 / 6.14 s | 4.48 / 5.81 s | 4.26 / 5.27 s |
| Packed hands exact / median | 10/10 · 5.92 s | 10/10 · 4.77 s | 10/10 · 4.63 s |
| Maximum time for a packed hand | 6.21 s | 4.95 s | 4.82 s |
| Untouched hands exact / median | 8/10 · 6.15 s | 8/10 · 4.97 s | 7/10 · 4.71 s |
| Angle hands exact / median | 4/4 · 5.77 s | 4/4 · 4.68 s | 4/4 · 4.47 s |
| Sustained rocket vision / complete | 3.864 / 6.110 s | 3.018 / 4.901 s | 2.719 / 4.604 s |
| Sustained decode, ms per token after first text | 38.47 | 38.97 | 39.41 |

**For reading hands directly from an untouched photo, the queue with the original graph preserved the reference's 48/50 card identities and 8/10 exact hands.** With GELU, two additional spades on photo02 were read as clubs. That left 46/50 card identities across the untouched inputs. Where five corners were supplied in one image, the queue with GELU returned all 50 identities, and all ten hands were under five seconds. Both queue variants returned all 20 cards on the angle inputs, including the overlapping fan routed to the whole photograph. [Hand scores](../results/redmi-cache/final/hands.tsv) · [Raw responses](../results/redmi-cache/final/gates)

**The queue with GELU had the best measured caption latency and scene scores.** On ten sustained rocket requests it saved 29.6% of vision latency and 24.6% end to end. The strict Phase 2 speed rule also requires decode milliseconds per token to stay at or below the reference. Both accelerated builds missed that condition by about 0.50 and 0.94 ms/token respectively. This is the recorded gate decision; the experiment does not establish the statistical significance of that decode difference. [Sustained comparison](../results/redmi-cache/final/sustained.tsv) · [Paired gains](../results/redmi-cache/final/paired-vs-reference.tsv) · [Caption scores](../results/redmi-cache/final/scene-scores.tsv) · [Judgments](../results/redmi-cache/final/caption-audit.tsv)

All 30 post-request thermal-status readings were zero. Peak resident memory ranged from 1,197,124 to 1,198,384 KiB across sustained requests. Battery temperature ranged from 30.7 to 32.4 °C. The display was on in all 66 independent observations from the monitoring service. The post-request CPU frequencies are snapshots after work completes. [Display and battery observations](../results/redmi-cache/final/display-battery.tsv)
