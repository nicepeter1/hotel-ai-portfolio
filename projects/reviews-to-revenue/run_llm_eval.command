#!/bin/bash
# Reviews to Revenue — LLM tagger evaluation (runs on your Mac; the key never leaves it)
cd "$(dirname "$0")" || exit 1
mkdir -p reports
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
echo "3/3 Running the LLM tagger on 50 fictional reviews..."
./.venv/bin/python src/evaluate.py --tagger llm --split test --report reports/eval_llm_test.md --dump reports/pred_llm_test.json || exit 1
./.venv/bin/python src/evaluate.py --tagger llm --split dev  --report reports/eval_llm_dev.md  --dump reports/pred_llm_dev.json || exit 1
unset ANTHROPIC_API_KEY KEY
echo
echo "Done. Results saved in the reports folder. Tell Claude: 끝났어"
