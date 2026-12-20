#!/bin/bash
# Score the LLM classifier. Asks for your Anthropic API key without showing it; the key is not saved.
cd "$(dirname "$0")"
python3 -m pip install -q anthropic 2>/dev/null
read -s -p "Anthropic API key (붙여넣고 Enter, 화면에 안 보임): " ANTHROPIC_API_KEY; echo
export ANTHROPIC_API_KEY
python3 src/classify_llm.py
unset ANTHROPIC_API_KEY
