#!/system/bin/sh
# Run from the MNN directory. Keep model loading and warmup outside each phase report.
set -eu
config=${1:?config file}
output=${2:?output prefix}
export LD_LIBRARY_PATH=./lib CAPTION_STAGES=1 CAPTION_RUNS=3
simpleperf record --clockid monotonic -e cpu-cycles:u,instructions:u,raw-ll-cache-miss-rd:u,raw-stall-backend:u -f 250 -o "$output.perf" \
    taskset c0 ./cpu-caption "$config" "$PWD/rocket.png" >"$output.tsv" 2>"$output.stats"
for phase in vision language; do
    awk -v phase="$phase" 'BEGIN {print "CLOCK monotonic"} $1 == "phase_ns" && $2 > 0 {
        print "GLOBAL_BEGIN", (phase == "vision" ? $3 : $4)
        print "GLOBAL_END", (phase == "vision" ? $4 : $5)
    }' "$output.stats" >"$output.filter"
    simpleperf report -i "$output.perf" --filter-file "$output.filter" --sort dso,symbol --percent-limit 1 >"$output-$phase.txt"
done
