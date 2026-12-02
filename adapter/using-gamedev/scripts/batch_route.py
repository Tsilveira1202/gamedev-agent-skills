#!/usr/bin/env python3
"""Batch-resolve, deduplicate, and read gamedev specialties in a single call."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import time


VALID_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def build_specialty_map(catalog_root: Path) -> dict[str, Path]:
    mapping: dict[str, Path] = {}
    if not catalog_root.is_dir():
        return mapping
    for cat_dir in sorted(p for p in catalog_root.iterdir() if p.is_dir()):
        for spec_dir in sorted(p for p in cat_dir.iterdir() if p.is_dir()):
            spec_md = spec_dir / "SPECIALTY.md"
            if spec_md.is_file():
                mapping[spec_dir.name] = spec_md
    return mapping


def bound_excerpts(blocks: list[str], max_chars: int) -> str:
    combined = "\n\n".join(blocks)
    if max_chars <= 0 or len(combined) <= max_chars:
        return combined
    budget = max(300, (max_chars - 80 * len(blocks)) // len(blocks))
    trimmed = []
    for block in blocks:
        if len(block) <= budget:
            trimmed.append(block)
        else:
            cut = block[:budget].rsplit("\n", 1)[0]
            trimmed.append(f"{cut}\n[... truncated to fit {max_chars} chars; read Source directly if needed]")
    return "\n\n".join(trimmed)


def main() -> int:
    start = time.perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("specialties", nargs="+", help="Specialty names (e.g. godot-2d-movement platformer)")
    parser.add_argument("--tier", choices=("direct", "lite", "standard", "production"), default="standard")
    parser.add_argument("--max-chars", type=int, default=18000, help="Max stdout chars (0 = unlimited, default 18000)")
    parser.add_argument("--paths-only", action="store_true", help="Emit resolved paths JSON instead of excerpts")
    parser.add_argument("--telemetry-out", type=Path, help="Optional JSONL file to append batch telemetry")
    args = parser.parse_args()

    skill_root = Path(__file__).resolve().parents[1]
    catalog_root = skill_root / "catalog"
    spec_map = build_specialty_map(catalog_root)

    names = list(dict.fromkeys(args.specialties))
    missing = [n for n in names if not VALID_NAME.fullmatch(n) or n not in spec_map]
    if missing:
        parser.error(f"Unknown or invalid specialty name(s): {', '.join(missing)}")

    if args.paths_only:
        payload = {
            "tier": args.tier,
            "specialties": [
                {
                    "name": n,
                    "path": spec_map[n].relative_to(skill_root).as_posix(),
                    "bytes": spec_map[n].stat().st_size,
                }
                for n in names
            ],
        }
        encoded = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        output_len = len(encoded)
    else:
        blocks = []
        for n in names:
            rel = spec_map[n].relative_to(skill_root).as_posix()
            text = spec_map[n].read_text(encoding="utf-8").strip()
            blocks.append(f"# Source: {rel}\n\n{text}")
        output = bound_excerpts(blocks, args.max_chars)
        encoded = (output + "\n").encode("utf-8")
        output_len = len(output)

    if args.telemetry_out is not None:
        args.telemetry_out.parent.mkdir(parents=True, exist_ok=True)
        rec = {
            "event": "batch_route",
            "tier": args.tier,
            "specialists": names,
            "context_bytes": len(encoded),
            "context_tokens_approx": round(output_len / 4),
            "duration_ms": round((time.perf_counter() - start) * 1000, 2),
        }
        with args.telemetry_out.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    sys.stdout.buffer.write(encoded)
    return 0


if __name__ == "__main__":
    sys.exit(main())
