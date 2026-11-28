# Research workflow

- Keep documentation and session notes in Markdown. Store runnable code, input images and machine-readable measurements alongside them.
- Use this repository for each verified optimization. Give each working change its own atomic commit with a detailed description and no co-author trailer.
- Exercise the real tablet path. Record the model and projector, input, expected answer, actual answer, latency boundary and exact-match result. Keep proposed improvements and failed comparisons clearly identified.
- Keep heavy inference and conversion on the tablet. Preserve a control so another researcher can reproduce the comparison.

- For inference optimizations, use the single-image description benchmark. Compare input processing and complete request latency on the same image and prompt. Check the description against visible facts. Run card accuracy suites only for card-recognition work or when explicitly requested.
