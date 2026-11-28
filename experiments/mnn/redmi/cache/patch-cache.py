"""Add an opt-in output-channel blocking experiment to an MNN 3.6.2 source tree."""

import argparse
from pathlib import Path


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("unexpected source revision: " + old[:64])
    return source.replace(old, new)


p = argparse.ArgumentParser(description=__doc__)
p.add_argument("source", type=Path)
p.add_argument("--prefetch", type=int, choices=(0, 128, 256, 512), default=0)
p.add_argument("--hint", choices=("pldl1keep", "pldl1strm", "pldl2keep"), default="pldl1keep")
p.add_argument("--next-activation", action="store_true", help="prefetch x11 + x22 in the active 12-position loop")
args = p.parse_args()
if args.next_activation and args.prefetch:
    p.error("choose one prefetch stream per experiment")
path = args.source / "source/backend/cpu/compute/ConvInt8TiledExecutor.cpp"
src = path.read_text()
marker = "    mSplitByOc = true;\n#ifdef MNN_USE_RVV"
src = replace_once(
    src,
    marker,
    """    mSplitByOc = true;
    // Eligible layers use the original eight-bit convolution packing and GEMM.
    // Positive values set a channel block width. -1 selects a whole worker range.
    static const int outputBlock = [] {
        const char* value = std::getenv("REDMI_OC_BLOCK");
        return value ? std::atoi(value) : 0;
    }();
    const bool preferChannelSplit = outputBlock != 0 && planeSize > 1 && weightBytes == 1.0f
        && !mMixedKernel && mCommon->kernelX() == 1 && mCommon->kernelY() == 1;
#ifdef MNN_USE_RVV""",
)
src = replace_once(
    src,
    "&&\n        !mMixedKernel) { // Thread split by output nhw.",
    "&&\n        !mMixedKernel && !preferChannelSplit) { // Thread split by output nhw.",
)
marker = "    auto ocSplitFunction = [&](int threads) { // Thread split by OC"
src = replace_once(
    src,
    marker,
    """    static const int outputBlock = [] {
        const char* value = std::getenv("REDMI_OC_BLOCK");
        return value ? std::atoi(value) : 0;
    }();
    auto ocSplitFunction = [&](int threads) { // Thread split by OC""",
)
old = """            } else {
                ocGemmRange((int)tId, mDivides[tId], mDivides[tId + 1], false);
            }
        }
        MNN_CONCURRENCY_END();"""
new = """            } else if (outputBlock > 0 && weightBytes == 1.f && plane > 1 && kxky == 1 && !mMixedKernel) {
                // Reuse each packed weight panel over every spatial tile before advancing.
                const int align = std::max(1, UNIT / PackUnit);
                const int block = std::max(align, (outputBlock / PackUnit / align) * align);
                const int end = std::min(mDivides[tId + 1], ocDiv4);
                for (int pos=mDivides[tId]; pos<end; pos+=block) {
                    ocGemmRange((int)tId, pos, std::min(end,pos+block), false);
                }
            } else {
                ocGemmRange((int)tId, mDivides[tId], mDivides[tId + 1], false);
            }
        }
        MNN_CONCURRENCY_END();"""
path.write_text(replace_once(src, old, new))
if args.prefetch or args.next_activation:
    address = "[x11, x22]" if args.next_activation else f"[x12, #{args.prefetch}]"
    asm = (
        args.source
        / "source/backend/arm82/asm/arm64/low_memory/MNNGemmInt8AddBiasScale_ARMV82_Unit_FP16.S"
    )
    marker = "    L8LoopSz_TILE_12:\n"
    asm.write_text(
        replace_once(
            asm.read_text(),
            marker,
            marker + f"        prfm {args.hint}, {address}\n",
        )
    )
