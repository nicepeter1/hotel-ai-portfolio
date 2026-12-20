#!/bin/bash
# Score the LLM parser on both eval sets. Asks for your Anthropic API key without showing it; the key is not saved.
cd "$(dirname "$0")"
python3 -m pip install -q anthropic duckdb scipy pandas 2>/dev/null
read -s -p "Anthropic API key (붙여넣고 Enter, 화면에 안 보임): " ANTHROPIC_API_KEY; echo
export ANTHROPIC_API_KEY
python3 prototype/evaluate.py --llm
python3 prototype/evaluate.py --llm --heldout
unset ANTHROPIC_API_KEY
echo "Done. Results: outbox/assistant_eval_llm_dev.json, outbox/assistant_eval_llm_heldout.json"
