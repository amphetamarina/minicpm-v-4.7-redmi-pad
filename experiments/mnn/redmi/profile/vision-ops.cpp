// Time operations during the real image encoder call on a resident Android CPU model.
#include <llm/llm.hpp>
#include <chrono>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <memory>
#include <string>
#include <vector>

using Clock = std::chrono::steady_clock;
using MNN::Transformer::Llm;

struct Observation {
    std::string name;
    std::string kind;
    long long ns;
};

int main(int argc, char** argv) {
    if (argc != 3) return 2;
    std::unique_ptr<Llm, decltype(&Llm::destroy)> model(Llm::createLLM(argv[1]), Llm::destroy);
    if (!model || !model->set_config(R"({"mllm":null,"enable_debug":true})") || !model->load()) return 1;
    const std::string prompt = std::string("<img>") + argv[2] +
        "</img>Describe the main subject and its surroundings in one short sentence.";
    std::vector<Observation> rows;
    rows.reserve(4096);
    Clock::time_point start;
    bool recording = false;
    const bool tagConvolutions = std::getenv("REDMI_PACK_LOG") != nullptr;
    model->setDebugCallback(
        [&](const std::vector<MNN::Tensor*>&, const MNN::OperatorInfo*) {
            if (recording) start = Clock::now();
            return true;
        },
        [&](const std::vector<MNN::Tensor*>&, const MNN::OperatorInfo* op) {
            if (recording) {
                auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now() - start).count();
                rows.push_back({op->name(), op->type(), ns});
                if (tagConvolutions && op->type() == "Convolution")
                    std::cerr << "conv_result " << op->name() << '\n';
            }
            return true;
        });
    MNN::Express::ExecutorScope scope(model->getExecutor());
    std::cout << "repeat\tns\ttype\toperator\n";
    for (int i=0; i<=3; ++i) {
        model->reset();
        rows.clear();
        recording = i > 0;
        if (tagConvolutions) std::cerr << "begin_repeat " << i << '\n';
        auto ids = model->tokenizer_encode(model->apply_chat_template(prompt));
        recording = false;
        if (ids.empty() || (i && rows.empty())) return 1;
        if (i) {
            std::cerr << "vision_us " << i << ' ' << model->getContext()->vision_us << ' ' << rows.size() << '\n';
            for (const auto& row : rows)
                std::cout << i << '\t' << row.ns << '\t' << row.kind << '\t' << row.name << '\n';
        }
    }
}
