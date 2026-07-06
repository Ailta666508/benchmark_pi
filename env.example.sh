export MODEL_BASE_URL=""
export MODEL_API_KEY=""
export USER_BASE_URL=""
export USER_API_KEY=""
export JUDGER_BASE_URL=""
export JUDGER_API_KEY=""
export BRAVE_SEARCH_API_KEY=""

# Memory-backend benchmark configs use these provider-specific variables.
# If one OpenAI-compatible gateway token covers GPT, Qwen, and embeddings,
# reuse it below by setting the same base URL and API key.
export QWEN_BASE_URL="https://dashscope.aliyuncs.com/compatible-mode/v1"
export QWEN_API_KEY=""
export OPENAI_BASE_URL="https://api.openai.com/v1"
export OPENAI_API_KEY=""

# Used by mem0 and LightMem for memory extraction/summarization.
export MEMORY_LLM_MODEL="gpt-5-mini"
export MEMORY_LLM_BASE_URL="${OPENAI_BASE_URL}"
export MEMORY_LLM_API_KEY="${OPENAI_API_KEY}"

# Used by mem0 and LightMem vector retrieval.
export MEMORY_EMBEDDING_MODEL="text-embedding-3-small"
export MEMORY_EMBEDDING_BASE_URL="${OPENAI_BASE_URL}"
export MEMORY_EMBEDDING_API_KEY="${OPENAI_API_KEY}"

# Optional for LightMem configs. Defaults to a local tiny BERT model path.
# Download it once with:
# python3 scripts/download_lightmem_model.py
# For closer-to-upstream full runs, point this to a pre-downloaded:
# /models/llmlingua-2-bert-base-multilingual-cased-meetingbank
export LIGHTMEM_LLMLINGUA_MODEL_PATH="models/lightmem/prajjwal1-bert-tiny"

# Optional: use a custom image that already contains mem0/lightmem deps.
# Build with: docker build -f docker/Dockerfile.memory -t pibench-memory:latest .
export PIBENCH_IMAGE="pibench-memory:latest"
