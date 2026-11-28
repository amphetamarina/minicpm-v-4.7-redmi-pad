"""Compare every float in an instrumented native-448 visual output tensor."""

import argparse
from array import array
import hashlib
import math
from pathlib import Path
import sys

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("reference", type=Path)
p.add_argument("others", type=Path, nargs="+")
args = p.parse_args()


def read(path):
    raw = path.read_bytes()
    v = array("f")
    v.frombytes(raw)
    if sys.byteorder != "little":
        v.byteswap()
    if not v or not all(map(math.isfinite, v)):
        raise ValueError(f"empty or nonfinite tensor in {path}")
    return v, hashlib.sha256(raw).hexdigest()


ref, h = read(args.reference)
print("variant\tvalues\tidentical_values\tmax_abs\trms_difference\tcosine\tsha256")
for path in [args.reference, *args.others]:
    v, h = read(path)
    if len(v) != len(ref):
        raise ValueError(f"tensor size differs in {path}")
    pairs = list(zip(v, ref, strict=True))
    errors = [a - b for a, b in pairs]
    norm = math.sqrt(math.fsum(a * a for a in v) * math.fsum(b * b for b in ref))
    cosine = math.fsum(a * b for a, b in pairs) / norm
    print(
        path.stem,
        len(v),
        sum(x == 0 for x in errors),
        max(map(abs, errors)),
        math.sqrt(math.fsum(x * x for x in errors) / len(v)),
        f"{cosine:.8f}",
        h,
        sep="\t",
    )
