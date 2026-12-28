#!/usr/bin/env python3
"""Baixa lista oficial de roadmaps e grava data/roadmap-catalog.json ordenado."""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORDER_PATH = ROOT / "data" / "career-order.json"
OUT = ROOT / "data" / "roadmap-catalog.json"
CACHE_DIR = ROOT / "data" / "roadmaps" / "catalog"
LIST_URL = "https://roadmap.sh/api/v1-list-official-roadmaps"
UA = "StudyQuest/1.0"


def fetch_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as resp:
        return json.load(resp)


def title_of(item: dict) -> str:
    t = item.get("title")
    if isinstance(t, dict):
        return t.get("page") or t.get("card") or item.get("slug") or ""
    return str(t or item.get("slug") or "")


def main() -> None:
    order_cfg = json.loads(ORDER_PATH.read_text(encoding="utf-8"))
    priority = list(order_cfg.get("priority") or [])
    covered = set(order_cfg.get("coveredInTrilha0") or [])
    tail_types = set(order_cfg.get("tailTypesLast") or ["best-practice"])

    items = fetch_json(LIST_URL)
    if not isinstance(items, list):
        raise SystemExit("unexpected list payload")

    by_slug = {}
    for it in items:
        slug = it.get("slug")
        if not slug:
            continue
        by_slug[slug] = {
            "slug": slug,
            "title": title_of(it),
            "type": it.get("type") or "skill",
            "description": (it.get("description") or "")[:280],
            "coveredInTrilha0": slug in covered,
        }

    ordered: list[dict] = []
    seen = set()
    for slug in priority:
        if slug in by_slug and slug not in seen:
            ordered.append(by_slug[slug])
            seen.add(slug)

    # remaining: non-tail types first (alpha), then tail types
    rest = [s for s in by_slug if s not in seen]
    rest_main = sorted(
        [s for s in rest if by_slug[s]["type"] not in tail_types],
        key=lambda s: by_slug[s]["title"].lower(),
    )
    rest_tail = sorted(
        [s for s in rest if by_slug[s]["type"] in tail_types],
        key=lambda s: by_slug[s]["title"].lower(),
    )
    for slug in rest_main + rest_tail:
        ordered.append(by_slug[slug])
        seen.add(slug)

    for i, row in enumerate(ordered):
        row["orderIndex"] = i
        row["journeyStep"] = i + 1
        row["unlockAfter"] = "si-grok"
        # Sequência sugerida: só o 1º liberado “como próximo”; UI usa previousSlug
        if i > 0:
            row["previousSlug"] = ordered[i - 1]["slug"]
        if i + 1 < len(ordered):
            row["nextSlug"] = ordered[i + 1]["slug"]

    payload = {
        "version": 2,
        "syncedAt": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).isoformat(),
        "count": len(ordered),
        "journeyTotal": len(ordered),
        "unlockRule": (
            "Catálogo libera ao 100% da Trilha 0 (SI+Grok+desafios). "
            "Ordem = jornada cronológica (career-order). "
            "Ao abrir um mapa oficial, o app confere se a árvore mudou e pede a URL no chat."
        ),
        "autoCurateOnOpen": False,
        "roadmaps": ordered,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Wrote {OUT} ({len(ordered)} roadmaps)")


if __name__ == "__main__":
    main()
