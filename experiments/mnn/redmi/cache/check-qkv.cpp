// Compare every external weight segment in the fused visual graph against the
// original.
#include "MNN_generated.h"
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

typedef MNN::OpT Op;
typedef MNN::NetT Net;
typedef std::vector<int64_t> Ext;

static void check(bool v, const std::string &what) {
  if (!v)
    throw std::runtime_error(what);
}
static std::unique_ptr<Net> graph(const std::string &path) {
  std::ifstream f(path, std::ios::binary);
  std::string bytes{std::istreambuf_iterator<char>(f), {}};
  flatbuffers::Verifier v(reinterpret_cast<const uint8_t *>(bytes.data()),
                          bytes.size());
  check(MNN::VerifyNetBuffer(v), "invalid graph " + path);
  return std::unique_ptr<Net>(MNN::GetNet(bytes.data())->UnPack());
}
static void checkRange(std::ifstream &a, std::ifstream &b, int64_t posa,
                       int64_t posb, int64_t n) {
  std::array<char, 65536> x, y;
  a.seekg(posa);
  b.seekg(posb);
  while (n) {
    auto step = std::min<int64_t>(n, x.size());
    a.read(x.data(), step);
    b.read(y.data(), step);
    check(std::equal(x.data(), x.data() + step, y.data()),
          "unequal weights at original offset " + std::to_string(posa));
    n -= step;
    posa += step;
  }
}
static int64_t offset(const Ext &e, unsigned segment) {
  int64_t where = e.at(0);
  for (unsigned i = 1; i < segment; i++)
    where += e.at(i);
  return where;
}
static void verify(const std::string &orig, const std::string &fused) {
  auto ref = graph(orig), target = graph(fused);
  std::ifstream a(orig + ".weight", std::ios::binary),
      b(fused + ".weight", std::ios::binary);
  a.exceptions(std::ios::failbit | std::ios::badbit);
  b.exceptions(std::ios::failbit | std::ios::badbit);
  a.seekg(0, std::ios::end);
  b.seekg(0, std::ios::end);
  const int64_t size = a.tellg();
  check(size == b.tellg(), "weight file size changed");
  std::map<std::string, Op *> input, result;
  for (auto &op : ref->oplists)
    input.emplace(op->name, op.get());
  for (auto &op : target->oplists)
    result.emplace(op->name, op.get());
  check(target->oplists.size() + 28 == ref->oplists.size(),
        "unexpected operator count");
  int64_t previous = 0;
  for (int layer = 0; layer < 28; layer++) {
    auto prefix = "redmi/qkv/" + std::to_string(layer);
    auto *qkv = result.at(prefix), *split = result.at(prefix + "/split");
    auto *cat = qkv->main.AsConvolution2D();
    auto *cut = split->main.AsSlice();
    check(cat && cut && split->inputIndexes == qkv->outputIndexes &&
              split->outputIndexes.size() == 3 && cut->axis == 1 &&
              cut->slicePoints == std::vector<int>({1152, 2304}),
          "invalid split");
    const auto &newext = cat->external;
    auto begin = newext.at(0);
    check(begin >= previous, "unordered weight address ranges");
    checkRange(a, b, previous, previous, begin - previous);
    std::string suffix = (layer ? "_" + std::to_string(layer) : "") +
                         "/Add_output_0__matmul_converted";
    int i = 0;
    for (const char *name : {"q", "k", "v"}) {
      Op *old = input.at(std::string("/") + name + "_proj" + suffix);
      auto *conv = old->main.AsConvolution2D();
      const auto &e = conv->external;
      check(qkv->inputIndexes == old->inputIndexes &&
                split->outputIndexes[i] == old->outputIndexes.at(0),
            "wrong graph edge");
      check(cat->common->outputCount == 3 * conv->common->outputCount &&
                cat->quanParameter->readType ==
                    3 * conv->quanParameter->readType,
            "wrong shape");
      const int64_t codes = 1152 * 1152, header = e.at(1) - codes;
      checkRange(a, b, e[0], newext[0], 1);
      checkRange(a, b, e[0] + 3, newext[0] + 3, header - 3);
      checkRange(a, b, e[0] + header, newext[0] + header + i * codes, codes);
      for (unsigned seg : {2u, 3u})
        checkRange(a, b, offset(e, seg), offset(newext, seg) + i * e.at(seg),
                   e[seg]);
      previous = offset(e, 4);
      i++;
    }
    std::array<unsigned char, 3> prefixBytes;
    b.seekg(begin);
    b.read(reinterpret_cast<char *>(prefixBytes.data()), 3);
    check((prefixBytes[1] | (prefixBytes[2] << 8)) ==
              cat->quanParameter->readType,
          "bad block count in HQQ header");
  }
  checkRange(a, b, previous, previous, size - previous);
  std::cout << "28 fused projections, 84 independent slices and all unaffected "
               "weight ranges verified\n";
}
int main(int argc, char **argv) {
  if (argc != 3)
    return 2;
  try {
    verify(argv[1], argv[2]);
  } catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
  }
  return 0;
}
