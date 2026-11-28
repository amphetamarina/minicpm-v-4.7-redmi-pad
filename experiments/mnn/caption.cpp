// Benchmark a fresh image request inside one resident MNN 3.6.2 process.
#include <llm/llm.hpp>
#include <algorithm>
#include <chrono>
#include <iomanip>

using Clock = std::chrono::steady_clock;
using MNN::Transformer::Llm;
using MNN::Transformer::LlmStatus;

class CaptionStream : public std::streambuf {
public:
    std::string text;
    Clock::time_point first;
protected:
    std::streamsize xsputn(const char* data, std::streamsize count) override {
        if (count > 0) {
            if (text.empty()) first = Clock::now();
            text.append(data, count);
        }
        return count;
    }
    int_type overflow(int_type ch) override {
        if (traits_type::eq_int_type(ch, traits_type::eof())) return traits_type::not_eof(ch);
        char value = traits_type::to_char_type(ch);
        xsputn(&value, 1);
        return ch;
    }
};

int main(int argc, char** argv) {
    if (argc != 3) {
        std::cerr << "Usage: caption config.json /absolute/path/rocket.png\n";
        return 2;
    }
    std::unique_ptr<Llm, decltype(&Llm::destroy)> model(Llm::createLLM(argv[1]), Llm::destroy);
    if (!model || !model->load()) return 1;
    std::string prompt = std::string("<img>") + argv[2] +
        "</img>Describe the main subject and its surroundings in one short sentence.";
    std::cout << "repeat\tseconds\tfirst_text_s\tvision_s\tprompt_tokens\tgenerated_tokens\tcaption\n";
    for (int repeat = 0; repeat <= 3; ++repeat) {
        model->reset();
        CaptionStream buffer;
        std::ostream output(&buffer);
        auto start = Clock::now();
        model->response(prompt, &output, "", 64);
        auto stop = Clock::now();
        auto context = model->getContext();
        if (buffer.text.empty() || context->vision_us <= 0 || context->status == LlmStatus::INTERNAL_ERROR) {
            std::cerr << "Image response failed, status " << int(context->status)
                      << ", vision_us " << context->vision_us << '\n';
            return 1;
        }
        for (char& c : buffer.text) if (c == '\t' || c == '\n' || c == '\r') c = ' ';
        std::cout << repeat << '\t' << std::fixed << std::setprecision(4)
                  << std::chrono::duration<double>(stop - start).count() << '\t'
                  << std::chrono::duration<double>(buffer.first - start).count() << '\t'
                  << context->vision_us / 1e6 << '\t' << context->prompt_len << '\t'
                  << context->gen_seq_len << '\t' << buffer.text << std::endl;
    }
}
