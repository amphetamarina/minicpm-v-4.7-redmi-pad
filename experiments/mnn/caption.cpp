// Benchmark a fresh image request inside one resident MNN 3.6.2 process.
#include <llm/llm.hpp>
#include <cstdlib>
#include <sys/resource.h>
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
    int runs = 3;
    if (const char* value = std::getenv("CAPTION_RUNS")) {
        char* end;
        long count = std::strtol(value, &end, 10);
        if (end == value || *end || count < 0 || count > 100) return 2;
        runs = static_cast<int>(count);
    }
    const bool profile = std::getenv("CAPTION_STAGES") != nullptr;
    const auto loadStart = Clock::now();
    std::unique_ptr<Llm, decltype(&Llm::destroy)> model(Llm::createLLM(argv[1]), Llm::destroy);
    if (!model || !model->load()) return 1;
    std::cerr << "process_cold_load_s " << std::chrono::duration<double>(Clock::now() - loadStart).count() << '\n';
    std::string prompt = std::string("<img>") + argv[2] +
        "</img>Describe the main subject and its surroundings in one short sentence.";
    std::cout << "repeat\tseconds\tfirst_text_s\tvision_s\tprompt_tokens\tgenerated_tokens\tcaption\n";
    for (int repeat = 0; repeat <= runs; ++repeat) {
        model->reset();
        CaptionStream buffer;
        std::ostream output(&buffer);
        auto start = Clock::now();
        auto encoded = start;
        if (profile) {
            MNN::Express::ExecutorScope scope(model->getExecutor());
            auto ids = model->tokenizer_encode(model->apply_chat_template(prompt));
            encoded = Clock::now();
            if (ids.empty()) return 1;
            model->response(ids, &output, "", 64);
        } else {
            model->response(prompt, &output, "", 64);
        }
        auto stop = Clock::now();
        if (profile) {
            auto ns = [](Clock::time_point t) {
                return std::chrono::duration_cast<std::chrono::nanoseconds>(t.time_since_epoch()).count();
            };
            std::cerr << "phase_ns " << repeat << ' ' << ns(start) << ' ' << ns(encoded) << ' ' << ns(stop) << '\n';
        }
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
    struct rusage usage{};
    if (getrusage(RUSAGE_SELF, &usage) == 0) std::cerr << "peak_rss_kib " << usage.ru_maxrss << '\n';
}
