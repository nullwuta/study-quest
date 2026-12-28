#!/usr/bin/env python3
"""Completa vídeos do catálogo até 85% em cada mapa, ou até a busca parar de achar."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sync"))

from curate_catalog_si import fill_missing_videos, video_coverage  # noqa: E402

CONTENT = ROOT / "data" / "catalog-content"
ORDER = ROOT / "data" / "career-order.json"
STATUS = ROOT / "data" / "catalog-fill-progress.json"


def slugs() -> list[str]:
    priority = []
    if ORDER.exists():
        priority = list(json.loads(ORDER.read_text(encoding="utf-8")).get("priority") or [])
    all_slugs = [p.stem for p in CONTENT.glob("*.json")]
    return [s for s in priority if s in all_slugs] + [s for s in all_slugs if s not in priority]


def coverage_report() -> dict:
    maps = 0
    ok = 0
    missing = 0
    nodes = 0
    for path in CONTENT.glob("*.json"):
        pack = json.loads(path.read_text(encoding="utf-8"))
        bag = pack.get("nodes") or {}
        if not bag:
            continue
        maps += 1
        nodes += len(bag)
        missing += sum(1 for n in bag.values() if not (n.get("videos") or []))
        if video_coverage(pack) >= 0.85:
            ok += 1
    return {"maps": maps, "ok": ok, "nodes": nodes, "missing": missing}


def main() -> None:
    queue = []
    for slug in slugs():
        pack = json.loads((CONTENT / f"{slug}.json").read_text(encoding="utf-8"))
        if video_coverage(pack) < 0.85:
            queue.append(slug)
    print(f"fill start · {len(queue)} mapas · {coverage_report()}", flush=True)
    for i, slug in enumerate(queue, 1):
        stagnant = 0
        while True:
            pack = json.loads((CONTENT / f"{slug}.json").read_text(encoding="utf-8"))
            before = video_coverage(pack)
            if before >= 0.85:
                break
            result = fill_missing_videos(slug, video_limit=40)
            pack = json.loads((CONTENT / f"{slug}.json").read_text(encoding="utf-8"))
            after = video_coverage(pack)
            print(
                f"{i}/{len(queue)} {slug} {before:.0%} -> {after:.0%} filled={result.get('filled')}",
                flush=True,
            )
            if after <= before + 0.001:
                stagnant += 1
            else:
                stagnant = 0
            if stagnant >= 2 or result.get("filled") == 0:
                break
            STATUS.write_text(
                json.dumps({"slug": slug, **coverage_report()}, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        STATUS.write_text(json.dumps({"slug": slug, **coverage_report()}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"fill done · {coverage_report()}", flush=True)


if __name__ == "__main__":
    main()
