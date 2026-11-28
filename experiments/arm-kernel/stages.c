// Time b12818 public boundaries without synchronizing individual graph nodes.
#include "ggml.h"
#include <dlfcn.h>
#include <string.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static long long timestamp(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000000000LL + t.tv_nsec;
}

static void *symbol(const char *name) {
    void *fn = dlsym(RTLD_NEXT, name);
    if (!fn) abort();
    return fn;
}

int mtmd_tokenize_from_parts(const void *ctx, void *out, const void *const *parts,
                             size_t n, bool add_special) {
    typedef int (*tokenizer)(const void *, void *, const void *const *, size_t, bool);
    tokenizer run = (tokenizer)symbol("mtmd_tokenize_from_parts");
    long long start = timestamp();
    int result = run(ctx, out, parts, n, add_special);
    dprintf(2, "STAGE\tprepare_parts\t%lld\n", timestamp() - start);
    return result;
}

int mtmd_batch_encode(void *batch) {
    typedef int (*encoder)(void *);
    encoder run = (encoder)symbol("mtmd_batch_encode");
    long long start = timestamp();
    int result = run(batch);
    dprintf(2, "STAGE\tencode_batch\t%lld\n", timestamp() - start);
    return result;
}

int ggml_backend_sched_graph_compute(void *scheduler, void *graph) {
    typedef int (*compute)(void *, void *);
    compute run = (compute)symbol("ggml_backend_sched_graph_compute");
    for (int i = 0; i < ggml_graph_n_nodes(graph); ++i) {
        const struct ggml_tensor *t = ggml_graph_node(graph, i);
        if (!strcmp(t->name, "ffn_down-0") || !strcmp(t->name, "ffn_down-7"))
            dprintf(2, "STAGE\t%s_positions\t%ld\n", t->name, (long)t->ne[1]);
    }
    long long start = timestamp();
    int result = run(scheduler, graph);
    dprintf(2, "STAGE\tsync_graph\t%lld\n", timestamp() - start);
    return result;
}
