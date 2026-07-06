#!/usr/bin/env python3
"""Download the LightMem topic-segmenter model into a local directory."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


DEFAULT_MODEL_ID = "prajjwal1/bert-tiny"
DEFAULT_OUTPUT = Path("models/lightmem/prajjwal1-bert-tiny")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-id", default=DEFAULT_MODEL_ID)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    output_dir = args.output_dir.expanduser()
    output_dir.mkdir(parents=True, exist_ok=True)

    from transformers import AutoModel, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(args.model_id)
    model = AutoModel.from_pretrained(args.model_id)
    tokenizer.save_pretrained(output_dir)
    model.save_pretrained(output_dir)

    manifest = {
        "model_id": args.model_id,
        "output_dir": str(output_dir),
        "note": "Local LightMem topic-segmenter model; Docker benchmark runs mount this path read-only.",
    }
    (output_dir / "pibench_lightmem_model.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"saved LightMem segmenter model: {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
