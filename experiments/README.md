# Optimization experiments

Use one Markdown note per experiment. Start with the hypothesis and control. After the run, link the raw measurements, record the device and runtime settings, compare input processing, end-to-end latency and the visible facts in the description, and explain what to keep or discard. Keep unsuccessful trials here too.

Each note opens with its **status**, a one-line **headline** and its main **raw results**. Statuses:

- **Kept** means adopted for later work or kept as the reference configuration.
- **Discarded** means measured, did not win, and is not used further.
- **Superseded** means replaced by a later experiment or by a changed benchmark.
- **Mixed** means some changes were kept and others discarded.
- **Review** or **diagnostic** marks a check or profile rather than a candidate change.
- **Final** marks the closing verification of the selected configuration.

## llama.cpp on the Redmi (001–007)

| # | Question | Outcome | Status |
|---|---|---|---|
| [001](001-profile-image-request.md) | Where does the Redmi spend time reading an image? | The 27 feed-forward down projections took 43.8% of traced vision time. | Diagnostic |
| [002](002-neon-dot.md) | Can NEON register widening speed up the half-precision dot product? | Saved 0.09 s per request; six answers changed. | Discarded |
| [003](003-tiled-projection.md) | Can weights be reused across four image positions? | Ten-photo median fell from 8.23 to 7.53 s. A later audit found the corner control had used the stock fallback. | Superseded |
| [004](004-image-description.md) | How long does one ordinary image description take? | 22.32 s stock and 19.45 s tiled at 448 px. | Kept |
| [005](005-overview.md) | Can one overview describe the complete scene? | 336 overview: 7.62 s. Smaller ones sometimes described a different scene. | Kept (opt-in) |
| [006](006-projector.md) | Does padding the feed-forward weights plus native sizing help? | 22.32 → 16.25 s padded Q8; 16.16 s with native 448 metadata. | Kept |
| [007](007-review.md) | Which proposed optimizations survive an audit? | Projector padding and the native planner were the strongest claims. | Review |

## MNN runtime (008–012)

| # | Question | Outcome | Status |
|---|---|---|---|
| [008](008-mnn.md) | How does MNN compare on the same rocket caption? | CPU, 280 overview: 2.71 s. | Kept |
| [009](009-mnn-cpu.md) | What do two CPU threads actually do? | Native 448: 6.05 s sustained. Eight scenes: 5.85 s native, 3.44 s at 336, 2.82 s at 280. | Kept |
| [010](010-mnn-four-bit-vision.md) | Does four-bit vision improve latency? | 46% fewer weight bytes, but vision slowed from 3.83 to 4.23 s and captions got worse. | Discarded |
| [011](011-mnn-scheduling.md) | Should little cores get a smaller share? | Equal partitioning helped eight workers; two workers still won at 2.73 s. | Discarded |
| [012](012-mnn-poker.md) | Can MNN read five cards? | Packed corners: 10/10 hands at 6.09 s. Untouched photos: 7/10 at 6.21 s. | Kept |

## Redmi policy, scheduling and graphs (013–019)

| # | Question | Outcome | Status |
|---|---|---|---|
| [013](013-redmi-output-and-resolution.md) | Can a five-card reply be bounded, and how does camera input behave? | Natural-list grammar read 10/10 marked hands, all under eight seconds. | Kept |
| [014](014-redmi-phase-scheduling.md) | Can vision and decode workers be split? | Two A76 workers won every paired round; eight-worker settings lost. | Discarded |
| [015](015-redmi-vision-cache.md) | Where does the vision encoder spend time? | The dot kernel took 57.78% of vision cycles. Every output-channel block width regressed. | Profile kept; blocking discarded |
| [016](016-redmi-display-state.md) | Does display state change inference speed? | 6.08 s with the display on versus 7.56 s off, at the same reported clock. | Kept |
| [017](017-redmi-phase-review.md) | Which graph changes and schedules survive review? | GELU saved 271 ms of vision time. Q/K/V was neutral and native attention saved none. | Mixed |
| [018](018-redmi-core-kernels.md) | Do separate A76 and A55 dot kernels help? | 1.10% slower for A76 and 6.53% slower for both. Dispatch was verified. | Discarded |
| [019](019-redmi-final-verification.md) | Final caption and hand verification | Queue plus GELU: 4.63 s packed-hand median and 4.604 s sustained; the strict decode gate was missed. | Final |

The earlier, pre-notebook work is summarized in the [progress timeline](../docs/progress-timeline.md) and [reproduction details](../docs/reproduction-details.md). Raw runs live in [results](../results/).
