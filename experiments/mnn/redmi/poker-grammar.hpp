// Include in MNN 3.6.2 llm.cpp after the Omni and tokenizer definitions.
class FiveCardReader final : public Omni {
public:
    using Omni::Omni;
    int sample(VARP logits, int offset, int size) override {
        MNN::Express::ExecutorScope scope(mExecutor);
        const int count = size > 0 ? size : logits->getInfo()->size - offset;
        if (trie.empty() && !initialize(count)) return -1;
        size_t node = 0;
        int lines = 0;
        for (int token : mContext->output_tokens) {
            auto next = trie[node].next.find(token);
            if (next == trie[node].next.end()) return -1;
            node = next->second;
            if (trie[node].complete) { ++lines; node = 0; }
        }
        if (lines == 5) return stop;
        const float* values = logits->readMap<float>();
        if (!values) return -1;
        int best = -1;
        for (auto edge : trie[node].next) {
            int token = edge.first;
            if (token >= count || token < 0) return -1;
            if (best < 0 || values[offset + token] > values[offset + best]) best = token;
        }
        return best;
    }
private:
    struct Node { std::map<int, size_t> next; bool complete = false; };
    std::vector<Node> trie;
    int stop = -1;
    bool initialize(int count) {
        trie.emplace_back();
        for (std::string rank : {"2","3","4","5","6","7","8","9","10","Jack","Queen","King","Ace"}) {
            for (std::string suit : {"clubs","diamonds","hearts","spades"}) {
                auto line = rank + " of " + suit + "\n";
                auto tokens = mTokenizer->encode(line, false);
                if (tokens.empty() || tokens.size() > 9 || mTokenizer->decode(tokens) != line) return false;
                size_t node = 0;
                for (int token : tokens) {
                    auto it = trie[node].next.find(token);
                    if (it == trie[node].next.end()) {
                        size_t child = trie.size();
                        trie[node].next.emplace(token, child);
                        trie.emplace_back();
                        node = child;
                    } else node = it->second;
                }
                trie[node].complete = true;
            }
        }
        for (int i = 0; i < count; ++i) if (is_stop(i)) { stop = i; break; }
        return stop >= 0;
    }
};
