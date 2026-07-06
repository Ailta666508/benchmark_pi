"""Launch pibench with env from .env file."""
import os
import sys
import subprocess
from pathlib import Path
from dotenv import load_dotenv

PROJECT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT / ".env")

key = os.getenv("DEEPSEEK_API_KEY", "")
base = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")

env = os.environ.copy()
env.update({
    "MODEL_BASE_URL": base,
    "MODEL_API_KEY": key,
    "USER_BASE_URL": base,
    "USER_API_KEY": key,
    "JUDGER_BASE_URL": base,
    "JUDGER_API_KEY": key,
    "PYTHONUTF8": "1",
})

model_id = sys.argv[1] if len(sys.argv) > 1 else "ds-v4-pro"
user_id = sys.argv[2] if len(sys.argv) > 2 else "researcher"

print(f"[launcher] model={model_id} user={user_id}")
sys.stdout.flush()

subprocess.run(
    ["pibench", "--model-id", model_id, "--user-id", user_id],
    cwd=str(PROJECT),
    env=env,
)
