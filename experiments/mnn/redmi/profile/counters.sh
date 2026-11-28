#!/system/bin/sh
# Record native requests using CPU-only hardware counters; run inside poker-mnn.
set -eu
config=${1:?config path}
out=${2:?profile name}
libs=${REDMI_BACKEND:-phase2-lib}
mask=${REDMI_CPUSET:-c0}
export LD_LIBRARY_PATH=./"$libs":./lib CAPTION_STAGES=1 CAPTION_RUNS=3
simpleperf record --clockid monotonic -e cpu-cycles:u,instructions:u,raw-ll-cache-miss-rd:u,raw-stall-backend:u \
    -f 250 -o "$out.perf" taskset "$mask" ./cpu-caption "$config" "$PWD/rocket.png" > "$out.tsv" 2> "$out.stats"
awk 'BEGIN {print "CLOCK monotonic"} $1=="phase_ns" && $2>0 {
    print "GLOBAL_BEGIN", $3
    print "GLOBAL_END", $4
}' "$out.stats" > "$out.filter"
test "$(wc -l < "$out.filter")" -eq 7
simpleperf report -i "$out.perf" --filter-file "$out.filter" --sort dso,vaddr_in_file --csv --raw-period --percent-limit 0 > "$out.pc.csv"
simpleperf report -i "$out.perf" --filter-file "$out.filter" --sort dso,symbol --symfs "$PWD/debug-symbols" --percent-limit 0.25 > "$out.symbols"
