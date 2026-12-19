"""LLM tagger (optional). Needs `pip install anthropic` and ANTHROPIC_API_KEY.

Same output shape as tagger_rules.tag(): {aspect: '+' or '-'}.
"""
import json
import os

from tagger_rules import ASPECTS

MODEL = os.environ.get("R2R_MODEL", "claude-sonnet-5-5")

PROMPT = """You tag hotel guest reviews.
Aspects (use only these keys): {aspects}
Definitions:
- room: in-room items (size, bed, bedding, bathroom, hot water, air-con, age of the room)
- facilities: shared/property items (parking, elevator, BBQ area, rooftop, wi-fi, general building)
- checkin: arrival, departure, reservation handling, room assignment
- noise: any mention of noise or quiet, including "not noisy" (positive)
Tag only aspects the guest actually mentions. Polarity is "+" or "-".
Return JSON only, e.g. {{"view": "+", "noise": "-"}}.

Rating: {rating}
Review: {text}"""


_client = None


def tag(text, rating):
    global _client
    import anthropic  # imported here so the rule baseline runs without it
    if _client is None:
        _client = anthropic.Anthropic(max_retries=4)
    msg = _client.messages.create(
        model=MODEL, max_tokens=2000,
        messages=[{"role": "user", "content": PROMPT.format(
            aspects=", ".join(ASPECTS), rating=rating if rating is not None else "not given", text=text)}])
    # Newer models may return a thinking block before the answer: keep text blocks only.
    raw = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text").strip()
    raw = raw[raw.find("{"): raw.rfind("}") + 1]
    try:
        data = json.loads(raw)
    except ValueError:
        return {}
    return {k: v for k, v in data.items() if k in ASPECTS and v in ("+", "-")}
