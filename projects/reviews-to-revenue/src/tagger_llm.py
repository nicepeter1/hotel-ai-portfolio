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


def tag(text, rating):
    import anthropic  # imported here so the rule baseline runs without it
    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=MODEL, max_tokens=200,
        messages=[{"role": "user", "content": PROMPT.format(
            aspects=", ".join(ASPECTS), rating=rating, text=text)}])
    raw = msg.content[0].text.strip()
    raw = raw[raw.find("{"): raw.rfind("}") + 1]
    data = json.loads(raw)
    return {k: v for k, v in data.items() if k in ASPECTS and v in ("+", "-")}
