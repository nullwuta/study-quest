#!/usr/bin/env python3
"""
Anexa links oficiais do roadmap.sh em data/si-topics.json (reads/officialLinks).
SI AI não expõe resources por nó — usa página do AI roadmap.
Grok: link do mapa oficial + âncora por label.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOPICS = ROOT / "data" / "si-topics.json"
MAP = ROOT / "data" / "roadmap-id-map.json"
SI_URL = "https://roadmap.sh/ai/roadmap/information-systems-m21g9"
GROK_URL = "https://roadmap.sh/grok-build"


def main() -> None:
    topics = json.loads(TOPICS.read_text(encoding="utf-8"))
    id_map = json.loads(MAP.read_text(encoding="utf-8")) if MAP.exists() else {}
    by_quest = id_map.get("byQuestId") or {}
    nodes = topics.get("nodes") or {}
    updated = 0

    for nid, node in nodes.items():
        meta = by_quest.get(nid) or {}
        resource_id = meta.get("resourceId") or ""
        title = node.get("title") or meta.get("title") or nid
        if resource_id == "grok-build" or nid.startswith("grok-bridge"):
            link = {"title": f"roadmap.sh — {title}", "url": GROK_URL}
            page = GROK_URL
        else:
            link = {"title": f"roadmap.sh SI — {title}", "url": SI_URL}
            page = SI_URL

        reads = list(node.get("reads") or [])
        urls = {r.get("url") for r in reads if isinstance(r, dict)}
        if link["url"] not in urls:
            reads.insert(0, link)
            node["reads"] = reads
            updated += 1
        node["officialLinks"] = [{"title": "Abrir no roadmap.sh", "url": page}]
        nodes[nid] = node

    topics["nodes"] = nodes
    topics["officialEnrichAt"] = __import__("datetime").datetime.now(
        __import__("datetime").timezone.utc
    ).isoformat()
    TOPICS.write_text(json.dumps(topics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Updated official links on {updated} nodes (total {len(nodes)})")


if __name__ == "__main__":
    main()
