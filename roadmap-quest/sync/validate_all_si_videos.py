#!/usr/bin/env python3
"""
Revisa TODOS os vídeos da Trilha SI + Grok com video_quality v4+.
Troca os fracos/off-topic. Não regenera quizzes/projetos.

Uso:
  python sync/validate_all_si_videos.py --scan-only
  python sync/validate_all_si_videos.py
  python sync/validate_all_si_videos.py --limit 30
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sync"))

from search_videos import BANK_PATH, load_json, save_json  # noqa: E402
from video_quality import (  # noqa: E402
    VIDEO_QUALITY_VERSION,
    is_weak_video,
    off_topic_reason,
    pick_best_video,
    score_candidate,
)

TOPICS = ROOT / "data" / "si-topics.json"
FACTS = ROOT / "data" / "free-facts-cache.json"
TREE = ROOT / "data" / "roadmaps" / "information-systems-m21g9.json"
GROK = ROOT / "data" / "grok-bridge.json"
REPORT = ROOT / "data" / "si-video-validate-report.json"

# Overrides curados para títulos genéricos / Grok (tema certo, sem depender só do bank).
CURATED = {
    "foundations-core-concepts-data": {
        "videoId": "FBeJNCETs3w",
        "title": "From Data to Wisdom: Climbing the DIKW Pyramid",
        "channel": "Asset Insights",
        "duration": "~4m",
        "url": "https://www.youtube.com/watch?v=FBeJNCETs3w",
        "why": "curated · DIKW / Data em SI",
    },
    "foundations-core-concepts-information": {
        "videoId": "sIjSY05JE9Q",
        "title": "Data-Information-Knowledge in 3 minutes or less",
        "channel": "KnowledgeMT",
        "duration": "~3m",
        "url": "https://www.youtube.com/watch?v=sIjSY05JE9Q",
        "why": "curated · Data vs Information",
    },
    "foundations-core-concepts-knowledge": {
        "videoId": "ZPMbmKbMXuo",
        "title": "Data To Wisdom | Information Hierarchy Explained | DIKW Pyramid",
        "channel": "FST Study",
        "duration": "~8m",
        "url": "https://www.youtube.com/watch?v=ZPMbmKbMXuo",
        "why": "curated · Knowledge na pirâmide DIKW",
    },
    "foundations-core-concepts-boundaries": {
        "videoId": "8FgsrzfIt0A",
        "title": "Systems Boundary & Environment",
        "channel": "Systems Innovation Network",
        "duration": "~6m",
        "url": "https://www.youtube.com/watch?v=8FgsrzfIt0A",
        "why": "curated · fronteira de sistema",
    },
    "foundations-information-system-components-hardware": {
        "videoId": "qJnlNU1KzKQ",
        "title": "Hardware vs. Software: Understanding the Key Differences | Computer Basics Explained",
        "channel": "Conceptly",
        "duration": "~7m",
        "url": "https://www.youtube.com/watch?v=qJnlNU1KzKQ",
        "why": "curated · hardware vs software",
    },
    "foundations-information-system-components-data": {
        "videoId": "u9DoQ9gY4z4",
        "title": "Developing Understanding using the DIKW Pyramid",
        "channel": "Analytics Guy",
        "duration": "~3m",
        "url": "https://www.youtube.com/watch?v=u9DoQ9gY4z4",
        "why": "curated · Data como componente / DIKW",
    },
    "advanced-topics-emerging-systems-spatial-computing": {
        "videoId": "v-S5ujHqutM",
        "title": "VR, AR, MR, XR & Spatial Computing Explained: What Do They Actually Mean",
        "channel": "RiceTech Reviews",
        "duration": "~3m",
        "url": "https://www.youtube.com/watch?v=v-S5ujHqutM",
        "why": "curated · spatial computing",
    },
    "foundations-core-concepts-systems": {
        "videoId": "oJBHpd7N_Og",
        "title": "Types of Information Systems | TPS, MIS, DSS and ESS Explained",
        "channel": "The Learning Studio",
        "duration": "~6m",
        "url": "https://www.youtube.com/watch?v=oJBHpd7N_Og",
        "why": "curated · systems in MIS",
    },
    "foundations-information-system-components-software": {
        "videoId": "YhgiB44c_Zc",
        "title": "What is Software? Understanding the Software Components of a Computer System",
        "channel": "Simple ICT Lessons",
        "duration": "~11m",
        "url": "https://www.youtube.com/watch?v=YhgiB44c_Zc",
        "why": "curated · software as IS component",
    },
    "foundations-information-system-components-people": {
        "videoId": "cPLR9cKM73U",
        "title": "Components of Information Systems | People, Data, Hardware and Software",
        "channel": "The Learning Studio",
        "duration": "~5m",
        "url": "https://www.youtube.com/watch?v=cPLR9cKM73U",
        "why": "curated · people in IS components",
    },
    "foundations-information-system-components-networks": {
        "videoId": "AhpKhr3RaK0",
        "title": "Components of ICT Explained | Hardware, Software, Data, Networks, People & Procedures",
        "channel": "Always Thinking Vital",
        "duration": "~5m",
        "url": "https://www.youtube.com/watch?v=AhpKhr3RaK0",
        "why": "curated · networks among IS components",
    },
    "grok-bridge/introduction": {
        "videoId": "F8NKVhkZZWI",
        "title": "What are AI Agents?",
        "channel": "IBM Technology",
        "duration": "~12m",
        "url": "https://www.youtube.com/watch?v=F8NKVhkZZWI",
        "why": "curated · AI agent intro for Grok Bridge",
    },
    "grok-bridge/setting-up": {
        "videoId": "n0NlxUyA7FI",
        "title": "Getting started with GitHub Copilot | Tutorial",
        "channel": "GitHub",
        "duration": "~11m",
        "url": "https://www.youtube.com/watch?v=n0NlxUyA7FI",
        "why": "curated · setup de coding assistant / workspace",
    },
    "grok-bridge/first-task": {
        "videoId": "--XpNP6NsqE",
        "title": "How to Write Better AI Prompts as a Software Developer in 2026",
        "channel": "JetBrains",
        "duration": "~4m",
        "url": "https://www.youtube.com/watch?v=--XpNP6NsqE",
        "why": "curated · primeira tarefa pequena com agent",
    },
    "grok-bridge/requirements-prompt": {
        "videoId": "I0DBxnTlaMw",
        "title": "Prompt engineering for developers",
        "channel": "Google Cloud Tech",
        "duration": "~8m",
        "url": "https://www.youtube.com/watch?v=I0DBxnTlaMw",
        "why": "curated · requirements / structured prompts",
    },
    "grok-bridge/feedback-loop": {
        "videoId": "aFMjqT3ylIw",
        "title": "Test-Driven Development (TDD) Explained for Beginners | Red-Green-Refactor Cycle",
        "channel": "CodeLucky",
        "duration": "~6m",
        "url": "https://www.youtube.com/watch?v=aFMjqT3ylIw",
        "why": "curated · test → feedback → iterate",
    },
    "governance-and-strategy-digital-strategy-investment-planning": {
        "videoId": "E1JqSB5rnIs",
        "title": "What is Capital budgeting? | Importance, Methods & Limitations",
        "channel": "Finance Storyteller",
        "duration": "~9m",
        "url": "https://www.youtube.com/watch?v=E1JqSB5rnIs",
        "why": "curated · capital budgeting / investment planning",
    },
    "software-development-development-lifecycle-maintenance": {
        "videoId": "ZQwHpcGmH4w",
        "title": "Software Maintenance | Corrective, Adaptive, Perfective & Preventive",
        "channel": "Gate Smashers",
        "duration": "~8m",
        "url": "https://www.youtube.com/watch?v=ZQwHpcGmH4w",
        "why": "curated · software maintenance SDLC",
    },
    "systems-analysis-requirements-engineering-prioritization": {
        "videoId": "iZjLyHSxA1Q",
        "title": "MoSCoW Prioritization Technique | Requirements Engineering",
        "channel": "Simply Put",
        "duration": "~5m",
        "url": "https://www.youtube.com/watch?v=iZjLyHSxA1Q",
        "why": "curated · MoSCoW requirements prioritization",
    },
}


def journey_leaves(nodes: dict) -> list[dict]:
    tree = json.loads(TREE.read_text(encoding="utf-8"))
    leaves: list[dict] = []
    seen: set[str] = set()
    for sec in tree.get("sections") or []:
        for topic in sec.get("topics") or []:
            for ch in topic.get("children") or []:
                nid = ch["id"]
                if nid in seen:
                    continue
                seen.add(nid)
                leaves.append(
                    {
                        "id": nid,
                        "title": (nodes.get(nid) or {}).get("title") or ch.get("title") or nid,
                        "sectionId": sec.get("id") or "",
                    }
                )
    # Grok: na jornada UI, mas fora da árvore SI
    if GROK.exists():
        bridge = json.loads(GROK.read_text(encoding="utf-8"))
        for step in bridge.get("steps") or []:
            nid = step.get("id")
            if not nid or nid in seen:
                continue
            seen.add(nid)
            node = nodes.get(nid) or {}
            leaves.append(
                {
                    "id": nid,
                    "title": node.get("title") or step.get("title") or nid,
                    "sectionId": "grok-bridge",
                }
            )
    # Qualquer nó grok residual em si-topics
    for nid, node in nodes.items():
        if str(nid).startswith("grok-bridge/") and nid not in seen:
            seen.add(nid)
            leaves.append(
                {
                    "id": nid,
                    "title": node.get("title") or nid,
                    "sectionId": "grok-bridge",
                }
            )
    return leaves


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan-only", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    topics = json.loads(TOPICS.read_text(encoding="utf-8"))
    nodes = topics.get("nodes") or {}
    facts = {}
    if FACTS.exists():
        facts = json.loads(FACTS.read_text(encoding="utf-8")).get("byId") or {}

    leaves = journey_leaves(nodes)
    reasons: Counter[str] = Counter()
    weak: list[dict] = []

    hum_sections = {"cidadania-responsabilidade", "estudos-socioantropologicos"}
    for leaf in leaves:
        nid = leaf["id"]
        node = nodes.get(nid) or {}
        video = (node.get("videos") or [None])[0]
        terms = ((node.get("source") or {}).get("keyTerms") or []) or (
            (facts.get(nid) or {}).get("keyTerms") or []
        )
        is_hum = leaf.get("sectionId") in hum_sections or node.get("sectionId") in hum_sections
        if not video:
            reasons["missing"] += 1
            weak.append({**leaf, "reason": "missing", "video": None, "score": -99, "terms": terms[:4]})
            continue
        reason = off_topic_reason(leaf["title"], video, leaf["sectionId"])
        weak_flag = is_weak_video(leaf["title"], video, terms, leaf["sectionId"])
        score = score_candidate(video, leaf["title"], leaf["sectionId"], terms)
        # Humanas: só marca missing/junk/off-topic — não “weak-score” EN
        if is_hum and weak_flag and not reason:
            continue
        if reason:
            reasons[reason] += 1
        elif weak_flag:
            reasons["weak-score/hits"] += 1
        if reason or weak_flag:
            weak.append(
                {
                    **leaf,
                    "reason": reason or "weak-score/hits",
                    "video": video.get("title"),
                    "videoId": video.get("videoId"),
                    "score": round(score, 1),
                    "terms": terms[:4],
                    "skipYtSearch": is_hum,
                }
            )

    print(f"journey={len(leaves)} weak={len(weak)} reasons={dict(reasons)}")
    if args.scan_only:
        REPORT.write_text(
            json.dumps(
                {
                    "scanned": len(leaves),
                    "weak": len(weak),
                    "reasons": dict(reasons),
                    "samples": weak[:60],
                    "videoQualityVersion": VIDEO_QUALITY_VERSION,
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        print(f"Wrote {REPORT}")
        return

    targets = weak[: args.limit] if args.limit else weak
    bank_raw = load_json(BANK_PATH, {"videos": []})
    bank_by_id = {
        v["videoId"]: v for v in (bank_raw.get("videos") or []) if v.get("videoId")
    }
    used = {
        ((nodes.get(leaf["id"]) or {}).get("videos") or [{}])[0].get("videoId")
        for leaf in leaves
        if ((nodes.get(leaf["id"]) or {}).get("videos") or [{}])[0].get("videoId")
    }
    used.discard(None)

    for item in targets:
        vid = item.get("videoId")
        if vid in used:
            used.discard(vid)

    fixed = 0
    curated_hits = 0
    still_weak: list[dict] = []
    swaps: list[dict] = []

    for i, item in enumerate(targets, 1):
        nid = item["id"]
        title = item["title"]
        terms = item.get("terms") or []
        old_title = item.get("video")
        print(f"[{i}/{len(targets)}] {title} ({item.get('reason')}) …", flush=True)

        curated = CURATED.get(nid)
        chosen = None
        source = ""
        if curated and not off_topic_reason(title, curated, item["sectionId"]):
            # Override curado: aceita mesmo com título de aula genérico (ex.: Grok “Introduction”).
            if curated["videoId"] not in used or curated["videoId"] == item.get("videoId"):
                chosen = curated
                source = "curated"
                curated_hits += 1

        if not chosen and not item.get("skipYtSearch"):
            found = pick_best_video(
                title,
                item["sectionId"],
                bank_by_id,
                used,
                extra_terms=terms,
                allow_yt=True,
            )
            if found and not off_topic_reason(title, found[0], item["sectionId"]):
                # Aceita busca se não for off-topic; score fraco ainda é melhor que o desvio atual.
                if (not is_weak_video(title, found[0], terms, item["sectionId"])) or item.get(
                    "reason"
                ) not in {
                    None,
                    "weak-score/hits",
                }:
                    chosen = found[0]
                    source = "search"
                elif score_candidate(found[0], title, item["sectionId"], terms) > float(
                    item.get("score") or -99
                ) + 0.5:
                    chosen = found[0]
                    source = "search-better"

        if chosen:
            nodes.setdefault(nid, {})
            nodes[nid]["videos"] = [chosen]
            used.add(chosen["videoId"])
            if chosen["videoId"] not in bank_by_id:
                bank_by_id[chosen["videoId"]] = {
                    **chosen,
                    "tags": [item["sectionId"]] + list(terms[:4]),
                }
            fixed += 1
            swaps.append(
                {
                    "id": nid,
                    "title": title,
                    "old": old_title,
                    "new": chosen.get("title"),
                    "source": source,
                    "score": round(
                        score_candidate(chosen, title, item["sectionId"], terms),
                        1,
                    ),
                }
            )
            print(f"  OK [{source}] → {(chosen.get('title') or '')[:72]}")
        else:
            still_weak.append({"id": nid, "title": title, "reason": item.get("reason"), "old": old_title})
            print("  STILL WEAK")
            # keep previous id reserved if still present
            if item.get("videoId"):
                used.add(item["videoId"])
        time.sleep(0.12)

    topics["nodes"] = nodes
    topics["videoQualityVersion"] = VIDEO_QUALITY_VERSION
    topics["videosValidatedAt"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    TOPICS.write_text(json.dumps(topics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    bank_raw["videos"] = list(bank_by_id.values())
    bank_raw["version"] = max(7, int(bank_raw.get("version") or 0))
    save_json(BANK_PATH, bank_raw)

    # Re-scan after fixes
    weak_after = 0
    for leaf in leaves:
        node = nodes.get(leaf["id"]) or {}
        video = (node.get("videos") or [None])[0]
        terms = ((node.get("source") or {}).get("keyTerms") or []) or (
            (facts.get(leaf["id"]) or {}).get("keyTerms") or []
        )
        if is_weak_video(leaf["title"], video, terms, leaf["sectionId"]) or (
            video and off_topic_reason(leaf["title"], video, leaf["sectionId"])
        ):
            weak_after += 1

    report = {
        "scanned": len(leaves),
        "weakBefore": len(weak),
        "attempted": len(targets),
        "fixed": fixed,
        "curated": curated_hits,
        "stillWeak": still_weak,
        "weakAfter": weak_after,
        "swaps": swaps[:80],
        "reasonsBefore": dict(reasons),
        "videoQualityVersion": VIDEO_QUALITY_VERSION,
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "scanned": report["scanned"],
                "weakBefore": report["weakBefore"],
                "fixed": report["fixed"],
                "curated": report["curated"],
                "stillWeak": len(still_weak),
                "weakAfter": weak_after,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
