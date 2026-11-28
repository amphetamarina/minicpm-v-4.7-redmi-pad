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
    parser.add_argument("--overview", type=int, choices=(224, 246, 280, 336))
    parser.add_argument(
        "--power", choices=("high",), help="Request the high-power CPU policy"
    )
    parser.add_argument("--precision", choices=("low", "normal"), default="low")
    parser.add_argument("--memory", choices=("low", "high"), default="low")
    parser.add_argument("--attention-mode", type=int, choices=(0, 8, 9))
    parser.add_argument(
        "--chat-cache",
        choices=("on", "off"),
        help="Use the conversation API with reusable KV",
    )
    parser.add_argument(
        "--q4-vision",
        action="store_true",
        help="Use the experimental visual-q4.mnn weights",
    )
    parser.add_argument(
        "--little-core-rate",
        type=int,
        choices=(33, 50, 100),
        help="Use the capacity hint in the rebuilt scheduling frontend",
    )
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
    if args.power:
        case += "-high-power"
    if args.precision != "low":
        case += "-" + args.precision
    if args.memory != "low":
        case += "-" + args.memory + "-memory"
    if args.attention_mode is not None:
        case += f"-attn{args.attention_mode}"
    if args.chat_cache:
        case += "-chat-" + args.chat_cache
    if args.q4_vision:
        case += "-q4"
        config["visual_model"] = "visual-q4.mnn"
    if args.little_core_rate is not None:
        case += f"-rate{args.little_core_rate}"
        config["little_core_rate"] = args.little_core_rate
    metadata_name = f"metadata-{case}.json"
    config.update(
        llm_config=metadata_name,
        backend_type=args.backend,
        thread_num=args.threads,
        precision=args.precision,
        sampler_type="greedy",
        temperature=0,
        top_k=1,
        prompt_cache=False,
        mllm=dict(
            backend_type=args.backend,
            thread_num=args.vision_threads or args.threads,
            precision=args.precision,
            memory=args.memory,
        ),
    )
    if args.chat_cache:
        config["reuse_kv"] = True
        config["prompt_cache"] = args.chat_cache == "on"
    config["memory"] = args.memory
    if args.power:
        config["power"] = config["mllm"]["power"] = args.power
    if args.attention_mode is not None:
        config["attention_mode"] = args.attention_mode
    config["async"] = False
    (root / metadata_name).write_text(json.dumps(metadata, indent=2) + "\n")
    path = root / f"bench-{case}.json"
    path.write_text(json.dumps(config, indent=2) + "\n")
    print(path)


if __name__ == "__main__":
    main()
