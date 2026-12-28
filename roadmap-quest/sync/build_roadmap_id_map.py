#!/usr/bin/env python3
"""
Build data/roadmap-id-map.json: Study Quest leaf id → roadmap.sh topicId.

SI (AI UI): data-node-id = "{topicSlug}--{leafSlug}"
  ex.: Core Concepts / Data → core-concepts--data
  resourceType=ai-roadmap + mongoId (não roadmap+slug).
Grok: official node id by label.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SI_TREE = ROOT / "data" / "roadmaps" / "information-systems-m21g9.json"
GROK_TREE = ROOT / "data" / "roadmaps" / "grok-build.json"
GROK_BRIDGE = ROOT / "data" / "grok-bridge.json"
OUT = ROOT / "data" / "roadmap-id-map.json"

SI_RESOURCE = "information-systems-m21g9"
GROK_RESOURCE = "grok-build"


def norm(s: str) -> str:
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def slugify(s: str) -> str:
    """Mesmo padrão dos data-node-id da UI /ai/roadmap/..."""
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def ai_topic_id(topic_title: str, leaf_title: str) -> str:
    return f"{slugify(topic_title)}--{slugify(leaf_title)}"


def fetch_ai_mongo_id() -> str | None:
    try:
        import urllib.request

        req = urllib.request.Request(
            f"https://roadmap.sh/api/v1-get-ai-roadmap-by-slug/{SI_RESOURCE}",
            headers={"User-Agent": "StudyQuest/1.0"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.load(resp).get("id")
    except Exception as exc:  # noqa: BLE001
        print("WARN: could not fetch AI roadmap id:", exc)
        return None


def main() -> None:
    by_quest: dict = {}

    ai_mongo = fetch_ai_mongo_id()
    if not ai_mongo:
        # fallback from previous map if present
        if OUT.exists():
            prev = json.loads(OUT.read_text(encoding="utf-8"))
            ai_mongo = (prev.get("aiRoadmap") or {}).get("mongoId")
    if not ai_mongo:
        raise SystemExit(
            "Não foi possível obter mongoId do AI roadmap — necessário para sync na UI."
        )

    si = json.loads(SI_TREE.read_text(encoding="utf-8"))
    for sec in si.get("sections") or []:
        for topic in sec.get("topics") or []:
            topic_title = topic.get("title") or topic["id"]
            for child in topic.get("children") or []:
                qid = child["id"]
                leaf_title = child.get("title") or qid
                # UI data-node-id: parentTopic--leaf (ex.: core-concepts--data)
                topic_id = ai_topic_id(topic_title, leaf_title)
                by_quest[qid] = {
                    "resourceType": "ai-roadmap",
                    "resourceId": ai_mongo,
                    "topicId": topic_id,
                    "title": leaf_title,
                    "slug": SI_RESOURCE,
                    "altTopicIds": [
                        qid,  # legado Study Quest / mapa antigo
                        slugify(leaf_title),
                    ],
                }

    grok_nodes = []
    if GROK_TREE.exists():
        grok_nodes = json.loads(GROK_TREE.read_text(encoding="utf-8")).get("nodes") or []
    label_to_id = {}
    for n in grok_nodes:
        if n.get("type") not in ("topic", "subtopic"):
            continue
        label_to_id[norm(n.get("label") or "")] = n["id"]

    # Manual aliases: bridge title → official label
    aliases = {
        "introduction": "introduction",
        "setting up": "setting up",
        "first task": "your first task",
        "requirements prompt": "requirements",
        "test feedback iterate": "test feedback iterate",
        "test → feedback → iterate": "feedback",
    }

    if GROK_BRIDGE.exists():
        bridge = json.loads(GROK_BRIDGE.read_text(encoding="utf-8"))
        for step in bridge.get("steps") or []:
            qid = step["id"]
            title = step.get("title") or ""
            ntitle = norm(title)
            target = None
            # exact label
            if ntitle in label_to_id:
                target = label_to_id[ntitle]
            else:
                alias = aliases.get(ntitle)
                if alias and alias in label_to_id:
                    target = label_to_id[alias]
                else:
                    # fuzzy: official label contains bridge title or vice versa
                    for lab, nid in label_to_id.items():
                        if ntitle in lab or lab in ntitle:
                            target = nid
                            break
            if not target:
                # keyword fallbacks for known bridge steps
                for lab, nid in label_to_id.items():
                    if ntitle.split()[0] in lab and len(ntitle) > 3:
                        target = nid
                        break
            if target:
                by_quest[qid] = {
                    "resourceType": "roadmap",
                    "resourceId": GROK_RESOURCE,
                    "topicId": target,
                    "title": title,
                }
            else:
                print(f"WARN: no Grok map for {qid} ({title})")

    # Improve Grok matches with explicit known pairs from bridge titles
    explicit = {
        "grok-bridge/introduction": "Introduction",
        "grok-bridge/setting-up": "Setting Up",
        "grok-bridge/first-task": "Your First Task",
        "grok-bridge/requirements-prompt": "Write Effective Prompts",
        "grok-bridge/feedback-loop": "Plan, Edit & Test",
    }
    # find best label match for explicit titles
    for qid, want in explicit.items():
        nw = norm(want)
        best = None
        if nw in label_to_id:
            best = label_to_id[nw]
        else:
            for lab, nid in label_to_id.items():
                if nw == lab or nw in lab or lab in nw:
                    best = nid
                    break
        if best:
            by_quest[qid] = {
                "resourceType": "roadmap",
                "resourceId": GROK_RESOURCE,
                "topicId": best,
                "title": want,
            }

    # Print grok labels for debugging unmatched
    print("Grok topic labels sample:")
    for lab in sorted(label_to_id.keys())[:40]:
        print(" ", lab)

    payload = {
        "version": 4,
        "note": (
            "SI: ai-roadmap + mongoId; topicId = '{topic}--{leaf}' "
            "(data-node-id da UI). Grok: official node id."
        ),
        "aiRoadmap": {"slug": SI_RESOURCE, "mongoId": ai_mongo},
        "resources": {
            ai_mongo: {
                "resourceType": "ai-roadmap",
                "title": "Information Systems",
                "kind": "ai",
                "slug": SI_RESOURCE,
            },
            # legado: slug antigo (bucket errado p/ UI AI) — pull ainda pode listar
            SI_RESOURCE: {
                "resourceType": "roadmap",
                "title": "Information Systems (legacy slug bucket)",
                "kind": "ai-legacy",
            },
            GROK_RESOURCE: {
                "resourceType": "roadmap",
                "title": "Grok Build",
                "kind": "official",
            },
        },
        "byQuestId": by_quest,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    si_n = sum(1 for v in by_quest.values() if v["resourceId"] == ai_mongo)
    grok_n = sum(1 for v in by_quest.values() if v["resourceId"] == GROK_RESOURCE)
    print(
        f"Wrote {OUT} | SI={si_n} Grok={grok_n} total={len(by_quest)} "
        f"| ai-roadmap mongoId={ai_mongo}"
    )


if __name__ == "__main__":
    main()
