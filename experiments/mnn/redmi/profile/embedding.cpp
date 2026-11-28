// Dump the complete final visual tensor for a separate numeric comparison on Android.
#include <MNN/Tensor.hpp>
#include <llm/llm.hpp>
#include <fstream>
#include <iostream>
#include <memory>
#include <string>

using MNN::Tensor;
using MNN::Transformer::Llm;

int main(int argc, char** argv) {
    if (argc != 4) return 2;
    std::unique_ptr<Llm, decltype(&Llm::destroy)> model(Llm::createLLM(argv[1]), Llm::destroy);
    if (!model || !model->set_config(R"({"mllm":null,"enable_debug":true})") || !model->load()) return 1;
    std::ofstream stream(argv[3],std::ios::binary);
    int captures = 0;
    model->setDebugCallback(
        [](const std::vector<Tensor*>&, const MNN::OperatorInfo*) { return true; },
        [&](const std::vector<Tensor*>& outputs, const MNN::OperatorInfo* op) {
            if (op->name() != "image_embeds_raster_0") return true;
            if (outputs.size()!=1) return false;
            auto* tensor=outputs.front();
            Tensor copy(tensor, Tensor::CAFFE);
            if (!tensor->copyToHostTensor(&copy) || copy.getType()!=halide_type_of<float>() || !copy.host<float>()) return false;
            std::cerr<<"embedding";
            for(int d:copy.shape()) std::cerr<<" "<<d;
            std::cerr<<" ("<<copy.elementSize()<<" float32 values)\n";
            stream.write(reinterpret_cast<const char*>(copy.host<float>()),copy.elementSize()*sizeof(float));
            captures++;
            return true;
        });
    MNN::Express::ExecutorScope scope(model->getExecutor());
    std::string prompt=std::string("<img>")+argv[2]+"</img>Describe the main subject and its surroundings in one short sentence.";
    auto ids=model->tokenizer_encode(model->apply_chat_template(prompt));
    stream.close();
    return ids.empty() || captures!=1 || !stream ? 1 : 0;
}
