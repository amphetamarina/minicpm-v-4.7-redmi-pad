"""Find upstream assembly that matches instruction windows around sampled SDK addresses."""

import argparse
from pathlib import Path
import struct


def file_offset(library, pc):
    (headers,) = struct.unpack_from("<Q", library, 32)
    size, count = struct.unpack_from("<HH", library, 54)
    for i in range(count):
        kind, flags, offset, address, _, length = struct.unpack_from(
            "<IIQQQQ", library, headers + i * size
        )
        if kind == 1 and flags & 1 and address <= pc < address + length:
            return offset + pc - address
    raise ValueError(f"address outside executable segments: {pc:#x}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path)
    parser.add_argument("objects", nargs="+", type=Path)
    args = parser.parse_args()
    sdk = args.library.read_bytes()
    objects = {path.name: path.read_bytes() for path in args.objects}
    print("pc\tmatching_bytes\tobject")
    for pc in (0x24C850, 0x24904C, 0x24E93C, 0x24DD30):
        offset = file_offset(sdk, pc)
        matches = []
        for name, blob in objects.items():
            for half in range(8, 2049, 4):
                if sdk[offset - half : offset + half] not in blob:
                    break
                size = 2 * half
            if sdk[offset - 8 : offset + 8] in blob:
                matches.append((size, name))
        for size, name in sorted(matches, reverse=True):
            print(f"{pc:#x}\t{size}\t{name}")


if __name__ == "__main__":
    main()
