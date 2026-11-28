// Read length-framed PNG requests over one ADB shell, retaining only the loaded model.
#include <llm/llm.hpp>
#include <chrono>
#include <cstdio>
#include <fstream>
#include <iomanip>
#include <memory>
#include <sstream>
#include <unistd.h>

using Clock = std::chrono::steady_clock;
using MNN::Transformer::Llm;
using MNN::Transformer::LlmStatus;

int main(int argc, char** argv) {
    if (argc < 2 || argc > 3) return 2;
    int maxTokens = argc == 3 ? std::stoi(argv[2]) : 1536;
    if (maxTokens < 1 || maxTokens > 1536) return 2;
    std::unique_ptr<Llm, decltype(&Llm::destroy)> model(Llm::createLLM(argv[1]), Llm::destroy);
    if (!model || !model->load()) return 1;
    std::cout << "READY" << std::endl;
    std::string header;
    int currentSize = 0;
    for (int id = 0; std::getline(std::cin, header); ++id) {
        std::istringstream sizes(header);
        size_t n, promptSize;
        if (!(sizes >> n >> promptSize) || n < 8 || n > 8 * 1024 * 1024 || promptSize > 4096) return 2;
        int requestedSize = 0;
        if (sizes >> requestedSize && requestedSize != currentSize) {
            if (requestedSize != 336 && requestedSize != 448) return 2;
            const std::string config = "{\"image_size\":" + std::to_string(requestedSize) +
                ",\"vision_max_slice_nums\":" + (requestedSize == 448 ? "9" : "1") + "}";
            if (!model->set_config(config)) return 1;
            currentSize = requestedSize;
        }
        std::string bytes(n, '\0'), prompt(promptSize, '\0');
        if (!std::cin.read(bytes.data(), n) || !std::cin.read(prompt.data(), promptSize)) return 2;
        std::string path = std::string("/data/local/tmp/poker-mnn/input-") + std::to_string(getpid()) + "-" + std::to_string(id) + ".png";
        {
            std::ofstream file(path, std::ios::binary);
            file.write(bytes.data(), bytes.size());
            file.close();
            if (!file) return 1;
        }
        model->reset();
        std::ostringstream answer;
        const auto start = Clock::now();
        model->response("<img>" + path + "</img>" + prompt, &answer, "", maxTokens);
        const double seconds = std::chrono::duration<double>(Clock::now() - start).count();
        std::remove(path.c_str());
        auto ctx = model->getContext();
        std::string text = answer.str();
        if (text.empty() || ctx->vision_us <= 0 || ctx->status == LlmStatus::INTERNAL_ERROR) return 1;
        std::cout << "RESULT " << text.size() << ' ' << std::setprecision(9) << seconds << ' '
                  << ctx->vision_us << ' ' << ctx->gen_seq_len << ' ' << int(ctx->status);
        if (argc == 3) std::cout << ' ' << ctx->prefill_us << ' ' << ctx->decode_us << ' ' << ctx->prompt_len;
        std::cout << '\n';
        std::cout.write(text.data(), text.size());
        std::cout.flush();
    }
}
