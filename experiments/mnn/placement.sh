#!/system/bin/sh
# Compare unpinned worker placement on two A76 and six A55 cores at overview 280.
set -eu
cd /data/local/tmp/poker-mnn
export LD_LIBRARY_PATH=./lib CAPTION_RUNS=2 CAPTION_STAGES=1
echo 'config cluster phase samples workers_above_1pct'
for config in 2-280 2-280-vision8 4-280 4-280-vision8 8-280; do
    simpleperf record --clockid monotonic -e cpu-clock:u -f 200 -o placement.perf \
        ./cpu-caption "model/bench-cpu-$config.json" "$PWD/rocket.png" >placement.tsv 2>placement.stats
    for phase in vision language; do
        awk -v phase="$phase" 'BEGIN {print "CLOCK monotonic"} $1 == "phase_ns" && $2 > 0 {
            print "GLOBAL_BEGIN", (phase == "vision" ? $3 : $4)
            print "GLOBAL_END", (phase == "vision" ? $4 : $5)
        }' placement.stats >placement.filter
        active=$(simpleperf report -i placement.perf --filter-file placement.filter --csv --sort tid |
            awk -F, '/%/ && $1 + 0 > 1 {n++} END {print n+0}')
        for cluster in 0-5 6-7; do
            count=$(simpleperf report -i placement.perf --cpu "$cluster" --filter-file placement.filter | awk '/^Samples:/ {print $2}')
            echo "$config $cluster $phase ${count:-0} $active"
        done
    done
done
