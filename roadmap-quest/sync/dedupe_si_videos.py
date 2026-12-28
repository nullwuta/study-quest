#!/usr/bin/env python3
"""Troca vídeos repetidos da trilha SI por outro vídeo do mesmo tópico."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sync"))

from search_videos import pick_best  # noqa: E402
from video_quality import build_queries  # noqa: E402

TOPICS = ROOT / "data" / "si-topics.json"


def title_score(lesson: str, video_title: str) -> int:
    words = [w for w in re_words(lesson) if len(w) >= 4]
    vt = (video_title or "").lower()
    return sum(1 for w in words if w in vt)


def re_words(text: str) -> list[str]:
    import re

    return re.findall(r"[a-z0-9]+", (text or "").lower())


def main() -> None:
    pack = json.loads(TOPICS.read_text(encoding="utf-8"))
    nodes = pack.get("nodes") or {}
    owners: dict[str, list[str]] = {}
    for nid, node in nodes.items():
        for video in node.get("videos") or []:
            vid = video.get("videoId")
            if vid:
                owners.setdefault(vid, []).append(nid)

    used = set(owners)
    replaced = 0
    failed = []
    for vid, ids in owners.items():
        if len(ids) < 2:
            continue
        ranked = sorted(
            ids,
            key=lambda nid: title_score(nodes[nid].get("title") or "", ((nodes[nid].get("videos") or [{}])[0].get("title") or "")),
            reverse=True,
        )
        keep = ranked[0]
        for nid in ranked[1:]:
            node = nodes[nid]
            title = node.get("title") or nid
            picked, _src = pick_best(
                build_queries(title, node.get("sectionId") or ""),
                want=1,
                used_ids=used,
                use_ytdlp=True,
            )
            if not picked:
                failed.append(nid)
                continue
            # troca só a ocorrência repetida; mantém outros vídeos da aula
            new_videos = []
            swapped = False
            for video in node.get("videos") or []:
                if not swapped and video.get("videoId") == vid:
                    new_videos.append(picked[0])
                    swapped = True
                elif video.get("videoId") != vid:
                    new_videos.append(video)
            if not swapped:
                new_videos = picked[:1]
            node["videos"] = new_videos
            used.add(picked[0]["videoId"])
            replaced += 1

    TOPICS.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # recount
    owners2: dict[str, int] = {}
    for node in nodes.values():
        for video in node.get("videos") or []:
            vid = video.get("videoId")
            if vid:
                owners2[vid] = owners2.get(vid, 0) + 1
    shared = sum(1 for n in owners2.values() if n > 1)
    print(f"replaced {replaced} · shared left {shared} · failed {len(failed)}")


if __name__ == "__main__":
    main()
