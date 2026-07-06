from __future__ import annotations

import asyncio
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "third_party" / "nanobot"))

from nanobot.agent.context import ContextBuilder
from nanobot.agent.external_memory import ExternalMemoryManager


async def main() -> None:
    with tempfile.TemporaryDirectory(prefix="pibench-memory-smoke-") as tmp:
        workspace = Path(tmp)
        manager = ExternalMemoryManager.from_config(
            {
                "enabled": True,
                "provider": "jsonl",
                "namespace": "smoke",
                "user_id": "researcher",
                "top_k": 3,
                "base_dir": str(workspace / "external_memory"),
            },
            workspace=workspace,
        )
        assert manager is not None

        await manager.add_messages(
            [
                {"role": "user", "content": "My Pi-Bench smoke-test preference is pistachio."},
                {"role": "assistant", "content": "Noted."},
            ],
            session_key="test:researcher",
            channel="test",
            chat_id="researcher_task_001",
        )
        context = manager.render_context("Which preference mentions pistachio?")
        assert "pistachio" in context

        messages = ContextBuilder(workspace, external_memory=manager).build_messages(
            history=[],
            current_message="Please recall the pistachio preference.",
            channel="test",
            chat_id="researcher_task_001",
        )
        assert messages[0]["role"] == "system"
        assert "External Memory" in messages[0]["content"]
        assert "pistachio" in messages[0]["content"]

    print("[smoke] external memory injection/write path ok")


if __name__ == "__main__":
    asyncio.run(main())
