// Opt-in b12818 slice planner for MiniCPM-V. Keep the complete scene.
#include "mtmd-image.h"
#include <cstdlib>

mtmd_image_preprocessor_llava_uhd::slice_instructions
mtmd_image_preprocessor_minicpmv::get_slice_instructions(
        const mtmd_image_size &original) const {
    const char *setting = std::getenv("MINICPM_OVERVIEW_SIZE");
    int size = setting ? std::atoi(setting) : 0;
    if (size != 112 && size != 168 && size != 224 && size != 252 && size != 280 && size != 336) std::abort();
    slice_instructions plan{};
    plan.grid_size = {0, 0};
    plan.refined_size = {0, 0};
    plan.overview_size = get_best_resize(original, size, get_slice_align(), true);
    return plan;
}
