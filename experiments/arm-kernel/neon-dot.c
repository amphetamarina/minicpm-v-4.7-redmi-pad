// ggml b12818 single-row F16 x F32 dot product, Android arm64.
#include <arm_neon.h>
#include <stddef.h>
#include <stdint.h>

void ggml_vec_dot_f16_f32(int n, float *out, size_t bs, const uint16_t *x,
                          size_t bx, const float *y, size_t by, int nrc) {
    (void)bs;
    (void)bx;
    (void)by;
    if (nrc != 1) __builtin_trap(); // Same contract as the upstream kernel.
    float32x4_t a = vdupq_n_f32(0), b = a, c = a, d = a;
    int i = 0;
    for (; i + 16 <= n; i += 16) {
        float16x8_t lo = vreinterpretq_f16_u16(vld1q_u16(x + i));
        float16x8_t hi = vreinterpretq_f16_u16(vld1q_u16(x + i + 8));
        a = vfmaq_f32(a, vcvt_f32_f16(vget_low_f16(lo)), vld1q_f32(y + i));
        b = vfmaq_f32(b, vcvt_high_f32_f16(lo), vld1q_f32(y + i + 4));
        c = vfmaq_f32(c, vcvt_f32_f16(vget_low_f16(hi)), vld1q_f32(y + i + 8));
        d = vfmaq_f32(d, vcvt_high_f32_f16(hi), vld1q_f32(y + i + 12));
    }
    float sum = vaddvq_f32(vaddq_f32(vaddq_f32(a, b), vaddq_f32(c, d)));
    for (; i < n; ++i) {
        __fp16 value;
        __builtin_memcpy(&value, x + i, sizeof(value));
        sum += (float)value * y[i];
    }
    *out = sum;
}
