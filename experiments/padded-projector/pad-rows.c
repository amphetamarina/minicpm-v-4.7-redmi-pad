// Apply a layout plan prepared from the verified b12818 GGUF header.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned char buffer[65536];

static void transfer(FILE *in, FILE *out, long count) {
    while (count > 0) {
        size_t size = count > (long)sizeof(buffer) ? sizeof(buffer) : (size_t)count;
        if (fread(buffer, 1, size, in) != size || fwrite(buffer, 1, size, out) != size)
            exit(1);
        count -= size;
    }
}

int main(int argc, char **argv) {
    if (argc != 4) return 2;
    FILE *in = fopen(argv[1], "rb"), *out = fopen(argv[2], "r+b");
    FILE *plan = fopen(argv[3], "r");
    if (!in || !out || !plan) return 1;
    long source, dest, rows, bytes, padding, tail;
    static const unsigned char zero[65536] = {0};
    int fields;
    while ((fields = fscanf(plan, "%ld %ld %ld %ld %ld %ld", &source, &dest, &rows, &bytes, &padding, &tail)) == 6) {
        if (source < 0 || dest < 0 || rows < 1 || bytes < 1 || padding < 0 || padding > 32 || tail < 0 ||
            fseek(in, source, SEEK_SET) || fseek(out, dest, SEEK_SET)) return 1;
        for (long row = 0; row < rows; ++row) {
            transfer(in, out, bytes);
            if (fwrite(zero, 1, padding, out) != (size_t)padding) return 1;
        }
        while (tail > 0) {
            size_t count = tail > (long)sizeof(zero) ? sizeof(zero) : (size_t)tail;
            if (fwrite(zero, 1, count, out) != count) return 1;
            tail -= (long)count;
        }
    }
    return fields != EOF || ferror(plan) || fclose(out) != 0;
}
