// Diagnostic build only. Replay a 4x4 tile from each observed matrix shape.
#define llamafile_sgemm tiled_sgemm
#include "tile.c"
#undef llamafile_sgemm
#include <stdio.h>
#include <time.h>

typedef void (*dot_fn)(int, float *, size_t, const uint16_t *, size_t,
                       const float *, size_t, int);

static long long stamp(void) {
  struct timespec t;
  clock_gettime(CLOCK_MONOTONIC, &t);
  return t.tv_sec * 1000000000LL + t.tv_nsec;
}

bool llamafile_sgemm(const struct params *p, int64_t m, int64_t n, int64_t k,
                     const void *a, int64_t lda, const void *b, int64_t ldb,
                     void *c, int64_t ldc, int atype, int btype, int ctype) {
  static bool seen[2];
  if (p->ith == 0 && k == 4304 && m == 1152 && (n == 128 || n == 512) &&
      atype == 1 && btype == 0 && ctype == 0 && !seen[n == 512]) {
    seen[n == 512] = true;
    void *lib = dlopen("libggml-cpu-android_armv8.2_2.so", RTLD_NOW);
    dot_fn dot = (dot_fn)dlsym(lib, "ggml_vec_dot_f16_f32");
    if (!dot)
      abort();
    const uint16_t *w = a;
    const float *v = b;
    float stock[16], trial[16];
    // Use matching operands spanning the matrix. Timings are diagnostic.
    for (int group = 0; group < 8; ++group) {
      int row = group * (m / 8), col = group * (n / 8);
      const uint16_t *wr = w + row * lda;
      const float *vc = v + col * ldb;
      long long t0 = stamp();
      for (int j = 0; j < 4; ++j)
        for (int i = 0; i < 4; ++i)
          dot(k, &stock[j * 4 + i], 0, wr + i * lda, 0, vc + j * ldb, 0, 1);
      long long t1 = stamp();
      tile4(wr, vc, trial, lda, ldb, 4);
      long long t2 = stamp();
      for (int i = 0; i < 16; ++i)
        dprintf(2, "CHECK\t%ld\t%d\t%d\t%.9g\t%.9g\t%lld\t%lld\n", (long)n,
                group, i, stock[i], trial[i], t1 - t0, t2 - t1);
    }
  }
  return tiled_sgemm(p, m, n, k, a, lda, b, ldb, c, ldc, atype, btype, ctype);
}
