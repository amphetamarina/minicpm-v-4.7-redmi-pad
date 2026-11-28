"""Compare decoding settings on the same thinking-capable checkpoint."""

import json
import re

PROMPT = "Transcribe the image exactly."


def compare_decoding(url, fixtures, labels, request_image):
    for index, (fixture, expected) in enumerate(labels.items()):
        image = (fixtures / (fixture + ".png")).read_bytes()
        settings = [(False, 0.0), (True, 0.0), (False, 0.7), (True, 0.7)]
        for thinking, temperature in settings[index % 4 :] + settings[: index % 4]:
            options = {
                "temperature": temperature,
                "top_k": 100,
                "top_p": 0.95,
                "min_p": 0.0,
                "repeat_penalty": 1.03,
                "presence_penalty": 0.0,
                "seed": 42,
                "max_tokens": 160,
                "chat_template_kwargs": {"enable_thinking": thinking},
            }
            response, elapsed = request_image(
                url,
                image,
                PROMPT,
                options=options,
                details=True,
            )
            choice = response["choices"][0]
            message = choice["message"]
            content = (message.get("content") or "").strip()
            reasoning = (
                message.get("reasoning_content") or message.get("reasoning") or ""
            )
            # Some servers return the model's native delimiters inside content.
            if "[End thinking]" in content:
                prefix, content = content.rsplit("[End thinking]", 1)
                reasoning = reasoning or prefix.removeprefix("[Start thinking]").strip()
                content = content.strip()
            elif "[Start thinking]" in content:
                reasoning, content = content, ""
            result = dict(
                fixture=fixture,
                expected=expected,
                prompt=PROMPT,
                thinking=thinking,
                temperature=temperature,
                seed=42,
                reason_chars=len(reasoning),
                finish=choice["finish_reason"],
                answer=content,
                exact=content == expected,
                cards_exact=re.findall(
                    r"(?:10|[2-9AJQK])\s*[♠♥♦♣]", content.replace(" ", "")
                )
                == expected.split(),
                seconds=round(elapsed, 3),
                timings=response.get("timings"),
            )
            print(json.dumps(result, ensure_ascii=False), flush=True)
