// Sample both CPU policies against the same monotonic clock as the Android runner.
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>

static long frequency(int fd) {
    char value[32];
    ssize_t count = pread(fd, value, sizeof(value) - 1, 0);
    if (count <= 0) return -1;
    value[count] = 0;
    return strtol(value, NULL, 10);
}

int main(void) {
    const char *root = "/sys/devices/system/cpu/cpufreq";
    char path[128];
    snprintf(path, sizeof(path), "%s/policy0/scaling_cur_freq", root);
    int little = open(path, O_RDONLY);
    snprintf(path, sizeof(path), "%s/policy6/scaling_cur_freq", root);
    int big = open(path, O_RDONLY);
    if (little < 0 || big < 0) return 1;
    setvbuf(stdout, NULL, _IOLBF, 0);
    puts("monotonic_ns little_khz big_khz");
    for (;;) {
        struct timespec now;
        if (clock_gettime(CLOCK_MONOTONIC, &now)) return 1;
        printf("%lld %ld %ld\n", 1000000000LL * now.tv_sec + now.tv_nsec,
               frequency(little), frequency(big));
        struct timespec interval = {0, 250000000};
        nanosleep(&interval, NULL);
    }
}
