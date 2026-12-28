#!/usr/bin/env python3
"""
Reforça leituras/artigos da Trilha SI sem tocar em vídeos.
Mantém Wikipedia + sectionReads + links livres por seção; não remove vídeos.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOPICS = ROOT / "data" / "si-topics.json"
FACTS = ROOT / "data" / "free-facts-cache.json"
SI_URL = "https://roadmap.sh/ai/roadmap/information-systems-m21g9"

# Artigos/fontes livres extras por seção (EN ok) — só leitura, sem vídeo
SECTION_ARTICLES: dict[str, list[dict]] = {
    "foundations": [
        {"title": "Wikipedia — Information system", "url": "https://en.wikipedia.org/wiki/Information_system"},
        {"title": "Wikipedia — Data", "url": "https://en.wikipedia.org/wiki/Data"},
    ],
    "security-and-privacy": [
        {"title": "NIST Cybersecurity Framework", "url": "https://www.nist.gov/cyberframework"},
        {"title": "OWASP Top Ten", "url": "https://owasp.org/www-project-top-ten/"},
        {"title": "Wikipedia — Information privacy", "url": "https://en.wikipedia.org/wiki/Information_privacy"},
    ],
    "data-management": [
        {"title": "Wikipedia — Database", "url": "https://en.wikipedia.org/wiki/Database"},
        {"title": "Wikipedia — ETL", "url": "https://en.wikipedia.org/wiki/Extract,_transform,_load"},
        {"title": "Wikipedia — Data modeling", "url": "https://en.wikipedia.org/wiki/Data_modeling"},
    ],
    "infrastructure": [
        {"title": "Wikipedia — Cloud computing", "url": "https://en.wikipedia.org/wiki/Cloud_computing"},
        {"title": "Wikipedia — Computer network", "url": "https://en.wikipedia.org/wiki/Computer_network"},
        {"title": "Wikipedia — Virtualization", "url": "https://en.wikipedia.org/wiki/Virtualization"},
    ],
    "project-and-service-management": [
        {"title": "Wikipedia — ITIL", "url": "https://en.wikipedia.org/wiki/ITIL"},
        {"title": "Wikipedia — Project management", "url": "https://en.wikipedia.org/wiki/Project_management"},
        {"title": "Wikipedia — Agile software development", "url": "https://en.wikipedia.org/wiki/Agile_software_development"},
    ],
    "analytics-and-decision-support": [
        {"title": "Wikipedia — Business intelligence", "url": "https://en.wikipedia.org/wiki/Business_intelligence"},
        {"title": "Wikipedia — Decision support system", "url": "https://en.wikipedia.org/wiki/Decision_support_system"},
        {"title": "Wikipedia — Data and information visualization", "url": "https://en.wikipedia.org/wiki/Data_and_information_visualization"},
    ],
    "software-and-applications": [
        {"title": "Wikipedia — Application software", "url": "https://en.wikipedia.org/wiki/Application_software"},
        {"title": "Wikipedia — API", "url": "https://en.wikipedia.org/wiki/API"},
    ],
    "enterprise-systems": [
        {"title": "Wikipedia — Enterprise resource planning", "url": "https://en.wikipedia.org/wiki/Enterprise_resource_planning"},
        {"title": "Wikipedia — Customer relationship management", "url": "https://en.wikipedia.org/wiki/Customer_relationship_management"},
    ],
}


def _tag(r: dict) -> dict:
    out = dict(r)
    if not out.get("source"):
        u = (out.get("url") or "").lower()
        if "wikipedia.org" in u:
            out["source"] = "wikipedia"
        elif "roadmap.sh" in u:
            out["source"] = "roadmap-si"
        elif "nist.gov" in u or "owasp.org" in u:
            out["source"] = "free"
        else:
            out["source"] = out.get("type") or "article"
    out.setdefault("type", "article")
    return out


def main() -> None:
    topics = json.loads(TOPICS.read_text(encoding="utf-8"))
    nodes = topics.get("nodes") or {}
    facts = {}
    if FACTS.exists():
        facts = json.loads(FACTS.read_text(encoding="utf-8")).get("byId") or {}

    updated = 0
    video_guard = 0
    for nid, node in nodes.items():
        if str(nid).startswith("grok-bridge"):
            continue
        vids_before = json.dumps(node.get("videos") or [], ensure_ascii=False, sort_keys=True)

        reads = [_tag(r) for r in (node.get("reads") or []) if isinstance(r, dict)]
        seen = {(r.get("url") or "").strip() for r in reads if r.get("url")}

        extras: list[dict] = []
        fact = facts.get(nid) or {}

        has_wiki = any("wikipedia.org" in ((r.get("url") or "")) for r in reads)
        if fact.get("ok") and fact.get("url") and fact["url"] not in seen and not has_wiki:
            extras.append(
                {
                    "title": f"Wikipedia — {fact.get('wikiTitle') or node.get('title') or nid}",
                    "url": fact["url"],
                    "type": "article",
                    "source": "wikipedia",
                }
            )
            seen.add(fact["url"])

        for r in fact.get("sectionReads") or []:
            u = (r.get("url") or "").strip()
            if u and u not in seen:
                extras.append(_tag({**r, "type": r.get("type") or "article", "source": "free"}))
                seen.add(u)

        sec = (node.get("sectionId") or "").strip()
        # match prefix (ex.: data-management-…)
        # Página-base da seção só entra se a aula ainda não tem Wikipedia do conceito.
        if not has_wiki:
            for key, arts in SECTION_ARTICLES.items():
                if sec == key or sec.startswith(key):
                    for a in arts:
                        u = a["url"]
                        if u not in seen:
                            extras.append({**a, "type": "article", "source": "free"})
                            seen.add(u)
                    break

        if SI_URL not in seen:
            extras.append(
                {
                    "title": f"roadmap.sh SI — {node.get('title') or nid}",
                    "url": SI_URL,
                    "type": "roadmap",
                    "source": "roadmap-si",
                }
            )

        new_reads: list[dict] = []
        seen2: set[str] = set()
        for r in extras + reads:
            u = (r.get("url") or "").strip()
            if not u or u in seen2:
                continue
            seen2.add(u)
            new_reads.append(_tag(r))

        if new_reads != reads:
            node["reads"] = new_reads[:8]
            updated += 1
        else:
            # ainda assim regrava tags de source
            node["reads"] = new_reads[:8] if new_reads else reads

        # garantia: vídeos intactos
        vids_after = json.dumps(node.get("videos") or [], ensure_ascii=False, sort_keys=True)
        if vids_before != vids_after:
            node["videos"] = json.loads(vids_before)
        else:
            video_guard += 1
        nodes[nid] = node

    topics["nodes"] = nodes
    topics["readsEnrichAt"] = dt.datetime.now(dt.timezone.utc).isoformat()
    topics["readsEnrichNote"] = (
        "Artigos/wiki/NIST/OWASP reforçados; vídeos não alterados. "
        "SI AI roadmap não tem resource oficial por nó — usa free facts + seção."
    )
    TOPICS.write_text(json.dumps(topics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"SI reads reforçados em {updated} aulas · vídeos intactos ({video_guard} checados)")


if __name__ == "__main__":
    main()
