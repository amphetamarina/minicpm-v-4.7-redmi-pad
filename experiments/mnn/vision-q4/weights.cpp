// Convert the original BF16 matrix rows on Android, preserving the publisher's group sizes.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>

static void copyBytes(std::istream& in, std::ostream& out, int64_t bytes) {
    char buffer[65536];
    if (bytes < 0) throw std::runtime_error("overlapping weights");
    while (bytes > 0) {
        auto n = std::min<int64_t>(bytes, sizeof(buffer));
        in.read(buffer, n);
        out.write(buffer, n);
        bytes -= n;
    }
}

int main(int argc, char** argv) {
    if (argc != 5) return 2;
    std::ifstream old(argv[1], std::ios::binary), source(argv[2], std::ios::binary), plan(argv[3]);
    std::ofstream out(argv[4], std::ios::binary);
    old.exceptions(std::ios::failbit | std::ios::badbit);
    source.exceptions(std::ios::failbit | std::ios::badbit);
    out.exceptions(std::ios::failbit | std::ios::badbit);
    old.seekg(0, std::ios::end);
    const auto oldSize = old.tellg();
    old.seekg(0);
    int64_t start, offset;
    int rows, cols, groups, header, count = 0;
    while (plan >> start >> rows >> cols >> groups >> header >> offset) {
        if (rows <= 0 || cols <= 0 || rows > 65535 || cols > 65535 || groups % rows ||
            groups < rows || cols % (groups / rows)) throw std::runtime_error("invalid plan");
        const int width = cols / (groups / rows);
        if (width % 2) throw std::runtime_error("odd group width");
        copyBytes(old, out, start - old.tellg());
        if (header != 262 && header != 266) throw std::runtime_error("unknown matrix header");
        copyBytes(old, out, header - 257);
        out.put(16);
        old.seekg(start + header + int64_t(rows) * cols + groups * 8LL);
        source.seekg(offset);
        for (int i = -8; i < 8; ++i) out.put(static_cast<char>(i));
        std::vector<uint16_t> raw(cols);
        std::vector<float> values(cols), scales;
        std::vector<uint8_t> packed(cols / 2);
        scales.reserve(groups * 2);
        for (int row = 0; row < rows; ++row) {
            source.read(reinterpret_cast<char*>(raw.data()), cols * 2);
            for (int i = 0; i < cols; ++i) {
                uint32_t bits = uint32_t(raw[i]) << 16;
                std::memcpy(&values[i], &bits, sizeof(float));
            }
            for (int i = 0; i < cols; i += width) {
                auto bounds = std::minmax_element(values.begin() + i, values.begin() + i + width);
                const float lo = *bounds.first, step = (*bounds.second - lo) / 15.0f;
                const float inverse = step > 0 ? 1.0f / step : 0.0f;
                scales.push_back(lo);
                scales.push_back(step);
                auto code = [&](float x) {
                    return std::clamp(int((x - lo) * inverse + 0.5f), 0, 15);
                };
                for (int j = i; j < i + width; j += 2)
                    packed[j / 2] = uint8_t((code(values[j]) << 4) | code(values[j + 1]));
            }
            out.write(reinterpret_cast<const char*>(packed.data()), packed.size());
        }
        out.write(reinterpret_cast<const char*>(scales.data()), scales.size() * sizeof(float));
        copyBytes(old, out, rows * 4LL);
        ++count;
    }
    if (count != 171 || !plan.eof()) throw std::runtime_error("incomplete plan");
    copyBytes(old, out, oldSize - old.tellg());
    out.close();
}
