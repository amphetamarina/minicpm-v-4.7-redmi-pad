"""Install two experimental SDOT kernels in a fresh Phase 2 Android source tree."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
here = Path(__file__).parent
symbol = "MNNGemmInt8AddBiasScale_ARMV82_Unit_FP16"
folder = root / "source/backend/arm82/asm/arm64/low_memory"
original = (folder / (symbol + ".S")).read_text()
start = original.index("    L8LoopSz_TILE_12:")
end = original.index("    L8LoopSzEnd_TILE_12:", start)
for core in ("a76", "a55"):
    body = (here / (core + ".S.inc")).read_text()
    remainder = start if core == "a76" else end
    code = original[:start] + body + original[remainder:]
    (folder / ("Redmi_" + core + ".S")).write_text(code.replace(symbol, "Redmi_" + core))

path = root / "source/backend/cpu/compute/Int8FunctionsOpt.cpp"
source = path.read_text()
begin = source.index("void " + symbol + "(")
finish = source.index(";", begin) + 1
declaration = source[begin:finish]
marker = "gCoreFunc->MNNGemmInt8AddBiasScale_Unit_FP16 = " + symbol + ";"
if source.count(marker) != 1 or "redmiClusterKernel" in source:
    raise ValueError("expected fresh MNN 3.6.2 CPU source")
args = "dst, src, weight, src_depth_quad, dst_step, dst_depth_quad, post, realDstCount"
wrapper = declaration.replace(symbol, "redmiClusterKernel").replace("void ", "static void ", 1)[:-1]
dispatch = wrapper + """ {
    static const int mode = std::atoi(std::getenv("REDMI_ASM_MODE"));
    auto kernel = MNNGemmInt8AddBiasScale_ARMV82_Unit_FP16;
    if (realDstCount >= 12 && src_depth_quad > 0) {
        const int cpu = sched_getcpu();
        if (cpu == 6 || cpu == 7) kernel = Redmi_a76;
        else if (mode == 2 && cpu >= 0 && cpu < 6) kernel = Redmi_a55;
    }
    kernel(""" + args + """);
}"""
source = source[:finish] + "\n" + "\n".join(declaration.replace(symbol, "Redmi_" + core) for core in ("a76", "a55")) + "\n" + dispatch + source[finish:]
source = source.replace("#include <math.h>", "#include <math.h>\n#include <sched.h>\n#include <cstdlib>")
source = source.replace(marker, marker + """
        if (const char* value = std::getenv("REDMI_ASM_MODE")) {
            if (std::atoi(value) == 1 || std::atoi(value) == 2)
                gCoreFunc->MNNGemmInt8AddBiasScale_Unit_FP16 = redmiClusterKernel;
        }""")
path.write_text(source)
