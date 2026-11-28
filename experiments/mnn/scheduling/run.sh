#!/system/bin/sh
# Use the rebuilt frontend in this process only. Compare two calibration controls.
set -eu
cd /data/local/tmp/poker-mnn
export LD_LIBRARY_PATH=./rate-lib:./lib
for spec in '2 50' '4 50' '4 33' '4 100' '8 100' '8 33' '8 50' '4 50'; do
    set -- $spec
    echo "workers $1 rate $2"
    ./cpu-caption "model/bench-cpu-$1-280-rate$2.json" "$PWD/rocket.png"
done
for spec in '8 50' '8 100' '2 50'; do
    set -- $spec
    echo "native workers $1 rate $2"
    ./cpu-caption "model/bench-cpu-$1-native-rate$2.json" "$PWD/rocket.png"
done
