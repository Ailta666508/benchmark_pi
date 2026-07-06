#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


@dataclass(frozen=True)
class PersonaScore:
    output_root: Path
    model_id: str
    user_id: str
    generated_at: str
    checklist: float | None
    proactiveness: float | None
    overall: float | None
    task_count: int | None
    checklist_task_count: int | None
    proactiveness_task_count: int | None
    result_count: int
    html_path: Path | None
    score_path: Path

    @property
    def key(self) -> str:
        return f"{self.output_root.name}/{self.model_id}/{self.user_id}/{self.generated_at}"


def _load_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _as_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _as_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _latest_result(persona_dir: Path) -> tuple[Path, dict[str, Any], int] | None:
    result_paths = sorted(persona_dir.glob("*/eval/results/*_result.json"))
    best: tuple[Path, dict[str, Any]] | None = None
    best_key: tuple[str, float, str] | None = None
    for path in result_paths:
        data = _load_json(path)
        if not data:
            continue
        generated_at = str(data.get("generated_at") or "")
        key = (generated_at, path.stat().st_mtime, str(path))
        if best_key is None or key > best_key:
            best = (path, data)
            best_key = key
    if best is None:
        return None
    return best[0], best[1], len(result_paths)


def _html_path(persona_dir: Path, model_id: str, user_id: str) -> Path | None:
    preferred = persona_dir / f"{model_id}-{user_id}.html"
    if preferred.exists():
        return preferred
    htmls = sorted(persona_dir.glob("*.html"))
    return htmls[-1] if htmls else None


def iter_scores(output_roots: Iterable[Path]) -> list[PersonaScore]:
    scores: list[PersonaScore] = []
    for root in output_roots:
        if not root.exists():
            continue
        for model_dir in sorted(p for p in root.iterdir() if p.is_dir()):
            model_id = model_dir.name
            for persona_dir in sorted(p for p in model_dir.iterdir() if p.is_dir()):
                if persona_dir.name == "reconstructed_trace_logs":
                    continue
                latest = _latest_result(persona_dir)
                if latest is None:
                    continue
                score_path, data, result_count = latest
                user_id = str(data.get("user_id") or persona_dir.name)
                model_id_from_result = str(data.get("agent_id") or model_id)
                scores.append(
                    PersonaScore(
                        output_root=root,
                        model_id=model_id_from_result,
                        user_id=user_id,
                        generated_at=str(data.get("generated_at") or ""),
                        checklist=_as_float(data.get("overall_checklist_average_score")),
                        proactiveness=_as_float(data.get("overall_proactiveness_average_score")),
                        overall=_as_float(data.get("overall_average_score")),
                        task_count=_as_int(data.get("task_count")),
                        checklist_task_count=_as_int(data.get("checklist_task_count")),
                        proactiveness_task_count=_as_int(data.get("proactiveness_task_count")),
                        result_count=result_count,
                        html_path=_html_path(persona_dir, model_id_from_result, user_id),
                        score_path=score_path,
                    )
                )
    return sorted(scores, key=lambda item: (item.output_root.name, item.model_id, item.user_id))


def _fmt_score(value: float | None) -> str:
    return "NA" if value is None else f"{value:.3f}"


def _print_table(scores: list[PersonaScore]) -> None:
    if not scores:
        print("no completed persona scores found")
        return
    headers = [
        "output",
        "model",
        "persona",
        "generated_at",
        "html",
        "CHECKLIST",
        "PROACTIVENESS",
        "results",
        "score_path",
    ]
    rows = []
    for score in scores:
        rows.append(
            [
                score.output_root.name,
                score.model_id,
                score.user_id,
                score.generated_at,
                "yes" if score.html_path else "no",
                _fmt_score(score.checklist),
                _fmt_score(score.proactiveness),
                f"{score.result_count}/{score.task_count or '?'}",
                str(score.score_path),
            ]
        )
    widths = [len(header) for header in headers]
    for row in rows:
        widths = [max(width, len(cell)) for width, cell in zip(widths, row)]
    print(" | ".join(header.ljust(width) for header, width in zip(headers, widths)))
    print("-+-".join("-" * width for width in widths))
    for row in rows:
        print(" | ".join(cell.ljust(width) for cell, width in zip(row, widths)))


def _load_seen(path: Path | None) -> set[str]:
    if path is None or not path.exists():
        return set()
    seen: set[str] = set()
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                seen.add(line.strip())
    except OSError:
        return set()
    return seen


def _save_seen(path: Path | None, seen: set[str]) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(sorted(seen)) + ("\n" if seen else ""), encoding="utf-8")


def _print_new(scores: list[PersonaScore], seen: set[str]) -> bool:
    emitted = False
    for score in scores:
        if score.key in seen:
            continue
        print(
            "completed "
            f"output={score.output_root.name} "
            f"model={score.model_id} "
            f"persona={score.user_id} "
            f"generated_at={score.generated_at} "
            f"html={'yes' if score.html_path else 'no'} "
            f"CHECKLIST={_fmt_score(score.checklist)} "
            f"PROACTIVENESS={_fmt_score(score.proactiveness)} "
            f"results={score.result_count}/{score.task_count or '?'} "
            f"score_path={score.score_path}"
        )
        seen.add(score.key)
        emitted = True
    return emitted


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Report per-persona Pi-Bench CHECKLIST and PROACTIVENESS scores from existing result files."
    )
    parser.add_argument("--output-root", action="append", required=True, help="Pi-Bench output root. Repeatable.")
    parser.add_argument("--watch", action="store_true", help="Keep scanning and print newly completed personas.")
    parser.add_argument("--interval", type=float, default=60.0, help="Watch interval in seconds.")
    parser.add_argument("--state-file", type=Path, help="Seen-key file for --watch/--emit-new.")
    parser.add_argument("--emit-new", action="store_true", help="Only print completed personas not present in state file.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    output_roots = [Path(value).resolve() for value in args.output_root]
    seen = _load_seen(args.state_file)

    while True:
        scores = iter_scores(output_roots)
        if args.watch or args.emit_new:
            changed = _print_new(scores, seen)
            if changed:
                _save_seen(args.state_file, seen)
        else:
            _print_table(scores)
        if not args.watch:
            return 0
        time.sleep(max(1.0, args.interval))


if __name__ == "__main__":
    raise SystemExit(main())
