#!/usr/bin/env bash
# Bedrock ベースライン → 改善プロンプト適用 → 再測。結果は commit しない。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
PROMPTS="$ROOT/lambda/app_inspect/services/data/prompts"
PF="$ROOT/evals/promptfoo"
PY="$ROOT/.venv/bin/python"
export AWS_PROFILE="${AWS_PROFILE:-aie2026}"
export AWS_REGION="${AWS_REGION:-ap-northeast-1}"
export AWS_DEFAULT_REGION="$AWS_REGION"

cd "$PF"
mkdir -p output

# ベースライン: 改善前プロンプト（judge_decision.txt 相当）
cp "$PROMPTS/judge_decision.txt" "$PROMPTS/judge_decision_bedrock.txt"
"$PY" run_bedrock_eval.py -o output/bedrock_baseline.json --workers "${WORKERS:-2}"
"$PY" summarize.py output/bedrock_baseline.json | tee output/bedrock_baseline_summary.txt

# 改善版を戻して再測
if [[ -f /tmp/judge_decision_bedrock_improved.txt ]]; then
  cp /tmp/judge_decision_bedrock_improved.txt "$PROMPTS/judge_decision_bedrock.txt"
elif [[ -f "$ROOT/docs/pjt04/judge_decision_bedrock_improved.txt" ]]; then
  cp "$ROOT/docs/pjt04/judge_decision_bedrock_improved.txt" "$PROMPTS/judge_decision_bedrock.txt"
fi
"$PY" run_bedrock_eval.py -o output/bedrock_improved.json --workers "${WORKERS:-2}"
"$PY" summarize.py output/bedrock_improved.json | tee output/bedrock_improved_summary.txt

echo "done. summaries in $PF/output/"
