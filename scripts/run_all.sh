#!/usr/bin/env bash
# Rebuild the whole pipeline from scratch. Needs network for the FDA label API and RxClass.
# The hosted comparison arm needs GEMINI_API_KEY in the environment; nothing is stored.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "1/6 fetch label sections";                    python -m medrag.corpus.fetch_sections
echo "2/6 build one entry per drug (ATC, names)";   python -m medrag.corpus.build_entries
echo "3/6 pick the most complete label per drug";   python -m medrag.corpus.fetch_labels
echo "4/6 fill missing sections from other labels"; python -m medrag.corpus.fill_gaps
echo "5/6 build passages";                          python -m medrag.corpus.build_passages
echo "6/6 encode the dense index (resumable)";      python -m medrag.index.encode_dense
echo "done. evaluate with: python -m medrag.eval.retrieval_eval && python -m medrag.eval.refusal_eval"
