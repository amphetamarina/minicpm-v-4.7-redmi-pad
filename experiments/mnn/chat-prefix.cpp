// Two consecutive requests in one chat exercise MNN's chat-level prefix cache.
#include <llm/llm.hpp>
#include <algorithm>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <memory>
#include <sstream>

int main(int argc, char** argv) {
    if (argc != 4) return 2;
    using MNN::Transformer::Llm;
    using Clock = std::chrono::steady_clock;
    std::unique_ptr<Llm, decltype(&Llm::destroy)> model(Llm::createLLM(argv[1]), Llm::destroy);
    if (!model || !model->load()) return 1;
    MNN::Transformer::ChatMessages history;
    for (int image = 2; image < argc; ++image) {
        auto prompt = std::string("<img>") + argv[image] +
            "</img>Describe the main subject of this new image in one short sentence.";
        history.emplace_back("user", prompt);
        auto start = Clock::now();
        std::ostringstream answer;
        model->response(history, &answer, "", 48);
        auto seconds = std::chrono::duration<double>(Clock::now() - start).count();
        auto ctx = model->getContext();
        if (answer.str().empty() || ctx->status == MNN::Transformer::LlmStatus::INTERNAL_ERROR) return 1;
        history.emplace_back("assistant", answer.str());
        auto text = answer.str();
        std::replace(text.begin(), text.end(), '\n', ' ');
        std::cout << image - 1 << '\t' << std::fixed << std::setprecision(3)
                  << seconds << '\t' << ctx->prompt_len << '\t' << text << std::endl;
    }
}
