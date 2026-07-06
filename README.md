# Pi-Bench Memory Benchmark Runner

This repository is a clean snapshot of the scripts and source code used to run
Pi-Bench with two memory backends:

- `mem0` entity memory
- `lightmem`

The tested model configs are:

- `config/models/gpt-5-mini.mem0.yaml`
- `config/models/gpt-5-mini.lightmem.yaml`
- `config/models/qwen3-8b.mem0.yaml`
- `config/models/qwen3-8b.lightmem.yaml`

Secrets, `.env` files, model caches, third-party checkouts, and benchmark output
directories are intentionally excluded.

## Main Entry Points

- `scripts/run_memory_full_sequential.sh`
  Runs all memory benchmark configs across the configured personas.
- `scripts/run_memory_pibench.sh`
  Runs one memory benchmark config/persona subset.
- `scripts/entrypoint.sh`
  Docker/container entrypoint used by the Pi-Bench image.
- `scripts/smoke_memory_backends.py`
  Lightweight smoke check for mem0/lightmem initialization.
- `scripts/download_lightmem_model.py`
  Pre-downloads the LightMem LLMLingua model so runtime does not download it per task.
- `scripts/collect_run_usage.py`
  Collects input tokens, output tokens, elapsed time, and call statistics from run outputs.
- `scripts/report_persona_scores.py`
  Reads evaluation JSON results and prints checklist/proactiveness summary metrics.
- `scripts/trace_viewer.py`
  Generates the HTML trace report.

## Environment

Set environment variables locally before running. Do not commit real keys.

Required model variables:

```bash
export OPENAI_BASE_URL="..."
export OPENAI_API_KEY="..."
export QWEN_BASE_URL="..."
export QWEN_API_KEY="..."
```

Required memory backend variables:

```bash
export MEMORY_LLM_MODEL="..."
export MEMORY_LLM_BASE_URL="..."
export MEMORY_LLM_API_KEY="..."
export MEMORY_EMBEDDING_MODEL="..."
export MEMORY_EMBEDDING_BASE_URL="..."
export MEMORY_EMBEDDING_API_KEY="..."
export LIGHTMEM_LLMLINGUA_MODEL_PATH="/path/to/local/llmlingua-2"
```

`tools.brave_search_api_key` is blank in the memory configs because this run uses
the open-source mem0 entity setup and does not require Brave Search.

## Docker

The memory benchmark is designed to run in the Pi-Bench Docker image, with this
repository mounted into the container. The memory-specific Dockerfile is kept at:

```text
docker/Dockerfile.memory
```

Typical flow:

```bash
python scripts/download_lightmem_model.py
bash scripts/run_memory_pibench.sh config/models/gpt-5-mini.lightmem.yaml researcher outputs-smoke
bash scripts/run_memory_full_sequential.sh outputs-full-memory
```

After a run, inspect:

```bash
python scripts/collect_run_usage.py outputs-full-memory
python scripts/report_persona_scores.py outputs-full-memory
```

Generated HTML reports are written under each run's `eval/results/` directory when
evaluation completes successfully.
