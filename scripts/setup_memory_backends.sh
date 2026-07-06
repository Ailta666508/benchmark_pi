#!/usr/bin/env bash
set -euo pipefail

python -m pip install -e .
python -m pip install -e third_party/nanobot

# Mem0 OSS. The qdrant-client dependency is included by mem0ai.
python -m pip install "mem0ai>=2.0.11"

# LightMem pins openai==2.3.0 upstream, while this Pi-Bench/NanoBot checkout
# requires openai>=2.8.0. Install LightMem without deps, then install the
# runtime deps we use explicitly and keep the newer OpenAI SDK.
python -m pip install \
  "torch==2.8.0" \
  "transformers==4.57.0" \
  "sentence-transformers==5.1.1" \
  "accelerate==1.10.1" \
  "llmlingua==0.2.2" \
  "qdrant-client==1.15.1" \
  "tiktoken==0.12.0" \
  "rank-bm25>=0.2.2"
python -m pip install --no-deps "https://github.com/zjunlp/LightMem/archive/refs/heads/main.zip"
python -m pip install "openai>=2.8.0"
