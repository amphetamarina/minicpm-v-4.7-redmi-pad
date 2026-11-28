"""Fetch the pinned BF16 vision range and match its matrices to MNN by bias and shape."""

import argparse
import hashlib
import json
import math
import struct
import subprocess
from pathlib import Path

SOURCE = "https://huggingface.co/openbmb/MiniCPM-V-4.7-1B/resolve/379f120c2ff3588e6e06559ec6b9ec15cc05114e/model.safetensors"


def fetch_range(start, end, dest):
    partial = dest.with_suffix(dest.suffix + ".part")
    subprocess.run(
        [
            "curl",
            "-fsSL",
            "--retry",
            "3",
            "--range",
            f"{start}-{end - 1}",
            "-o",
            str(partial),
            f"{SOURCE}?range={start}-{end}",
        ],
        check=True,
    )
    if partial.stat().st_size != end - start:
        raise ValueError("server did not return the complete requested range")
    partial.replace(dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("published_weights", type=Path)
    args = parser.parse_args()
    root = args.directory
    root.mkdir(parents=True, exist_ok=True)
    header = root / "state.json"
    if not header.exists():
        fetch_range(0, 8, root / "length")
        (size,) = struct.unpack("<Q", (root / "length").read_bytes())
        fetch_range(8, 8 + size, header)
    if (
        hashlib.sha256(header.read_bytes()).hexdigest()
        != "9f77df87746a101160013e8dd7d1dcc8ca279193c4f5102099c2f47efa2ebc19"
    ):
        raise ValueError("safetensors metadata digest mismatch")
    state = json.loads(header.read_bytes())
    tensors = {
        name: spec
        for name, spec in state.items()
        if name.startswith(("model.vision_tower.", "model.merger."))
    }
    lo = min(t["data_offsets"][0] for t in tensors.values())
    hi = max(t["data_offsets"][1] for t in tensors.values())
    data = root / "vision.bf16"
    if not data.exists():
        base = 8 + header.stat().st_size
        fetch_range(base + lo, base + hi, data)
    if data.stat().st_size != hi - lo:
        raise ValueError("unexpected BF16 range length")
    digest = hashlib.sha256()
    with data.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if (
        digest.hexdigest()
        != "cf1dfbf13813e205ef571ffb921b3fb7266244537e3bea21a98cc2fb12f09ed8"
    ):
        raise ValueError("BF16 vision range digest mismatch")
    matrices = {}
    with data.open("rb") as source:
        for name, bias in tensors.items():
            weight = tensors.get(name.removesuffix(".bias") + ".weight", {})
            if not name.endswith(".bias") or len(weight.get("shape", [])) not in (2, 4):
                continue
            if bias["dtype"] != "BF16" or weight["dtype"] != "BF16":
                raise ValueError(name)
            start, stop = bias["data_offsets"]
            source.seek(start - lo)
            raw = source.read(stop - start)
            floats = b"".join(b"\0\0" + raw[i : i + 2] for i in range(0, len(raw), 2))
            key = hashlib.sha256(floats).digest()
            if key in matrices:
                raise ValueError(f"ambiguous bias for {name}")
            shape = weight["shape"]
            matrices[key] = (
                shape[0],
                math.prod(shape[1:]),
                weight["data_offsets"][0] - lo,
            )
    plan = []
    with args.published_weights.open("rb") as weights:
        for line in (root / "layout").read_text().splitlines():
            old, rows, cols, groups, header = map(int, line.split())
            weights.seek(old + header + rows * cols + 8 * groups)
            key = hashlib.sha256(weights.read(4 * rows)).digest()
            r, c, offset = matrices.pop(key)
            if (r, c) != (rows, cols) or rows * cols % groups:
                raise ValueError("incompatible matrix")
            plan.append(f"{old} {rows} {cols} {groups} {header} {offset}\n")
    if len(plan) != 171 or matrices:
        raise ValueError("expected a one-to-one match for every published matrix")
    (root / "plan").write_text("".join(plan))


if __name__ == "__main__":
    main()
