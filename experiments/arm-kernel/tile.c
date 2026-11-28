// Experimental preload for the b12818 armv8.2_2 backend, single model and
// device.
#include <arm_neon.h>
#include <dlfcn.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>

// Only the first two fields of ggml_compute_params are read here.
struct params {
  int ith, nth;
};
typedef bool (*gemm_fn)(const struct params *, int64_t, int64_t, int64_t,
                        const void *, int64_t, const void *, int64_t, void *,
                        int64_t, int, int, int);
static gemm_fn original;
static pthread_once_t initialized = PTHREAD_ONCE_INIT;

static void resolve_original(void) {
  void *lib =
      dlopen("libggml-cpu-android_armv8.2_2.so", RTLD_NOLOAD | RTLD_NOW);
  if (!lib || !(original = (gemm_fn)dlsym(lib, "llamafile_sgemm")))
    abort();
}

// Each weight vector participates in four dot products before the next load.
static void tile4(const uint16_t *weights, const float *inputs, float *out,
                  int64_t lda, int64_t ldb, int64_t ldc) {
  float32x4_t sum[4][4] = {0};
  for (int p = 0; p < 4304; p += 4) {
    float32x4_t x[4];
    for (int j = 0; j < 4; ++j)
      x[j] = vld1q_f32(inputs + j * ldb + p);
    for (int i = 0; i < 4; ++i) {
      float32x4_t w =
          vcvt_f32_f16(vreinterpret_f16_u16(vld1_u16(weights + i * lda + p)));
      for (int j = 0; j < 4; ++j)
        sum[i][j] = vfmaq_f32(sum[i][j], w, x[j]);
    }
  }
  for (int j = 0; j < 4; ++j)
    for (int i = 0; i < 4; ++i)
      out[j * ldc + i] = vaddvq_f32(sum[i][j]);
}

bool llamafile_sgemm(const struct params *threads, int64_t m, int64_t n,
                     int64_t k, const void *a, int64_t lda, const void *b,
                     int64_t ldb, void *c, int64_t ldc, int atype, int btype,
                     int ctype) {
  if (m != 1152 || (n != 512 && n != 128 && n != 560 && n != 140) || k != 4304 || atype != 1 ||
      btype != 0 || ctype != 0) {
    pthread_once(&initialized, resolve_original);
    return original(threads, m, n, k, a, lda, b, ldb, c, ldc, atype, btype,
                    ctype);
  }
  for (int col = threads->ith * 4; col < n; col += threads->nth * 4) {
    for (int row = 0; row < m; row += 4)
      tile4((const uint16_t *)a + row * lda, (const float *)b + col * ldb,
            (float *)c + col * ldc + row, lda, ldb, ldc);
  }
  return true;
}
