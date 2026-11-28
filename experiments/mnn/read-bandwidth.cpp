// Logical read bandwidth of two pinned workers, on a footprint larger than the caches.
#include <arm_neon.h>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <thread>
#include <vector>

static uint64_t readSum(const uint32_t* data, size_t count) {
    uint32x4_t a{}, b{}, c{}, d{};
    for (size_t i = 0; i < count; i += 16) {
        a = vaddq_u32(a, vld1q_u32(data + i));
        b = vaddq_u32(b, vld1q_u32(data + i + 4));
        c = vaddq_u32(c, vld1q_u32(data + i + 8));
        d = vaddq_u32(d, vld1q_u32(data + i + 12));
    }
    return vaddlvq_u32(vaddq_u32(vaddq_u32(a,b), vaddq_u32(c,d)));
}
int main() {
    const size_t count = 32 * 1024 * 1024;
    std::vector<uint32_t> values(count);
    for (size_t i = 0; i < count; ++i) values[i] = uint32_t(i);
    uint64_t check = 0;
    for (int pass = 0; pass < 6; ++pass) {
        uint64_t left = 0;
        auto start = std::chrono::steady_clock::now();
        std::thread worker([&] {left = readSum(values.data(), count / 2);});
        auto right = readSum(values.data() + count / 2, count / 2);
        worker.join();
        auto seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
        check += left + right;
        std::cout << pass << '\t' << (count * sizeof(uint32_t) / seconds / 1e9) << '\t' << check << '\n';
    }
}
