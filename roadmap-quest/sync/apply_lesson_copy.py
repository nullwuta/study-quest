#!/usr/bin/env python3
"""Aplica data/si-lesson-copy/*.json em si-topics.json sem mexer em vídeo já curado."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOPICS = ROOT / "data" / "si-topics.json"
COPY_DIR = ROOT / "data" / "si-lesson-copy"

READ_FIXES = {
    "foundations-core-concepts-data": [
        ("Wikipedia — Data", "https://en.wikipedia.org/wiki/Data"),
        ("DIKW pyramid", "https://en.wikipedia.org/wiki/DIKW_pyramid"),
    ],
    "foundations-information-system-components-data": [
        ("Wikipedia — Data", "https://en.wikipedia.org/wiki/Data"),
        ("Wikipedia — Information system", "https://en.wikipedia.org/wiki/Information_system"),
    ],
    "foundations-information-system-components-people": [
        ("Wikipedia — Information system", "https://en.wikipedia.org/wiki/Information_system"),
        ("Wikipedia — User (computing)", "https://en.wikipedia.org/wiki/User_(computing)"),
    ],
    "software-development-application-integration-service-contracts": [
        ("Wikipedia — API", "https://en.wikipedia.org/wiki/API"),
    ],
    "analytics-and-decision-support-artificial-intelligence-generative-ai": [
        ("Wikipedia — Generative artificial intelligence", "https://en.wikipedia.org/wiki/Generative_artificial_intelligence"),
    ],
    "advanced-topics-emerging-systems-autonomous-systems": [
        ("Wikipedia — Autonomous robot", "https://en.wikipedia.org/wiki/Autonomous_robot"),
    ],
}

DROP_URLS = {
    "https://en.wikipedia.org/wiki/Digital_data",
    "https://en.wikipedia.org/wiki/People",
    "https://en.wikipedia.org/wiki/Generative_artificial_intelligence_in_electronic_health_records",
    "https://en.wikipedia.org/wiki/Autonomous_system_(Internet)",
}


def load_copy() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for path in sorted(COPY_DIR.glob("*.json")):
        pack = json.loads(path.read_text(encoding="utf-8"))
        for nid, node in (pack.get("nodes") or {}).items():
            out[nid] = node
    return out


def fix_reads(nid: str, reads: list) -> list:
    cleaned = []
    for item in reads or []:
        url = (item or {}).get("url") or ""
        if url in DROP_URLS:
            continue
        if nid == "software-development-application-integration-service-contracts" and "Service-level_agreement" in url:
            continue
        cleaned.append(item)
    for title, url in READ_FIXES.get(nid) or []:
        if all((r or {}).get("url") != url for r in cleaned):
            cleaned.insert(0, {"title": title, "url": url, "type": "article", "source": "free"})
    return cleaned[:6]


def main() -> None:
    pack = json.loads(TOPICS.read_text(encoding="utf-8"))
    nodes = pack.get("nodes") or {}
    copy = load_copy()
    applied = 0
    missing = []
    for nid, text in copy.items():
        node = nodes.get(nid)
        if not node:
            missing.append(nid)
            continue
        node["summary"] = text["summary"]
        node["learn"] = list(text["learn"])
        node["example"] = text["example"]
        node["jobBridge"] = text["jobBridge"]
        node["check"] = text["check"]
        node["lessonQuiz"] = text["quiz"]
        node["textCurated"] = True
        node["textVersion"] = 1
        node["reads"] = fix_reads(nid, node.get("reads") or [])
        source = dict(node.get("source") or {})
        # A fonte deixa de mandar no texto da aula; o extrato antigo não volta para o resumo.
        source.pop("ptHook", None)
        node["source"] = source
        nodes[nid] = node
        applied += 1
    pack["nodes"] = nodes
    pack["textVersion"] = 1
    pack["deepTextVersion"] = 3
    TOPICS.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"applied": applied, "missing": missing}, ensure_ascii=False))


if __name__ == "__main__":
    main()
