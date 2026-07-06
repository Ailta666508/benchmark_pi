#!/usr/bin/env bash
set -euo pipefail

MODELS="${1:-qwen3-8b.mem0,gpt-5-mini.mem0,qwen3-8b.lightmem,gpt-5-mini.lightmem}"
USERS="${2:-researcher,marketer,pharmacist,law_trainee,Financier}"
shift 2 2>/dev/null || true

OUTPUT_ROOT="${PIBENCH_OUTPUT_ROOT:-outputs-full-memory}"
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

IFS=',' read -r -a user_list <<< "${USERS}"

echo "[run_memory_full_sequential] models=${MODELS}"
echo "[run_memory_full_sequential] users=${USERS}"
echo "[run_memory_full_sequential] output=${OUTPUT_ROOT}"

for user in "${user_list[@]}"; do
  user="$(echo "${user}" | xargs)"
  if [[ -z "${user}" ]]; then
    continue
  fi
  echo "[run_memory_full_sequential] starting user=${user}"
  bash "$(dirname "$0")/run_memory_pibench.sh" \
    "${MODELS}" \
    "${user}" \
    --output-dir "${OUTPUT_ROOT}" \
    --rerun-failed \
    --remove-container \
    "$@"
  echo "[run_memory_full_sequential] finished user=${user}"
done

"${PYTHON_BIN}" "$(dirname "$0")/collect_run_usage.py" \
  --output-root "${OUTPUT_ROOT}" \
  --json-out "${OUTPUT_ROOT}/usage_summary.json" || true
