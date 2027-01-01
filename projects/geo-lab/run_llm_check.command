#!/bin/bash
# GEO Lab — real-LLM cross-check (runs on your Mac; the key never leaves it)
cd "$(dirname "$0")" || exit 1
echo "1/3 Preparing Python environment (first run takes ~30s)..."
python3 -m venv .venv >/dev/null 2>&1 || { echo "python3 not found. Install it from python.org and run again."; exit 1; }
./.venv/bin/pip install -q anthropic || exit 1
echo
KEY=""
while [[ "$KEY" != sk-ant-* ]]; do
  read -s -p "2/3 Paste your Anthropic API key (sk-ant-...) with Cmd+V, then press Enter (nothing will show): " KEY; echo
  [[ "$KEY" != sk-ant-* ]] && echo "   No key received. Paste it first (Cmd+V), then press Enter."
done
export ANTHROPIC_API_KEY="$KEY"
echo "3/3 Asking the LLM 120 guest questions (before vs. after fixes, ~5-10 min)..."
cd src && ../.venv/bin/python llm_check.py && ../.venv/bin/python build_web.py || exit 1
unset ANTHROPIC_API_KEY KEY
echo
echo "Done. Results saved in data/llm_check.json and web/index.html. Tell Claude: 끝났어"
