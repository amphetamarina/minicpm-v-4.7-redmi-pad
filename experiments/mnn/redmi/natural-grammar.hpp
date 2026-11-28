// Additional legal spellings and list prefixes for the same five-card output.
class NaturalFiveCardReader final : public Omni {
public:
    using Omni::Omni;

    int sample(VARP logits, int offset, int size) override {
        MNN::Express::ExecutorScope scope(mExecutor);
        const int count = size > 0 ? size : logits->getInfo()->size - offset;
        if (roots.empty()) initialize(count);
        int line = 0;
        size_t node = roots.front();
        for (int token : mContext->output_tokens) {
            const auto edge = nodes[node].next.find(token);
            if (edge == nodes[node].next.end()) return -1;
            node = edge->second;
            if (nodes[node].complete && ++line < 5) node = roots[line];
        }
        if (line == 5) return stop;
        const float* values = logits->readMap<float>();
        if (!values) return -1;
        int best = -1;
        for (const auto& [token, child] : nodes[node].next) {
            if (token >= count || token < 0) return -1;
            if (best < 0 || values[offset + token] > values[offset + best]) best = token;
        }
        return best;
    }

private:
    struct Node { std::map<int, size_t> next; bool complete = false; };
    std::vector<Node> nodes;
    std::vector<size_t> roots;
    int stop = -1;

    void insert(size_t root, const std::string& line) {
        auto tokens = mTokenizer->encode(line, false);
        if (tokens.empty() || tokens.size() > 12 || mTokenizer->decode(tokens) != line) return;
        size_t node = root;
        for (int token : tokens) {
            auto [edge, added] = nodes[node].next.emplace(token, nodes.size());
            node = edge->second;
            if (added) nodes.emplace_back();
        }
        nodes[node].complete = true;
    }

    void initialize(int count) {
        for (int line = 1; line <= 5; ++line) {
            const size_t root = nodes.size();
            roots.push_back(root);
            nodes.emplace_back();
            const std::vector<std::string> prefixes{"", "- ", std::to_string(line) + ". "};
            for (const auto& prefix : prefixes) {
                for (std::string rank : {"2","3","4","5","6","7","8","9","10","J","Q","K","A",
                                         "Jack","Queen","King","Ace"}) {
                    for (std::string suit : {"clubs","diamonds","hearts","spades"}) {
                        insert(root, prefix + rank + " of " + suit + "\n");
                        suit[0] -= 'a' - 'A';
                        insert(root, prefix + rank + " of " + suit + "\n");
                    }
                }
            }
        }
        for (int i = 0; i < count; ++i) if (is_stop(i)) { stop = i; break; }
    }
};
