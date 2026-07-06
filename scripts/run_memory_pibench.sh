#!/usr/bin/env bash
set -euo pipefail

PIBENCH_IMAGE_OVERRIDE="${PIBENCH_IMAGE:-}"
BRAVE_SEARCH_API_KEY_OVERRIDE="${BRAVE_SEARCH_API_KEY:-}"
LIGHTMEM_LLMLINGUA_MODEL_PATH_OVERRIDE="${LIGHTMEM_LLMLINGUA_MODEL_PATH:-}"

set -a
source "$(dirname "$0")/../.env" 2>/dev/null || true
set +a

if [[ -n "${PIBENCH_IMAGE_OVERRIDE}" ]]; then
  export PIBENCH_IMAGE="${PIBENCH_IMAGE_OVERRIDE}"
fi
if [[ -n "${BRAVE_SEARCH_API_KEY_OVERRIDE}" ]]; then
  export BRAVE_SEARCH_API_KEY="${BRAVE_SEARCH_API_KEY_OVERRIDE}"
fi
if [[ -n "${LIGHTMEM_LLMLINGUA_MODEL_PATH_OVERRIDE}" ]]; then
  export LIGHTMEM_LLMLINGUA_MODEL_PATH="${LIGHTMEM_LLMLINGUA_MODEL_PATH_OVERRIDE}"
fi

export QWEN_BASE_URL="${QWEN_BASE_URL:-https://dashscope.aliyuncs.com/compatible-mode/v1}"
export OPENAI_BASE_URL="${OPENAI_BASE_URL:-https://api.openai.com/v1}"
export MEMORY_LLM_MODEL="${MEMORY_LLM_MODEL:-gpt-5-mini}"
export MEMORY_LLM_BASE_URL="${MEMORY_LLM_BASE_URL:-${OPENAI_BASE_URL}}"
export MEMORY_LLM_API_KEY="${MEMORY_LLM_API_KEY:-${OPENAI_API_KEY:-}}"
export MEMORY_EMBEDDING_MODEL="${MEMORY_EMBEDDING_MODEL:-text-embedding-3-small}"
export MEMORY_EMBEDDING_BASE_URL="${MEMORY_EMBEDDING_BASE_URL:-${OPENAI_BASE_URL}}"
export MEMORY_EMBEDDING_API_KEY="${MEMORY_EMBEDDING_API_KEY:-${OPENAI_API_KEY:-}}"
export LIGHTMEM_LLMLINGUA_MODEL_PATH="${LIGHTMEM_LLMLINGUA_MODEL_PATH:-models/lightmem/prajjwal1-bert-tiny}"
export MEM0_TELEMETRY="${MEM0_TELEMETRY:-False}"
export POSTHOG_DISABLED="${POSTHOG_DISABLED:-true}"
export PYTHONUTF8=1

MODEL_IDS="${1:-qwen3-8b.mem0,gpt-5-mini.mem0,qwen3-8b.lightmem,gpt-5-mini.lightmem}"
USER_IDS="${2:-researcher}"
shift 2 2>/dev/null || true

IMAGE="${PIBENCH_IMAGE:-zzzhr97/pi-bench:latest}"
OUTPUT_ROOT="${PIBENCH_OUTPUT_ROOT:-outputs}"
PYTHON_BIN="${PYTHON:-python3}"
previous_arg=""
for arg in "$@"; do
  if [[ "${previous_arg}" == "--output-dir" ]]; then
    OUTPUT_ROOT="${arg}"
    break
  fi
  if [[ "${arg}" == --output-dir=* ]]; then
    OUTPUT_ROOT="${arg#--output-dir=}"
  fi
  previous_arg="${arg}"
done

echo "[run_memory_pibench] image=${IMAGE}"
echo "[run_memory_pibench] models=${MODEL_IDS}"
echo "[run_memory_pibench] users=${USER_IDS}"
echo "[run_memory_pibench] usage_output=${OUTPUT_ROOT}/usage_summary.json"

if command -v pibench >/dev/null 2>&1; then
  launcher=(pibench)
else
  launcher=("${PYTHON_BIN}" -m src.docker_launcher)
fi

set +e
"${launcher[@]}" \
  --image "${IMAGE}" \
  --model-id "${MODEL_IDS}" \
  --user-id "${USER_IDS}" \
  "$@"
status=$?
set -e

"${PYTHON_BIN}" "$(dirname "$0")/collect_run_usage.py" \
  --output-root "${OUTPUT_ROOT}" \
  --json-out "${OUTPUT_ROOT}/usage_summary.json" || true

exit "${status}"
