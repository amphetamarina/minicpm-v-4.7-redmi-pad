// Adapt the publisher's graph metadata while retaining non-convolution weights.
#include "MNN_generated.h"
#include <algorithm>
#include <fstream>
#include <iostream>
#include <iterator>
#include <memory>
#include <stdexcept>
#include <vector>

struct Segment {
    std::vector<int64_t>* external;
    MNN::Convolution2DT* convolution;
};

int main(int argc, char** argv) {
    if (argc != 3) return 2;
    std::ifstream input(argv[1], std::ios::binary);
    std::string bytes{std::istreambuf_iterator<char>(input), {}};
    flatbuffers::Verifier verifier(reinterpret_cast<const uint8_t*>(bytes.data()), bytes.size());
    if (!MNN::VerifyNetBuffer(verifier)) return 1;
    std::unique_ptr<MNN::NetT> net(MNN::GetNet(bytes.data())->UnPack());
    if (!net->subgraphs.empty()) throw std::runtime_error("unexpected nested graph");
    std::vector<Segment> segments;
    for (auto& op : net->oplists) {
        auto& value = op->main;
        auto* conv = value.AsConvolution2D();
        auto add = [&](auto* table) {
            if (table && !table->external.empty()) segments.push_back({&table->external, conv});
        };
        add(conv);
        add(value.AsBlob());
        add(value.AsLayerNorm());
        add(value.AsScale());
        add(value.AsGroupNorm());
        add(value.AsConvolution3D());
    }
    std::sort(segments.begin(), segments.end(), [](const Segment& a, const Segment& b) {
        return a.external->front() < b.external->front();
    });
    int64_t saved = 0;
    for (auto segment : segments) {
        auto& ext = *segment.external;
        int64_t old = ext.at(0);
        ext[0] -= saved;
        if (!segment.convolution) continue;
        auto& conv = *segment.convolution;
        auto& q = *conv.quanParameter;
        auto& c = *conv.common;
        int64_t rows = c.outputCount, cols = c.inputCount * c.kernelX * c.kernelY;
        const int header = q.shapeInt32 ? 266 : 262;
        if (q.type != 1 || q.aMin != -128 || q.aMaxOrBits != 8 || q.scaleStorage != 0 ||
            ext.size() != 5 || ext[1] != rows * cols + header || ext[2] != 8LL * q.readType ||
            ext[3] != rows * 4 || ext[4] != 0 || cols % 2) throw std::runtime_error("unexpected encoding");
        std::cout << old << ' ' << rows << ' ' << cols << ' ' << q.readType << ' ' << header << '\n';
        int64_t packed = (header - 240) + rows * cols / 2;
        saved += ext[1] - packed;
        ext[1] = packed;
        q.aMin = -8;
        q.aMaxOrBits = 4;
    }
    flatbuffers::FlatBufferBuilder builder;
    MNN::FinishNetBuffer(builder, MNN::Net::Pack(builder, net.get()));
    std::ofstream out(argv[2], std::ios::binary);
    out.write(reinterpret_cast<const char*>(builder.GetBufferPointer()), builder.GetSize());
    return !out;
}
