#!/usr/bin/env bash
set -euo pipefail

PY="${PY:-./.venv/Scripts/python.exe}"
if [ ! -f "$PY" ] && [ -f "./.venv/bin/python" ]; then
  PY="./.venv/bin/python"
fi

DECLARED_HOST="${DECLARED_HOST:-local-ollama-workstation}"
ALLOW_DIRTY_FLAG=""
if [ "${ALLOW_DIRTY:-0}" = "1" ]; then
  ALLOW_DIRTY_FLAG="--allow-dirty"
fi

STAMP="$(date +%Y%m%d-%H%M%S)"
DEFAULT_MODELS=("qwen3.8:27b-q8_0" "qwen3:8b" "gemma3:27b" "mistral-small3.2:24b")

INSTALLED="$($PY -c "import urllib.request, json; data=json.loads(urllib.request.urlopen('http://localhost:11434/api/tags', timeout=5).read()); print('\n'.join(m['name'] for m in data.get('models', [])))")"
echo "Model Ollama terpasang:"
echo "$INSTALLED"

SELECTED=()
for m in "${DEFAULT_MODELS[@]}"; do
  if echo "$INSTALLED" | grep -Fxq "$m"; then
    SELECTED+=("$m")
  fi
done
if [ "${#SELECTED[@]}" -eq 0 ]; then
  while IFS= read -r line; do
    [ -n "$line" ] && SELECTED+=("$line")
  done < <(echo "$INSTALLED" | head -n 4)
fi

for model in "${SELECTED[@]}"; do
  slug="${model//[:\/ ]/_}"
  echo "=== [E3/E4] Heldout 12 kasus | Model: $model ==="
  "$PY" examples/phase55/live_27b_suite.py \
    --output ".runs/phase6-live-heldout-${slug}-${STAMP}" \
    --cases-file examples/phase55/eval/phase6-heldout-cases.json \
    --model "$model" \
    --reviewer blind \
    --max-total-calls 90 \
    --declared-host "$DECLARED_HOST" \
    --freeze-file examples/phase55/eval/freeze.json \
    $ALLOW_DIRTY_FLAG \
    --authorize-live || echo "Catatan: heldout exit $? (wajar jika overall_pass_rate < 1.0)"

  echo "=== [E3/E4] Adversarial 12 kasus | Model: $model ==="
  "$PY" examples/phase55/live_27b_suite.py \
    --output ".runs/phase6-live-adversarial-${slug}-${STAMP}" \
    --cases-file examples/phase55/eval/phase6-adversarial-cases.json \
    --model "$model" \
    --reviewer blind \
    --max-total-calls 60 \
    --declared-host "$DECLARED_HOST" \
    --freeze-file examples/phase55/eval/freeze.json \
    $ALLOW_DIRTY_FLAG \
    --authorize-live || echo "Catatan: adversarial exit $? (wajar jika overall_pass_rate < 1.0)"
done

if [ "${SKIP_MECHANISM:-0}" != "1" ]; then
  echo "=== [E1b] Replay semua proposal B live terbaru ==="
  "$PY" examples/phase6/run_mechanism.py --manifest examples/phase6/manifest.json --output ".runs/phase6-mechanism-${STAMP}" $ALLOW_DIRTY_FLAG
fi

if [ "${PAPER_PERF:-0}" = "1" ]; then
  echo "=== [E2] Benchmark performa profil PAPER ==="
  "$PY" examples/phase6/run_perf.py --profile paper --output ".runs/phase6-perf-paper-${STAMP}" $ALLOW_DIRTY_FLAG
fi

if [ "${FULL_PERF:-0}" = "1" ]; then
  echo "=== [E2] Benchmark performa profil FULL ==="
  "$PY" examples/phase6/run_perf.py --profile full --output ".runs/phase6-perf-full-${STAMP}" $ALLOW_DIRTY_FLAG
fi

if [ "${SKIP_ANALYZE:-0}" != "1" ]; then
  echo "=== Regenerasi Paket Data Paper ==="
  "$PY" examples/phase6/analyze.py --runs-dir .runs --paper-dir examples/phase6/paper
fi
