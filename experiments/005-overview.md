# 005 — Read the complete scene once

**Status.** Kept as an opt-in planner.
**Headline.** A single 336 overview described the rocket in 7.62 s; 224, 168 and 112 sometimes described a different scene.
**Raw results.** [336](../results/overview/336.jsonl) · [224](../results/overview/224.jsonl) · [168](../results/overview/168.jsonl) · [112](../results/overview/112.jsonl)

Keep the 448-pixel rocket upload, prompt and language model fixed. The normal planner sends an overview plus two detail views. For a single-sentence scene description, the experimental planner sends one overview of the entire image. It uses the model's existing aspect-aware resize and patch alignment. The size setting is a target, so neither side necessarily has that exact pixel count. Omitting detail views reduces the work and can lose information.

## Results

Each timing is the median of three fresh image requests with the model already loaded. All twelve 16× overview requests used the same tiled backend as the [19.45 s three-view control](../results/rocket/448-tile.jsonl). The 4× trials use the earlier fourfold projector and stock CPU kernels. A useful caption must identify a standing rocket, launch-site structures and lights.

| Vision compression | Overview target | Complete request | What the model saw |
|---|---:|---:|---|
| 16× | 336 | [7.62 s](../results/overview/336.jsonl) | Rocket between illuminated structures |
| 16× | 224 | [4.89 s](../results/overview/224.jsonl) | Tree in a forest |
| 16× | 168 | [3.47 s](../results/overview/168.jsonl) | Indoor corridor |
| 16× | 112 | [2.86 s](../results/overview/112.jsonl) | Tree in a forest |
| 4× | 224 | [8.16 s](../results/overview/fourfold224.jsonl) | Lit towers and an unidentified vertical structure |
| 4× | 168 | [5.43 s](../results/overview/fourfold168.jsonl) | Lit towers, omitted rocket |

The 336 overview retained the key facts on this photo. Smaller overviews sometimes produced fluent descriptions of a completely different scene. We count those as failures. This benchmark measures one scene. It does not establish general reliability.

## Reproduce on the prepared Redmi

```sh
experiments/arm-kernel/build-overview.sh
experiments/arm-kernel/build.sh tile
python3 benchmark.py image-description --overview-size 336 --experiment-backend tile
```

Use `--fourfold --overview-size 224` for the fourfold comparison after preparing that optional projector. The planning override applies only to the experimental process.
