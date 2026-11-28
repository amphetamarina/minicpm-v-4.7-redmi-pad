#!/system/bin/sh
# Each image gets the same question and a fresh session. Rotate configuration order by scene.
set -eu
cd /data/local/tmp/poker-mnn
export LD_LIBRARY_PATH=./lib CAPTION_RUNS=0
n=0
for image in rocket camera hopper page astronaut galaxies coffee motorcycle; do
    case $((n%3)) in
        0) sizes="native 336 280";;
        1) sizes="336 280 native";;
        2) sizes="280 native 336";;
    esac
    for size in $sizes; do
        config=model/bench-cpu-2-$size-high-power.json
        if [ "$#" = 1 ]; then config=model/bench-cpu-2-$size-high-power-$1.json; fi
        echo "scene $image $size"
        taskset c0 ./cpu-caption "$config" "$PWD/scenes/$image.png"
    done
    n=$((n+1))
done
