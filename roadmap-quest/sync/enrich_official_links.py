#!/usr/bin/env python3
"""
Completa links oficiais em data/si-topics.json.

Não troca link já gravado. Aula local sem página oficial fica com
officialLinksPending, sem receber a URL do mapa de SI.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOPICS = ROOT / "data" / "si-topics.json"
MAP = ROOT / "data" / "roadmap-id-map.json"
SI_URL = "https://roadmap.sh/ai/roadmap/information-systems-m21g9"
GROK_URL = "https://roadmap.sh/grok-build"
LAW_URL = "https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm"
ANPD_URL = "https://www.gov.br/anpd/pt-br"
LOCAL_PENDING = {
    "raciocinio-logico": "Sem página oficial do conceito. A leitura desta aula fica na Wikipedia já citada.",
    "leitura-producao-textos": "Sem página oficial do conceito. A leitura desta aula fica na Wikipedia já citada.",
}
LOCAL_SECTIONS = {
    "cidadania-responsabilidade",
    "estudos-socioantropologicos",
    "raciocinio-logico",
    "leitura-producao-textos",
    "lgpd-texto",
}


def main() -> None:
    topics = json.loads(TOPICS.read_text(encoding="utf-8"))
    id_map = json.loads(MAP.read_text(encoding="utf-8")) if MAP.exists() else {}
    by_quest = id_map.get("byQuestId") or {}
    nodes = topics.get("nodes") or {}
    updated = 0

    for nid, node in nodes.items():
        if node.get("officialLinks"):
            continue
        section = node.get("sectionId") or ""
        if section == "lgpd-texto":
            links = [{"title": "Lei 13.709/2018 — LGPD", "url": LAW_URL}]
            if nid.endswith("-anpd"):
                links.append({"title": "ANPD — página oficial", "url": ANPD_URL})
            node["officialLinks"] = links
            node.pop("officialLinksPending", None)
            updated += 1
            continue
        if section in LOCAL_PENDING:
            node["officialLinksPending"] = node.get("officialLinksPending") or LOCAL_PENDING[section]
            updated += 1
            continue
        if section in LOCAL_SECTIONS:
            continue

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
        node["officialLinks"] = [{"title": "Abrir no roadmap.sh", "url": page}]
        nodes[nid] = node
        updated += 1

    topics["nodes"] = nodes
    TOPICS.write_text(json.dumps(topics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Filled missing official links on {updated} nodes (total {len(nodes)})")


if __name__ == "__main__":
    main()
