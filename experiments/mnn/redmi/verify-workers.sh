#!/system/bin/sh
# Run after the measured block. Each sample and each thread mask comes from Android.
set -eu
config=${1:?relative JSON for a pinned eight-worker configuration}
out=${2:?output prefix on the tablet}
export LD_LIBRARY_PATH=./"${REDMI_BACKEND:-phase2-lib}":./lib REDMI_PIN=1 REDMI_AFFINITY_LOG=1
export CAPTION_STAGES=1 CAPTION_RUNS=3
# Regenerate reports from an intact recording after an interrupted export.
case ${3:-record} in
reports)
    for ext in perf stats tsv affinity; do test -s "$out.$ext"; done
    ;;
record)
    simpleperf record --clockid monotonic -e cpu-cycles:u -f 300 -o "$out.perf" \
        ./cpu-caption "$config" "$PWD/rocket.png" > "$out.tsv" 2> "$out.stats" &
    record=$!
    while ! pid=$(pidof cpu-caption); do
        kill -0 "$record" 2>/dev/null || break
        sleep 0.2
    done
    sleep 3
    if [ -n "${pid:-}" ]; then
        for status in /proc/"$pid"/task/*/status; do
            awk '/^Pid:/ {tid=$2} /^Cpus_allowed_list:/ {print tid, $2}' "$status"
        done > "$out.affinity"
    fi
    wait "$record"
    ;;
*) exit 2 ;;
esac
# Divide the real timestamp window at the first emitted text byte for each request.
# The language prefill and first-token sampling both precede that byte.
for phase in vision prefill_to_text decode; do
    awk -v phase="$phase" 'BEGIN {print "CLOCK monotonic"}
        NR==FNR && $1 ~ /^[0-9]+$/ {first[$1]=$3;next}
        $1=="phase_ns" && $2>0 {
            if (!($2 in first) || first[$2] <= 0) exit 1
            text=$3+first[$2]*1e9
            if (!(($3 < $4) && ($4 < text) && (text < $5))) exit 1
            start=$3
            finish=$4
            if (phase=="prefill_to_text") {start=$4; finish=text}
            if (phase=="decode") {start=text; finish=$5}
            printf "GLOBAL_BEGIN %.0f\nGLOBAL_END %.0f\n", start, finish
        }' "$out.tsv" "$out.stats" > "$out.$phase.filter.part"
    test "$(wc -l < "$out.$phase.filter.part")" -eq 7
    mv "$out.$phase.filter.part" "$out.$phase.filter"
    for cluster in 0-5 6-7; do
        simpleperf report -i "$out.perf" --filter-file "$out.$phase.filter" --cpu "$cluster" --sort tid --csv \
            > "$out.$phase.$cluster.csv"
    done
done
