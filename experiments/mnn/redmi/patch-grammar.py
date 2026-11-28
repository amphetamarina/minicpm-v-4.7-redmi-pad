"""Enable an opt-in constrained sampler in a private MNN 3.6.2 source checkout."""

import sys
from pathlib import Path

root = Path(sys.argv[1]) / "transformers/llm/engine/src"
src = root / "llm.cpp"
text = src.read_text()
anchor = "Llm* Llm::createLLM("
factory = "llm = new Omni(config);"
if text.count(anchor) != 1 or text.count(factory) != 1:
    raise ValueError("expected unpatched 3.6.2 frontend")
grammar = Path(__file__).with_name("poker-grammar.hpp").read_text()
grammar += "\n" + Path(__file__).with_name("natural-grammar.hpp").read_text()
text = text.replace(anchor, grammar + "\n" + anchor).replace(
    factory,
    """if (config->config_.value("natural_card_grammar", false)) llm = new NaturalFiveCardReader(config);
        else if (config->config_.value("five_card_grammar", false)) llm = new FiveCardReader(config);
        else llm = new Omni(config);""",
)
src.write_text(text)
