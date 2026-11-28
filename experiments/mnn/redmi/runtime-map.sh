#!/system/bin/sh
# Read the libraries and permitted CPUs of an already running inference process.
set -eu
pid=$(pidof study-reader)
printf 'command\t'
tr '\000' ' ' < "/proc/$pid/cmdline" | sed 's/ $//'
awk '/\/lib(MNN|llm)[[:alnum:]_]*\.so$/ {print $NF}' "/proc/$pid/maps" | sort -u
for status in /proc/"$pid"/task/*/status; do
    awk '/^Pid:/ {tid=$2} /^Cpus_allowed_list:/ {print "tid\t" tid "\t" $2}' "$status"
done
