#!/usr/bin/env python3
"""
Download roadmap.sh trees (SI AI + optional Grok Build) into data/roadmaps/.

Browser CORS often blocks roadmap.sh — run this locally, then serve the app.
"""
from __future__ import annotations

import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "roadmaps"

SI_SLUG = "information-systems-m21g9"
SI_URL = f"https://roadmap.sh/api/v1-get-ai-roadmap-by-slug/{SI_SLUG}"
GROK_URL = "https://roadmap.sh/api/v1-official-roadmap/grok-build"


def slugify(text: str) -> str:
    s = text.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def parse_ai_markdown(md: str, slug: str = SI_SLUG) -> dict:
    title = slug
    sections: list[dict] = []
    cur_sec = None
    cur_topic = None
    for raw in md.splitlines():
        line = raw.rstrip()
        if line.startswith("# ") and not line.startswith("##"):
            title = line[2:].strip()
        elif line.startswith("## "):
            name = line[3:].strip()
            cur_sec = {
                "id": slugify(name),
                "title": name,
                "unlockedByDefault": False,
                "topics": [],
            }
            sections.append(cur_sec)
            cur_topic = None
        elif line.startswith("### "):
            if cur_sec is None:
                continue
            name = line[4:].strip()
            cur_topic = {
                "id": slugify(f"{cur_sec['id']}/{name}"),
                "title": name,
                "children": [],
            }
            cur_sec["topics"].append(cur_topic)
        elif line.startswith("- ") and cur_topic is not None:
            name = line[2:].strip()
            cur_topic["children"].append(
                {"id": slugify(f"{cur_topic['id']}/{name}"), "title": name}
            )
    if sections:
        sections[0]["unlockedByDefault"] = True
    return {"slug": slug, "title": title, "sections": sections}


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "StudyQuest/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def count_leaves(tree: dict) -> int:
    n = 0
    for sec in tree.get("sections") or []:
        for topic in sec.get("topics") or []:
            n += len(topic.get("children") or [])
    return n


def sync_si() -> dict:
    payload = fetch_json(SI_URL)
    tree = parse_ai_markdown(payload.get("data") or "", SI_SLUG)
    tree["syncedAt"] = datetime.now(timezone.utc).isoformat()
    tree["sourceTitle"] = payload.get("title") or tree["title"]
    tree["term"] = payload.get("term") or ""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{SI_SLUG}.json"
    path.write_text(json.dumps(tree, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # keep human-readable sample alias
    sample = ROOT / "data" / "information-systems-tree.sample.json"
    sample.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    print(
        f"SI → {path} | sections={len(tree['sections'])} leaves={count_leaves(tree)}"
    )
    return tree


def sync_grok() -> dict:
    payload = fetch_json(GROK_URL)
    nodes = []
    for n in payload.get("nodes") or []:
        t = n.get("type")
        if t not in ("topic", "subtopic", "label"):
            continue
        label = (n.get("data") or {}).get("label") or ""
        nodes.append(
            {
                "id": n["id"],
                "type": t,
                "label": label,
                "y": (n.get("position") or {}).get("y") or 0,
            }
        )
    nodes.sort(key=lambda x: x["y"])
    title_obj = payload.get("title") or {}
    tree = {
        "slug": "grok-build",
        "title": title_obj.get("page") or title_obj.get("card") or "Grok Build",
        "syncedAt": datetime.now(timezone.utc).isoformat(),
        "nodes": nodes,
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / "grok-build.json"
    path.write_text(json.dumps(tree, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Grok Build → {path} | nodes={len(nodes)}")
    return tree


def main() -> None:
    sync_si()
    try:
        sync_grok()
    except Exception as exc:  # noqa: BLE001
        print(f"Grok Build sync skipped: {exc}")


if __name__ == "__main__":
    main()
