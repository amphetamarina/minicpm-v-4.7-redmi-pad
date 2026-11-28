"""Write benchmark configs alongside the published MiniCPM-V 4.7 MNN export."""

import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("backend", choices=("cpu", "opencl", "vulkan"))
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument(
        "--vision-threads", type=int, help="Override CPU threads for the image encoder"
    )
    parser.add_argument("--overview", type=int, choices=(224, 246, 280))
    args = parser.parse_args()
    if args.threads < 1 or (
        args.vision_threads is not None and args.vision_threads < 1
    ):
        parser.error("--threads must be positive")
    if args.backend != "cpu" and (args.threads != 4 or args.vision_threads):
        parser.error("use 4 (the upstream GPU mode setting) for GPU trials")
    root = args.model
    config = json.loads((root / "config.json").read_text())
    metadata = json.loads((root / "llm_config.json").read_text())
    metadata["jinja"].setdefault("context", {})["enable_thinking"] = False
    if args.overview:
        metadata.update(image_size=args.overview, vision_max_slice_nums=1)
    case = f"{args.backend}-{args.threads}-{args.overview or 'native'}"
    if args.vision_threads:
        case += f"-vision{args.vision_threads}"
    metadata_name = f"metadata-{case}.json"
    config.update(
        llm_config=metadata_name,
        backend_type=args.backend,
        thread_num=args.threads,
        precision="low",
        sampler_type="greedy",
        temperature=0,
        top_k=1,
        prompt_cache=False,
        mllm=dict(
            backend_type=args.backend,
            thread_num=args.vision_threads or args.threads,
            precision="low",
            memory="low",
        ),
    )
    config["async"] = False
    (root / metadata_name).write_text(json.dumps(metadata, indent=2) + "\n")
    path = root / f"bench-{case}.json"
    path.write_text(json.dumps(config, indent=2) + "\n")
    print(path)


if __name__ == "__main__":
    main()
