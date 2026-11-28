// Fuse 28 sibling Q/K/V projections in the published eight-bit MiniCPM vision
// graph. Run on Android with two different basenames. The original graph and
// weights stay intact.
#include "MNN_generated.h"
#include <array>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <iterator>
#include <map>
#include <memory>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>

using Op = MNN::OpT;
using Ext = std::vector<int64_t>;
static void require(bool condition, const char *message) {
  if (!condition)
    throw std::runtime_error(message);
}
static std::vector<char> read(std::istream &in, int64_t pos, size_t count) {
  std::vector<char> data(count);
  in.seekg(pos);
  in.read(data.data(), static_cast<std::streamsize>(count));
  return data;
}
static void copy(std::istream &in, std::ostream &out, int64_t pos,
                 int64_t count) {
  in.seekg(pos);
  std::array<char, 65536> buffer;
  while (count > 0) {
    const auto n = std::min<int64_t>(count, buffer.size());
    in.read(buffer.data(), n);
    out.write(buffer.data(), n);
    count -= n;
  }
}
static int64_t segmentEnd(const Ext &e) {
  int64_t total = 0;
  for (auto part : e)
    total += part;
  return total;
}
static void convert(const std::string &input, const std::string &target) {
  require(input != target && !std::ifstream(target) &&
              !std::ifstream(target + ".weight"),
          "choose a new output basename");
  std::ifstream fg(input, std::ios::binary),
      weights(input + ".weight", std::ios::binary);
  std::string data{std::istreambuf_iterator<char>(fg), {}};
  flatbuffers::Verifier verifier(reinterpret_cast<const uint8_t *>(data.data()),
                                 data.size());
  require(MNN::VerifyNetBuffer(verifier), "invalid source graph");
  auto net = std::unique_ptr<MNN::NetT>(MNN::GetNet(data.data())->UnPack());
  std::map<std::string, Op *> byName;
  for (const auto &op : net->oplists)
    byName.emplace(op->name, op.get());
  std::set<Op *> removed;
  std::map<Op *, std::unique_ptr<Op>> splits;
  std::ofstream output(target + ".weight.part", std::ios::binary);
  weights.exceptions(std::ios::badbit | std::ios::failbit);
  output.exceptions(std::ios::badbit | std::ios::failbit);
  weights.seekg(0, std::ios::end);
  copy(weights, output, 0, weights.tellg());
  for (int layer = 0; layer < 28; ++layer) {
    const std::string suffix = (layer ? "_" + std::to_string(layer) : "") +
                               "/Add_output_0__matmul_converted";
    std::array<Op *, 3> parts{byName.at("/q_proj" + suffix),
                              byName.at("/k_proj" + suffix),
                              byName.at("/v_proj" + suffix)};
    std::array<Ext, 3> ex;
    std::vector<int> outputs;
    std::vector<char> header;
    for (int i = 0; i < 3; ++i) {
      Op *op = parts[i];
      auto *conv = op->main.AsConvolution2D();
      require(conv && conv->common && conv->quanParameter &&
                  op->inputIndexes == parts[0]->inputIndexes &&
                  op->outputIndexes.size() == 1,
              "incompatible projection inputs");
      require(conv->common->inputCount == 1152 &&
                  conv->common->outputCount == 1152 &&
                  conv->common->group == 1 && conv->common->kernelX == 1 &&
                  conv->common->kernelY == 1 && !conv->common->relu &&
                  !conv->common->relu6,
              "unexpected projection shape or activation");
      auto &q = *conv->quanParameter;
      require(q.type == 1 && q.aMaxOrBits == 8 && q.readType == 10368 &&
                  !q.useInt32 && q.aMin == -128,
              "unknown HQQ layout");
      ex[i] = conv->external;
      require(ex[i].size() == 5 && ex[i][1] == 262 + 1152 * 1152 &&
                  ex[i][2] == 8 * q.readType && ex[i][3] == 1152 * 4 &&
                  ex[i][4] == 0,
              "unknown external storage");
      if (i)
        require(segmentEnd(ex[i - 1]) == ex[i][0],
                "projection weight segments are not adjacent");
      auto h = read(weights, ex[i][0], 262);
      if (i == 0)
        header = h;
      else
        require(h == header, "different HQQ codebooks");
      outputs.push_back(op->outputIndexes[0]);
    }
    require(uint8_t(header[0]) == 2 && uint8_t(header[1]) == 0x80 &&
                uint8_t(header[2]) == 0x28 && uint8_t(header[3]) == 128 &&
                uint8_t(header[4]) == 0,
            "unknown HQQ matrix header");
    const int groups = 3 * 10368;
    header[1] = static_cast<char>(groups & 255);
    header[2] = static_cast<char>(groups >> 8);
    output.seekp(ex[0][0]);
    output.write(header.data(), header.size());
    for (const auto &e : ex)
      copy(weights, output, e[0] + 262, e[1] - 262);
    for (const auto &e : ex)
      copy(weights, output, e[0] + e[1], e[2]);
    for (const auto &e : ex)
      copy(weights, output, e[0] + e[1] + e[2], e[3]);
    auto *first = parts[0];
    auto *conv = first->main.AsConvolution2D();
    conv->common->outputCount *= 3;
    conv->quanParameter->readType = groups;
    conv->external = {ex[0][0], 262 + 3 * (ex[0][1] - 262), 3 * ex[0][2],
                      3 * ex[0][3], 0};
    require(int64_t(output.tellp()) == segmentEnd(conv->external) &&
                segmentEnd(conv->external) <= segmentEnd(ex[2]),
            "fused segment exceeds source range");
    const int fusedId = static_cast<int>(net->tensorName.size());
    first->name = "redmi/qkv/" + std::to_string(layer);
    first->outputIndexes = {fusedId};
    net->tensorName.push_back(first->name);
    auto slice = std::make_unique<Op>();
    slice->name = first->name + "/split";
    slice->type = MNN::OpType_Slice;
    slice->defaultDimentionFormat = first->defaultDimentionFormat;
    slice->inputIndexes = {fusedId};
    slice->outputIndexes = outputs;
    slice->main.type = MNN::OpParameter_Slice;
    auto param = new MNN::SliceT;
    param->axis = 1;
    param->slicePoints = {1152, 2304};
    slice->main.value = param;
    splits[first] = std::move(slice);
    removed.insert(parts[1]);
    removed.insert(parts[2]);
  }
  std::vector<std::unique_ptr<Op>> fused;
  for (auto &op : net->oplists) {
    if (removed.count(op.get()))
      continue;
    auto s = splits.find(op.get());
    fused.emplace_back(std::move(op));
    if (s != splits.end())
      fused.emplace_back(std::move(s->second));
  }
  net->oplists = std::move(fused);
  net->tensorNumber = net->tensorName.size();
  flatbuffers::FlatBufferBuilder builder;
  MNN::FinishNetBuffer(builder, MNN::Net::Pack(builder, net.get()));
  std::ofstream graph(target + ".part", std::ios::binary);
  graph.exceptions(std::ios::badbit | std::ios::failbit);
  graph.write(reinterpret_cast<const char *>(builder.GetBufferPointer()),
              builder.GetSize());
  graph.close();
  output.close();
  require(std::rename((target + ".weight.part").c_str(),
                      (target + ".weight").c_str()) == 0,
          "weight rename failed");
  require(std::rename((target + ".part").c_str(), target.c_str()) == 0,
          "graph rename failed");
}
int main(int argc, char **argv) {
  if (argc != 3)
    return 2;
  try {
    convert(argv[1], argv[2]);
  } catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
  }
  std::cout << "28 Q/K/V triples fused; original quantized codes, scales and "
               "biases preserved\n";
}
