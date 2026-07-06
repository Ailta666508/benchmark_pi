#!/usr/bin/env bash
# Run Pi-Bench with DeepSeek API from .env
set -a
source "$(dirname "$0")/../.env" 2>/dev/null || true
set +a

export MODEL_BASE_URL="${MODEL_BASE_URL:-https://api.deepseek.com}"
export MODEL_API_KEY="${MODEL_API_KEY:-${DEEPSEEK_API_KEY}}"
export USER_BASE_URL="${USER_BASE_URL:-https://api.deepseek.com}"
export USER_API_KEY="${USER_API_KEY:-${DEEPSEEK_API_KEY}}"
export JUDGER_BASE_URL="${JUDGER_BASE_URL:-https://api.deepseek.com}"
export JUDGER_API_KEY="${JUDGER_API_KEY:-${DEEPSEEK_API_KEY}}"
export PYTHONUTF8=1

MODEL_ID="${1:-ds-v4-pro}"
USER_ID="${2:-researcher}"

echo "[run_pibench] model=$MODEL_ID user=$USER_ID"
echo "[run_pibench] MODEL_BASE_URL=$MODEL_BASE_URL"
echo "[run_pibench] MODEL_API_KEY=${MODEL_API_KEY:0:8}..."

pibench --model-id "$MODEL_ID" --user-id "$USER_ID"
