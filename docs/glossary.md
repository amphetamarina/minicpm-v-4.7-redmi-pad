# Glossary

Recurring terms, with the experiment that introduced or measured each one.

| Term | Meaning | Introduced or measured in |
|---|---|---|
| marked photo | A five-card scene whose corner positions were marked by hand, so experiments can crop exact corners. | [012](../experiments/012-mnn-poker.md) · [019](../experiments/019-redmi-final-verification.md) |
| untouched photo | The same ten photographs sent whole, without marked crops. | [012](../experiments/012-mnn-poker.md) |
| packed | Five enlarged corners combined into one image and sent in one request. | [Scoring and layouts](reproduction-details.md#recognizing-a-hand-in-any-order) |
| split | The first three corners, then the last two, in separate requests. | [Scoring and layouts](reproduction-details.md#recognizing-a-hand-in-any-order) |
| single | One request per enlarged corner. | [Scoring and layouts](reproduction-details.md#recognizing-a-hand-in-any-order) |
| masked | Corners kept at their original size and position on the scene. | [Scoring and layouts](reproduction-details.md#recognizing-a-hand-in-any-order) |
| exact hand | The same five rank-and-suit pairs as the photo, in any order, with multiplicity respected. | [Scoring and layouts](reproduction-details.md#recognizing-a-hand-in-any-order) |
| matched cards | Predicted cards that pair with an unused expected card; the partial score for a hand. | [`hand_score.py`](../hand_score.py) |
| grammar | An output constraint applied while sampling, so the reply must follow a fixed shape. | [013](../experiments/013-redmi-output-and-resolution.md) |
| strict grammar | The narrow five-code form, one rank and suit per line. | [013](../experiments/013-redmi-output-and-resolution.md) |
| natural-list grammar | A wider grammar that accepts face-card initials, capitals, numbering and bullets, but stops after five cards. | [013](../experiments/013-redmi-output-and-resolution.md) |
| one-view | Cap the image planner at a single view instead of an overview plus detail crops. | [013](../experiments/013-redmi-output-and-resolution.md) |
| native 448 | Use the model's original image-size metadata rather than the 336 override. | [006](../experiments/006-projector.md) |
| overview | One aspect-preserving view at a target size, from 112 to 336 pixels. | [005](../experiments/005-overview.md) |
| 16× / 4× | Vision-token compression factors of the projector. | [Settings](reproduction-details.md#settings-behind-the-measurements) |
| projector | The part of the model that turns an image into input the language model can read. | [006](../experiments/006-projector.md) |
| vision time | Time inside the image encoder, as opposed to language prefill or decode. | [008](../experiments/008-mnn.md) · [009](../experiments/009-mnn-cpu.md) |
| first text | Time until the first nonempty stream write. | [008](../experiments/008-mnn.md) |
| complete request | The full response over the transport, with the model already loaded. | [001](../experiments/001-profile-image-request.md) · [004](../experiments/004-image-description.md) |
| sustained | Ten consecutive requests on the same input after an excluded warmup, used for stable medians and telemetry. | [014](../experiments/014-redmi-phase-scheduling.md) |
| paired round | One candidate and one control run back to back on the same input; the order reverses between rounds. | [014](../experiments/014-redmi-phase-scheduling.md) · [017](../experiments/017-redmi-phase-review.md) |
| control | The reference configuration in a comparison. | [017](../experiments/017-redmi-phase-review.md) |
| gate | A pre-declared acceptance rule, such as 15% faster or no decode regression. | [019](../experiments/019-redmi-final-verification.md) |
| warmup | The first request after model load, excluded from the measurements. | [014](../experiments/014-redmi-phase-scheduling.md) |
| rate | The MNN little-core capacity hint: 33, 50 (default) or 100 (equal). | [011](../experiments/011-mnn-scheduling.md) · [014](../experiments/014-redmi-phase-scheduling.md) |
| pin, split, queue | Worker-placement controls: pin workers, split decode onto two workers, or let workers claim tiles from a queue. | [014](../experiments/014-redmi-phase-scheduling.md) |
| Phase 1–4 | The four stages of the Redmi study: policy and resolution, scheduling, vision graphs, and final verification. | [013](../experiments/013-redmi-output-and-resolution.md) to [019](../experiments/019-redmi-final-verification.md) |
| A76 / A55 | The two big Cortex-A76 cores (6–7) and six little Cortex-A55 cores (0–5). | [007](../experiments/007-review.md) |
| decode ms per token | Time from first text to the end, divided by the remaining token intervals. | [016](../experiments/016-redmi-display-state.md) |
| prompt tokens | Tokens in the image-plus-question input, reported by the server. | [009](../experiments/009-mnn-cpu.md) |
| MNN | Alibaba's inference engine, used as the independent runtime baseline. | [008](../experiments/008-mnn.md) |
| llama.cpp b12818 | The pinned Android runtime used for the llama.cpp measurements. | [Settings](reproduction-details.md#settings-behind-the-measurements) |
