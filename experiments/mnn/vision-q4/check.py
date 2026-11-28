"""Check first and last W4 groups in three representative layers against the BF16 source."""

import argparse
from pathlib import Path
import struct
import subprocess


def read_device(path, start, size):
    return subprocess.check_output(
        [
            "adb",
            "exec-out",
            "dd",
            "if=" + path,
            "bs=1",
            f"skip={start}",
            f"count={size}",
            "status=none",
        ]
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("device_weights")
    args = parser.parse_args()
    saved = 0
    print("matrix\tgroup\tvalues\tmax_abs_error\thalf_step")
    with (args.directory / "vision.bf16").open("rb") as bf16:
        for matrix, line in enumerate(
            (args.directory / "plan").read_text().splitlines()
        ):
            old, rows, cols, groups, header, source = map(int, line.split())
            count = rows * cols
            packed = old - saved + header - 240
            saved += count // 2 + 240
            if matrix not in (0, 46, 170):
                continue
            width = count // groups
            for group in (0, groups - 1):
                data = read_device(
                    args.device_weights, packed + group * width // 2, width // 2
                )
                alpha = read_device(
                    args.device_weights, packed + count // 2 + 8 * group, 8
                )
                lo, step = struct.unpack("<ff", alpha)
                bf16.seek(source + 2 * width * group)
                raw = bf16.read(2 * width)
                values = [
                    struct.unpack("<f", b"\0\0" + raw[i : i + 2])[0]
                    for i in range(0, len(raw), 2)
                ]
                codes = [code for byte in data for code in (byte >> 4, byte & 15)]
                if len(codes) != width:
                    raise ValueError("short device read")
                error = max(
                    abs(lo + code * step - value) for value, code in zip(values, codes)
                )
                print(matrix, group, width, f"{error:.8f}", f"{step / 2:.8f}", sep="\t")
                if error > step / 2 + 1e-6:
                    raise ValueError("dequantized value outside quantization interval")


if __name__ == "__main__":
    main()
