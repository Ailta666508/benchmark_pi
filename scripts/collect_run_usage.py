#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any


AGENT_USAGE_RE = re.compile(
    r"LLM usage provider=(?P<provider>\S+) "
    r"model=(?P<model>\S+) "
    r"api_base=(?P<api_base>\S+) "
    r"prompt_tokens=(?P<prompt_tokens>\d+) "
    r"completion_tokens=(?P<completion_tokens>\d+) "
    r"total_tokens=(?P<total_tokens>\d+) "
    r"elapsed_ms=(?P<elapsed_ms>\d+) "
    r"attempt=(?P<attempt>\d+)"
)
SUMMARY_KV_RE = re.compile(r"(\w+)=([^ ]*)")


def _empty_stats() -> dict[str, int]:
    return {
        "calls": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "api_elapsed_ms": 0,
        "run_elapsed_ms": 0,
    }


def _add_usage(
    stats: dict[str, int],
    *,
    input_tokens: int = 0,
    output_tokens: int = 0,
    total_tokens: int = 0,
    elapsed_ms: int = 0,
    calls: int = 1,
) -> None:
    if total_tokens <= 0 and (input_tokens or output_tokens):
        total_tokens = input_tokens + output_tokens
    stats["calls"] += int(calls)
    stats["input_tokens"] += int(input_tokens)
    stats["output_tokens"] += int(output_tokens)
    stats["total_tokens"] += int(total_tokens)
    stats["api_elapsed_ms"] += int(elapsed_ms)


def _add_run_elapsed(stats: dict[str, int], elapsed_ms: int) -> None:
    stats["run_elapsed_ms"] += int(elapsed_ms)


def _merge_stats(target: dict[str, int], source: dict[str, int]) -> None:
    for key, value in source.items():
        target[key] = int(target.get(key, 0)) + int(value)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    item = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(item, dict):
                    records.append(item)
    except OSError:
        return []
    return records


def _as_int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _path_identity(output_root: Path, path: Path) -> tuple[str, str, str]:
    try:
        parts = path.relative_to(output_root).parts
    except ValueError:
        parts = path.parts
    model_id = parts[0] if len(parts) > 0 else "unknown_model"
    user_id = parts[1] if len(parts) > 1 else "unknown_user"
    task_id = parts[2] if len(parts) > 2 and parts[2] != "run" else ""
    return model_id, user_id, task_id


def _parse_docker_timestamp(value: str) -> datetime | None:
    value = str(value or "").strip()
    if not value or value.startswith("0001-01-01"):
        return None
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    if "." in value:
        head, tail = value.split(".", 1)
        tz_index = max(tail.find("+"), tail.find("-"))
        if tz_index == -1:
            fraction = tail
            tz = ""
        else:
            fraction = tail[:tz_index]
            tz = tail[tz_index:]
        value = f"{head}.{fraction[:6].ljust(6, '0')}{tz}"
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _runtime_elapsed_ms(summary: dict[str, str]) -> int:
    started = _parse_docker_timestamp(summary.get("started_at", ""))
    finished = _parse_docker_timestamp(summary.get("finished_at", ""))
    if not started or not finished:
        return 0
    return max(0, int((finished - started).total_seconds() * 1000))


def _summary_kv(text: str) -> dict[str, str]:
    return {key: value for key, value in SUMMARY_KV_RE.findall(text or "")}


def _ensure(mapping: dict[str, dict[str, int]], key: str) -> dict[str, int]:
    if key not in mapping:
        mapping[key] = _empty_stats()
    return mapping[key]


def _record_usage(
    result: dict[str, Any],
    *,
    source: str,
    component: str,
    model_user: str,
    input_tokens: int,
    output_tokens: int,
    total_tokens: int,
    elapsed_ms: int,
) -> None:
    fields = {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
        "elapsed_ms": elapsed_ms,
    }
    _add_usage(result["totals"], **fields)
    _add_usage(_ensure(result["by_source"], source), **fields)
    _add_usage(_ensure(result["by_component"], component), **fields)
    _add_usage(_ensure(result["by_model_user"], model_user), **fields)


def _collect_bench_llm_calls(output_root: Path, result: dict[str, Any]) -> None:
    for path in sorted(output_root.rglob("*-user.jsonl")):
        result["files"]["bench_llm_files"] += 1
        model_id, user_id, task_id_from_path = _path_identity(output_root, path)
        model_user = f"{model_id}/{user_id}"
        for record in _read_jsonl(path):
            if record.get("record_type") != "llm_call":
                continue
            usage = record.get("usage") if isinstance(record.get("usage"), dict) else {}
            task_id = str(record.get("task_id") or task_id_from_path)
            component = str(record.get("component") or "bench")
            if task_id:
                component = f"{component}:{task_id}"
            _record_usage(
                result,
                source="bench",
                component=component,
                model_user=model_user,
                input_tokens=_as_int(record.get("input_tokens", usage.get("prompt_tokens"))),
                output_tokens=_as_int(record.get("output_tokens", usage.get("completion_tokens"))),
                total_tokens=_as_int(record.get("total_tokens", usage.get("total_tokens"))),
                elapsed_ms=_as_int(record.get("elapsed_ms")),
            )


def _collect_agent_logs(output_root: Path, result: dict[str, Any]) -> None:
    for path in sorted(output_root.rglob("nanobot_gateway.log")):
        result["files"]["agent_log_files"] += 1
        model_id, user_id, _ = _path_identity(output_root, path)
        model_user = f"{model_id}/{user_id}"
        try:
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        for line in lines:
            match = AGENT_USAGE_RE.search(line)
            if not match:
                continue
            groups = match.groupdict()
            _record_usage(
                result,
                source="agent",
                component=f"nanobot:{groups['model']}",
                model_user=model_user,
                input_tokens=_as_int(groups.get("prompt_tokens")),
                output_tokens=_as_int(groups.get("completion_tokens")),
                total_tokens=_as_int(groups.get("total_tokens")),
                elapsed_ms=_as_int(groups.get("elapsed_ms")),
            )


def _collect_runtime_summaries(output_root: Path, result: dict[str, Any]) -> None:
    for path in sorted(output_root.rglob("inspect.summary.log")):
        result["files"]["runtime_summary_files"] += 1
        model_id, user_id, _ = _path_identity(output_root, path)
        model_user = f"{model_id}/{user_id}"
        try:
            text = path.read_text(encoding="utf-8", errors="ignore").strip()
        except OSError:
            continue
        summary = _summary_kv(text)
        elapsed_ms = _runtime_elapsed_ms(summary)
        run_record = {
            "model_id": model_id,
            "user_id": user_id,
            "runtime_dir": str(path.parent),
            "status": summary.get("status", ""),
            "exit_code": _as_int(summary.get("exit_code")),
            "started_at": summary.get("started_at", ""),
            "finished_at": summary.get("finished_at", ""),
            "elapsed_ms": elapsed_ms,
        }
        result["runs"].append(run_record)
        if elapsed_ms:
            _add_run_elapsed(result["totals"], elapsed_ms)
            _add_run_elapsed(_ensure(result["by_model_user"], model_user), elapsed_ms)


def collect_usage(output_root: str | Path) -> dict[str, Any]:
    root = Path(output_root).expanduser().resolve()
    result: dict[str, Any] = {
        "output_root": str(root),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "totals": _empty_stats(),
        "by_source": {},
        "by_component": {},
        "by_model_user": {},
        "runs": [],
        "files": {
            "bench_llm_files": 0,
            "agent_log_files": 0,
            "runtime_summary_files": 0,
        },
    }
    if not root.exists():
        return result

    _collect_bench_llm_calls(root, result)
    _collect_agent_logs(root, result)
    _collect_runtime_summaries(root, result)
    return result


def _format_ms(ms: int) -> str:
    seconds = int(ms) / 1000.0
    if seconds < 60:
        return f"{seconds:.2f}s"
    minutes, rem = divmod(seconds, 60)
    return f"{int(minutes)}m{rem:04.1f}s"


def print_summary(result: dict[str, Any]) -> None:
    totals = result["totals"]
    print(f"output_root: {result['output_root']}")
    print(
        "total: "
        f"calls={totals['calls']} "
        f"input_tokens={totals['input_tokens']} "
        f"output_tokens={totals['output_tokens']} "
        f"total_tokens={totals['total_tokens']} "
        f"api_elapsed={_format_ms(totals['api_elapsed_ms'])} "
        f"run_elapsed={_format_ms(totals['run_elapsed_ms'])}"
    )
    for source, stats in sorted(result["by_source"].items()):
        print(
            f"source[{source}]: "
            f"calls={stats['calls']} "
            f"input_tokens={stats['input_tokens']} "
            f"output_tokens={stats['output_tokens']} "
            f"total_tokens={stats['total_tokens']} "
            f"api_elapsed={_format_ms(stats['api_elapsed_ms'])}"
        )
    for model_user, stats in sorted(result["by_model_user"].items()):
        print(
            f"model_user[{model_user}]: "
            f"calls={stats['calls']} "
            f"input_tokens={stats['input_tokens']} "
            f"output_tokens={stats['output_tokens']} "
            f"total_tokens={stats['total_tokens']} "
            f"api_elapsed={_format_ms(stats['api_elapsed_ms'])} "
            f"run_elapsed={_format_ms(stats['run_elapsed_ms'])}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect Pi-Bench token usage and elapsed time from outputs.")
    parser.add_argument("--output-root", default="outputs", help="Pi-Bench output directory.")
    parser.add_argument("--json-out", default="", help="Optional JSON summary path.")
    parser.add_argument("--print-json", action="store_true", help="Print the full JSON summary.")
    args = parser.parse_args()

    result = collect_usage(args.output_root)
    if args.json_out:
        out_path = Path(args.json_out).expanduser()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote: {out_path}")
    if args.print_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print_summary(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
