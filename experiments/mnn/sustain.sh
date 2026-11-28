#!/system/bin/sh
# Run inside the on-device MNN directory. Sample while this caption process lives.
set -eu
config=${1:?config file}
image=${2:?image file}
output=${3:?output prefix}
export LD_LIBRARY_PATH=./lib
CAPTION_RUNS=10 taskset c0 ./cpu-caption "$config" "$image" >"$output.tsv" 2>"$output.stats" &
pid=$!
echo 'uptime_s little_khz big_khz battery_pct battery_deci_c thermal_status rss_kib' >"$output.telemetry"
while kill -0 "$pid" 2>/dev/null; do
    read -r elapsed rest </proc/uptime
    little=$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq)
    big=$(cat /sys/devices/system/cpu/cpufreq/policy6/scaling_cur_freq)
    battery=$(dumpsys battery | awk '/^  level:/ {charge=$2} /^  temperature:/ {print charge, $2}')
    thermal=$(dumpsys thermalservice | awk '/^Thermal Status:/ {print $NF; exit}')
    rss=$(awk '/VmRSS:/ {print $2}' /proc/"$pid"/status 2>/dev/null) || break
    echo "$elapsed $little $big $battery $thermal $rss" >>"$output.telemetry"
    sleep 1
done
wait "$pid"
