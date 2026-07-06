#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def _safe_model_id(raw: str) -> str:
    return raw.replace("/", "_")


def _history_stem(path: Path, suffix: str) -> str:
    marker = f"-{suffix}.jsonl"
    if not path.name.endswith(marker):
        raise ValueError(f"unexpected history filename for suffix {suffix!r}: {path}")
    return path.name[: -len(marker)]


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, raw in enumerate(handle, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid json in {path}:{line_number}: {exc}") from exc
            if not isinstance(payload, dict):
                raise ValueError(f"expected object in {path}:{line_number}")
            rows.append(payload)
    return rows


def _is_success_log(path: Path, task_id: str) -> bool:
    try:
        rows = _read_jsonl(path)
    except (OSError, ValueError):
        return False
    for row in rows:
        if row.get("record_type") != "log":
            continue
        if str(row.get("task_id") or "") != task_id:
            continue
        message = str(row.get("message") or "")
        if "Task finished" in message and f"task_id={task_id}" in message and "status=SUCCESS" in message:
            return True
    return False


def _latest_success_history_file(history_dir: Path, task_id: str, suffix: str) -> Path:
    log_paths = sorted(path for path in history_dir.glob("*-log.jsonl") if path.is_file())
    if not log_paths:
        raise FileNotFoundError(f"missing *-log.jsonl under {history_dir}")

    for log_path in reversed(log_paths):
        if not _is_success_log(log_path, task_id):
            continue
        stem = _history_stem(log_path, "log")
        target = history_dir / f"{stem}-{suffix}.jsonl"
        if target.is_file():
            return target
        raise FileNotFoundError(f"success log has no matching *-{suffix}.jsonl: {target}")

    raise FileNotFoundError(f"no SUCCESS history log found for {task_id} under {history_dir}")


def _as_message(row: dict[str, Any]) -> dict[str, Any]:
    message: dict[str, Any] = {
        "role": str(row.get("role") or ""),
        "content": row.get("message", ""),
    }
    metadata = row.get("metadata")
    if isinstance(metadata, dict):
        message["metadata"] = metadata
    return message


def _timestamp(row: dict[str, Any], fallback: str) -> str:
    value = row.get("timestamp_iso")
    if isinstance(value, str) and value.strip():
        return value.strip()
    return fallback


def _turn_payload(
    *,
    model_id: str,
    user_id: str,
    task_id: str,
    session_timestamp: str,
    turn_index: int,
    rows: list[dict[str, Any]],
    user_row: dict[str, Any],
    assistant_row: dict[str, Any],
) -> dict[str, Any]:
    messages = [_as_message(row) for row in rows]
    return {
        "session_key": f"test_bench:{task_id}",
        "session_started_at": _timestamp(rows[0], session_timestamp) if rows else session_timestamp,
        "channel": "test_bench",
        "chat_id": task_id,
        "input": user_row.get("message", ""),
        "sender_id": user_id,
        "model": model_id,
        "llm_steps": [],
        "tool_steps": [],
        "output": assistant_row.get("message", ""),
        "iterations": 1,
        "tools_used": [],
        "error": None,
        "messages": messages,
        "reconstructed_from_history": True,
        "reconstructed_turn_index": turn_index,
    }


def reconstruct_task(
    *,
    output_root: Path,
    trace_logs_dir: Path,
    model_id: str,
    user_id: str,
    task_id: str,
    session_timestamp: str,
    overwrite: bool,
) -> tuple[int, Path]:
    history_dir = output_root / _safe_model_id(model_id) / user_id / task_id / "history"
    messages_path = _latest_success_history_file(history_dir, task_id, "messages")
    rows = _read_jsonl(messages_path)
    if not rows:
        raise ValueError(f"empty messages history: {messages_path}")

    task_trace_dir = trace_logs_dir / _safe_model_id(model_id) / user_id / task_id / session_timestamp
    if task_trace_dir.exists():
        if not overwrite:
            raise FileExistsError(f"trace output already exists: {task_trace_dir}")
        for path in task_trace_dir.glob("turn_*.json"):
            path.unlink()
    task_trace_dir.mkdir(parents=True, exist_ok=True)

    turn_count = 0
    last_user_row: dict[str, Any] | None = None
    for idx, row in enumerate(rows):
        role = str(row.get("role") or "")
        if role == "user":
            last_user_row = row
            continue
        if role != "assistant" or last_user_row is None:
            continue
        turn_count += 1
        payload = _turn_payload(
            model_id=model_id,
            user_id=user_id,
            task_id=task_id,
            session_timestamp=session_timestamp,
            turn_index=turn_count,
            rows=rows[: idx + 1],
            user_row=last_user_row,
            assistant_row=row,
        )
        out_path = task_trace_dir / f"turn_{turn_count:06d}.json"
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if turn_count == 0:
        raise ValueError(f"no assistant turns found in {messages_path}")
    return turn_count, messages_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Reconstruct nanobot trace logs from Pi-Bench history JSONL.")
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--trace-logs-dir", type=Path, required=True)
    parser.add_argument("--model-id", required=True)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--session-timestamp", required=True)
    parser.add_argument("--task-id", action="append", default=None)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    user_root = args.output_root / _safe_model_id(args.model_id) / args.user_id
    if args.task_id:
        task_ids = args.task_id
    else:
        task_ids = sorted(path.name for path in user_root.iterdir() if path.is_dir() and path.name != "run")
    total_turns = 0
    for task_id in task_ids:
        turns, messages_path = reconstruct_task(
            output_root=args.output_root,
            trace_logs_dir=args.trace_logs_dir,
            model_id=args.model_id,
            user_id=args.user_id,
            task_id=task_id,
            session_timestamp=args.session_timestamp,
            overwrite=args.overwrite,
        )
        total_turns += turns
        print(f"{task_id}: reconstructed {turns} turn(s) source={messages_path}")
    print(f"total_turns={total_turns} tasks={len(task_ids)} trace_logs_dir={args.trace_logs_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
