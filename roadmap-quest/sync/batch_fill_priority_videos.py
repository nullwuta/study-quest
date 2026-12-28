#!/usr/bin/env python3
"""Pré-preenche vídeos YT nos mapas prioritários (career-order) via fill_missing_videos."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sync"))

from curate_catalog_si import fill_missing_videos, needs_video_fill, video_coverage  # noqa: E402

ORDER = ROOT / "data" / "career-order.json"
OUT = ROOT / "data" / "catalog-content"


def targets(limit: int | None) -> list[str]:
    order = json.loads(ORDER.read_text(encoding="utf-8"))
    pri = list(order.get("priority") or [])
    out: list[str] = []
    for slug in pri:
        path = OUT / f"{slug}.json"
        if not path.exists():
            continue
        pack = json.loads(path.read_text(encoding="utf-8"))
        if needs_video_fill(pack):
            out.append(slug)
        if limit and len(out) >= limit:
            break
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit-slugs", type=int, default=12)
    ap.add_argument("--video-limit", type=int, default=60)
    ap.add_argument("--slug", type=str, default="")
    args = ap.parse_args()

    slugs = [args.slug] if args.slug else targets(args.limit_slugs)
    print(f"fill targets={len(slugs)}: {', '.join(slugs)}", flush=True)
    for i, slug in enumerate(slugs, 1):
        print(f"\n[{i}/{len(slugs)}] {slug}", flush=True)
        r = fill_missing_videos(slug, video_limit=args.video_limit)
        print(json.dumps(r, ensure_ascii=False), flush=True)
        path = OUT / f"{slug}.json"
        if path.exists():
            pack = json.loads(path.read_text(encoding="utf-8"))
            print(f"  coverage={video_coverage(pack):.0%}", flush=True)


if __name__ == "__main__":
    main()
