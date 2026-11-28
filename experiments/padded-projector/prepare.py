"""Zero-pad the verified vision feed-forward width, then quantize it on Android."""

import argparse
import math
from pathlib import Path
import struct
import subprocess
import tempfile

from subprocess import check_call as run

DEVICE = "/data/local/tmp/minicpm-v-poker-b12818"
SOURCE = "vision-336.gguf"
DIGEST = "bc0fc56f6f6e0655d0c8c18df99426cb64c52bba5cc0c5ee244e55bedb6b039b"


def layout(header):
    # This file layout is tied to the SHA-256 above. Preserve all other metadata.
    width_pos = header.index(b"clip.vision.feed_forward_length") + len(
        b"clip.vision.feed_forward_length"
    )
    assert struct.unpack_from("<II", header, width_pos) == (4, 4304)
    struct.pack_into("<I", header, width_pos + 4, 4320)
    pos = header.index(struct.pack("<Q", 12) + b"mm.down.bias")
    count = struct.unpack_from("<Q", header, 8)[0]
    dest = 0
    plan = []
    modified = 0
    for _ in range(count):
        length = struct.unpack_from("<Q", header, pos)[0]
        pos += 8
        name = header[pos : pos + length].decode()
        pos += length
        rank = struct.unpack_from("<I", header, pos)[0]
        pos += 4
        shape = list(struct.unpack_from("<" + "Q" * rank, header, pos))
        dtype, source = struct.unpack_from("<IQ", header, pos + rank * 8)
        block, size = {0: (1, 4), 1: (1, 2), 8: (32, 34)}[dtype]
        assert shape[0] % block == 0
        total = math.prod(shape) // block * size
        rows, row_bytes, extra = 1, total, 0
        if 4304 in shape:
            assert name.startswith("v.blk.") and ".ffn_" in name
            modified += 1
            if shape == [4304, 1152]:
                assert dtype == 1
                rows, row_bytes, extra = 1152, 4304 * 2, 32
            shape[shape.index(4304)] = 4320
            struct.pack_into("<" + "Q" * rank, header, pos, *shape)
        struct.pack_into("<Q", header, pos + rank * 8 + 4, dest)
        length = math.prod(shape) // block * size
        tail = length - rows * (row_bytes + extra)
        assert tail >= 0
        plan.append((source, dest, rows, row_bytes, extra, tail))
        dest += (length + 31) // 32 * 32
        pos += rank * 8 + 12
    assert modified == 27 * 3
    start = (pos + 31) // 32 * 32
    return header[:start], [
        (a + start, b + start, r, w, p, tail) for a, b, r, w, p, tail in plan
    ]


def shell(cmd):
    run(["adb", "shell", "cd " + DEVICE + " && " + cmd])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--down-type", choices=("q8", "q4", "both"), default="both")
    args = parser.parse_args()
    digest = subprocess.check_output(
        ["adb", "shell", "sha256sum", DEVICE + "/" + SOURCE], text=True
    ).split()[0]
    if digest != DIGEST:
        raise SystemExit("Expected the stock b12818 research projector")
    raw = subprocess.check_output(
        ["adb", "exec-out", "head", "-c", "65536", DEVICE + "/" + SOURCE]
    )
    header, plan = layout(bytearray(raw))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        helper = root / "pad-rows"
        run(
            [
                "zig",
                "cc",
                "-target",
                "aarch64-linux-musl",
                "-static",
                "-O2",
                str(Path(__file__).with_name("pad-rows.c")),
                "-o",
                helper,
            ]
        )
        (root / "header").write_bytes(header)
        (root / "plan").write_text(
            "".join("%d %d %d %d %d %d\n" % entry for entry in plan)
        )
        shell("mkdir pad-work")
        try:
            for file in [helper, root / "header", root / "plan"]:
                run(["adb", "push", file, DEVICE + "/pad-work/" + file.name])
            shell(
                "chmod 700 pad-work/pad-rows && pad-work/pad-rows "
                + SOURCE
                + " pad-work/header pad-work/plan && mv pad-work/header vision-padded-f16.gguf"
            )
            types = ("q8", "q4") if args.down_type == "both" else (args.down_type,)
            for precision in types:
                override = (
                    '--tensor-type "v.blk.*ffn_down.weight=q4_0" '
                    if precision == "q4"
                    else ""
                )
                shell(
                    "cd llama-b12818 && LD_LIBRARY_PATH=. ./llama-quantize --max-buffer-size 32 "
                    + override
                    + "--tensor-type position_embd=f32 ../vision-padded-f16.gguf "
                    + f"../pad-work/{precision}.gguf Q8_0 2 && mv ../pad-work/{precision}.gguf ../vision-padded-{precision}.gguf"
                )
        finally:
            shell("rm -rf pad-work")


if __name__ == "__main__":
    main()
