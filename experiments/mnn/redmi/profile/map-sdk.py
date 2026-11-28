"""Map sampled SDK instructions to named functions in the unstripped same-tag Android build."""

import argparse
from bisect import bisect_right
from pathlib import Path
from elftools.elf.elffile import ELFFile


def code_range(elf):
    section = elf.get_section_by_name(".text")
    return section["sh_addr"], section.data()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("symbolized", type=Path)
    parser.add_argument("addresses", nargs="+", type=lambda value: int(value, 0))
    args = parser.parse_args()
    with args.sdk.open("rb") as stream:
        sdk_base, sdk_text = code_range(ELFFile(stream))
    with args.symbolized.open("rb") as stream:
        elf = ELFFile(stream)
        base, text = code_range(elf)
        symbols = sorted(
            (s["st_value"], s.name)
            for s in elf.get_section_by_name(".symtab").iter_symbols()
            if base <= s["st_value"] < base + len(text)
            and s.name
            and not s.name.startswith(("$", ".L"))
            and s["st_info"]["type"] in {"STT_FUNC", "STT_NOTYPE"}
        )
    starts = [s[0] for s in symbols]
    print("sdk_pc\tmatching_bytes\tsource_pc\tnearest_named_symbol")
    for pc in args.addresses:
        offset = pc - sdk_base
        if not 0 <= offset < len(sdk_text):
            raise ValueError(f"invalid PC {pc:#x}")
        for radius in (128, 64, 32, 24, 16, 12, 8):
            window = sdk_text[offset - radius : offset + radius]
            found = text.find(window)
            if found < 0 or text.find(window, found + 1) != -1:
                continue
            hit = base + found + radius
            first, name = symbols[bisect_right(starts, hit) - 1]
            print(f"{pc:#x}\t{2 * radius}\t{hit:#x}\t{name}+{hit - first:#x}")
            break
        else:
            print(f"{pc:#x}\t0\t-\tunresolved")


if __name__ == "__main__":
    main()
