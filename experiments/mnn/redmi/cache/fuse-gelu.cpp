// Replace the exported approximate GELU expression with MNN's native FP16 GELU.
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
  std::map<std::string, Op *> byName;
  std::map<int, Op *> producer;
  std::map<int, int> uses;
  for (auto &op : net->oplists) {
    byName.emplace(op->name, op.get());
    for (int i : op->inputIndexes)
      uses[i]++;
    for (int i : op->outputIndexes)
      producer[i] = op.get();
  }
  std::set<Op *> remove;
  int fusedCount = 0;
  for (int layer = 0; layer < 28; layer++) {
    std::string scope =
        layer == 27 ? "/act"
                    : "/mlp/activation_fn" +
                          (layer ? "_" + std::to_string(layer) : std::string());
    std::array<std::string, 9> names{"Mul",  "Mul_1", "Mul_2", "Add",  "Mul_3",
                                     "Tanh", "Add_1", "Mul_4", "Mul_5"};
    std::array<Op *, 9> ops{};
    std::array<int, 9> ids{};
    for (size_t i = 0; i < ops.size(); i++) {
      ops[i] = byName.at(scope + "/" + names[i] + "_output_0");
      require(ops[i]->outputIndexes.size() == 1,
              "unexpected multi-output expression");
      ids[i] = ops[i]->outputIndexes[0];
      if (i + 1 < ops.size())
        require(uses.at(ids[i]) == 1, "intermediate has another consumer");
    }
    int x = ops[0]->inputIndexes.at(0);
    auto unary = [&](int i, int input, int type) {
      auto *u = ops[i]->main.AsUnaryOp();
      require(u && u->opType == type &&
                  ops[i]->inputIndexes == std::vector<int>{input},
              "unexpected unary expression");
    };
    auto binary = [&](int i, int a, int b, int kind) {
      auto *bin = ops[i]->main.AsBinaryOp();
      auto v = ops[i]->inputIndexes;
      require(bin && bin->opType == kind &&
                  (v == std::vector<int>{a, b} || v == std::vector<int>{b, a}),
              "unexpected binary expression");
    };
    auto constant = [&](int i, int dynamic, float expected) {
      auto inputs = ops[i]->inputIndexes;
      require(inputs.size() == 2, "unexpected arity");
      int id = inputs[0] == dynamic ? inputs[1] : inputs[0];
      auto *blob = producer.at(id)->main.AsBlob();
      require(blob && blob->float32s.size() == 1 &&
                  std::abs(blob->float32s[0] - expected) < 1e-6,
              "unexpected GELU constant");
      binary(i, id, dynamic,
             i == 6 ? MNN::BinaryOpOperation_ADD : MNN::BinaryOpOperation_MUL);
    };
    unary(0, x, MNN::UnaryOpOperation_SQUARE);
    binary(1, x, ids[0], MNN::BinaryOpOperation_MUL);
    constant(2, ids[1], 0.044715f);
    binary(3, x, ids[2], MNN::BinaryOpOperation_ADD);
    constant(4, ids[3], 0.79788456f);
    unary(5, ids[4], MNN::UnaryOpOperation_TANH);
    constant(6, ids[5], 1.f);
    binary(7, x, ids[6], MNN::BinaryOpOperation_MUL);
    constant(8, ids[7], 0.5f);
    for (int i = 0; i < 8; i++)
      remove.insert(ops[i]);
    auto *output = ops.back();
    output->main.Reset();
    output->main.type = MNN::OpParameter_UnaryOp;
    auto *p = new MNN::UnaryOpT;
    p->opType = MNN::UnaryOpOperation_GELU;
    output->main.value = p;
    output->type = MNN::OpType_UnaryOp;
    output->inputIndexes = {x};
    fusedCount++;
  }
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
  std::cout << fusedCount
            << " GELU expressions replaced; model weights unchanged\n";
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
