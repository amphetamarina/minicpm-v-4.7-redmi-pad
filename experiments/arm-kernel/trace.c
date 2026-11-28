// Observe synchronous ggml graphs in the stock, single-slot profiling server.
#include "ggml.h"
#include <dlfcn.h>
#include <time.h>

typedef int (*compute_fn)(void *, void *);
typedef bool (*callback_fn)(struct ggml_tensor *, bool, void *);
typedef void (*set_fn)(void *, callback_fn, void *);
static long long now_ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000000000LL + t.tv_nsec;
}

static bool observe(struct ggml_tensor *t, bool ask, void *context) {
    if (ask) return true;
    long long *last = context;
    long long end = now_ns();
    struct ggml_tensor *w = t->src[0];
    struct ggml_tensor *v = t->src[1];
    dprintf(2, "NODE\t%s\t%s\t%s\t%ld\t%ld\t%ld\t%lld\n",
            ggml_op_name(t->op), t->name, w ? ggml_type_name(w->type) : "-",
            w ? (long)w->ne[0] : 0L, w ? (long)w->ne[1] : 0L,
            v ? (long)v->ne[1] : 0L, end - *last);
    *last = now_ns();
    return true;
}

int ggml_backend_sched_graph_compute(void *sched, void *graph) {
    void *lib = dlopen("libggml-base.so", RTLD_NOW);
    compute_fn run = (compute_fn)dlsym(lib, "ggml_backend_sched_graph_compute");
    set_fn install = (set_fn)dlsym(lib, "ggml_backend_sched_set_eval_callback");
    if (!lib || !run || !install) __builtin_trap();
    long long last = now_ns();
    install(sched, observe, &last);
    int status = run(sched, graph);
    install(sched, NULL, NULL);
    dlclose(lib);
    return status;
}
