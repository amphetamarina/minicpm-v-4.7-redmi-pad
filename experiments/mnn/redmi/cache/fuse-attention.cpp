// Replace this export’s unmasked attention chains with native bidirectional
// attention.
#include "MNN_generated.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <map>
#include <memory>
#include <set>
#include <stdexcept>
#include <string>
#include <unistd.h>
#include <vector>

using Op = MNN::OpT;
static void require(bool v, const char *message) {
  if (!v)
    throw std::runtime_error(message);
}
static void convert(const std::string &source, const std::string &target) {
  require(source != target && access(target.c_str(), F_OK) != 0,
          "choose a fresh output graph");
  std::ifstream f(source, std::ios::binary);
  std::string data{std::istreambuf_iterator<char>(f), {}};
  flatbuffers::Verifier verifier(reinterpret_cast<const uint8_t *>(data.data()),
                                 data.size());
  require(MNN::VerifyNetBuffer(verifier), "invalid graph");
  auto net = std::unique_ptr<MNN::NetT>(MNN::GetNet(data.data())->UnPack());
  std::map<int, Op *> producer;
  std::map<int, std::vector<Op *>> consumers;
  for (const auto &entry : net->oplists) {
    for (int out : entry->outputIndexes)
      producer[out] = entry.get();
    for (int input : entry->inputIndexes)
      consumers[input].push_back(entry.get());
  }
  auto onlyConsumer = [&](Op *op) {
    require(op->outputIndexes.size() == 1, "expected one output");
    const auto &next = consumers.at(op->outputIndexes[0]);
    require(next.size() == 1, "attention intermediate has another consumer");
    return next[0];
  };
  auto permuted = [&](Op *op, const std::vector<int> &order) {
    auto *perm = op->main.AsPermute();
    require(perm && perm->dims == order && op->inputIndexes.size() == 1,
            "unexpected attention layout");
    return op->inputIndexes[0];
  };
  auto plainMatmul = [](Op *op) {
    auto *spec = op->main.AsMatMul();
    require(spec && !spec->transposeA && !spec->transposeB &&
                op->inputIndexes.size() == 2,
            "unexpected attention matmul");
  };
  const std::vector<int> swapHeads{0, 2, 1, 3}, transposeKey{0, 2, 3, 1};
  std::set<Op *> remove;
  int count = 0;
  for (const auto &entry : net->oplists) {
    auto *soft = entry.get();
    if (soft->type != MNN::OpType_Softmax)
      continue;
    require(soft->main.AsAxis() && soft->main.AsAxis()->axis == -1,
            "softmax must run along keys");
    Op *scaled = producer.at(soft->inputIndexes.at(0));
    require(scaled->main.AsBinaryOp() &&
                scaled->main.AsBinaryOp()->opType == MNN::BinaryOpOperation_MUL,
            "missing score scale");
    Op *score = producer.at(scaled->inputIndexes.at(0));
    auto *scale = producer.at(scaled->inputIndexes.at(1))->main.AsBlob();
    require(scale && scale->float32s.size() == 1 &&
                std::abs(scale->float32s[0] - 1.f / std::sqrt(72.f)) < 1e-7f,
            "unexpected attention scale");
    Op *value = onlyConsumer(soft);
    plainMatmul(score);
    plainMatmul(value);
    require(value->inputIndexes.front() == soft->outputIndexes.front(),
            "unexpected probability input");
    auto *q = producer.at(score->inputIndexes[0]);
    auto *k = producer.at(score->inputIndexes[1]);
    auto *v = producer.at(value->inputIndexes[1]);
    auto *transposed = onlyConsumer(value);
    auto *output = onlyConsumer(transposed);
    require(permuted(transposed, swapHeads) == value->outputIndexes.front() &&
                output->type == MNN::OpType_Reshape &&
                output->inputIndexes.front() ==
                    transposed->outputIndexes.front(),
            "unexpected output reshape");
    std::vector<int> inputs{permuted(q, swapHeads), permuted(k, transposeKey),
                            permuted(v, swapHeads)};
    for (int id : inputs) {
      Op *shape = producer.at(id);
      require(shape->type == MNN::OpType_Reshape, "unexpected QKV shape");
      auto *dims = producer.at(shape->inputIndexes.at(1));
      require(dims->type == MNN::OpType_Concat &&
                  dims->inputIndexes.size() == 4,
              "unexpected QKV rank");
      for (int axis : {2, 3}) {
        auto *constant = producer.at(dims->inputIndexes[axis])->main.AsBlob();
        require(constant &&
                    constant->int32s == std::vector<int>{axis == 2 ? 16 : 72},
                "unexpected head geometry");
      }
    }
    for (Op *dead : {q, k, v, score, scaled, soft, value, transposed}) {
      onlyConsumer(dead);
      require(remove.insert(dead).second, "overlapping attention blocks");
    }
    output->main.Reset();
    output->main.type = MNN::OpParameter_AttentionParam;
    auto *params = new MNN::AttentionParamT;
    params->kv_cache = false;
    output->main.value = params;
    output->type = MNN::OpType_Attention;
    output->inputIndexes = inputs;
    output->name = "redmi/attention/" + std::to_string(count++);
  }
  require(count == 28, "wrong attention block count");
  net->oplists.erase(std::remove_if(net->oplists.begin(), net->oplists.end(),
                                    [&](const std::unique_ptr<Op> &op) {
                                      return remove.count(op.get());
                                    }),
                     net->oplists.end());
  flatbuffers::FlatBufferBuilder b;
  MNN::FinishNetBuffer(b, MNN::Net::Pack(b, net.get()));
  std::ofstream out(target + ".part", std::ios::binary);
  out.exceptions(std::ios::badbit | std::ios::failbit);
  out.write(reinterpret_cast<const char *>(b.GetBufferPointer()), b.GetSize());
  out.close();
  require(std::rename((target + ".part").c_str(), target.c_str()) == 0,
          "rename failed");
  std::cout
      << count
      << " bidirectional attention chains replaced; model weights unchanged\n";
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
  return 0;
}
