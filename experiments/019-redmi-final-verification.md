# 019 — Final Redmi caption and five-card verification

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
