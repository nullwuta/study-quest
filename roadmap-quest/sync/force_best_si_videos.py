#!/usr/bin/env python3
"""
Força o melhor vídeo possível na Trilha SI.
- Se score atual >= STRONG: mantém
- Senão: busca yt-dlp e só troca se o novo for claramente melhor
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sync"))

from search_videos import BANK_PATH, load_json, save_json
from video_quality import (
    VIDEO_QUALITY_VERSION,
    is_junk_title,
    pick_best_video,
    score_candidate,
    title_hits,
)

TOPICS = ROOT / "data" / "si-topics.json"
FACTS = ROOT / "data" / "free-facts-cache.json"
TREE = ROOT / "data" / "roadmaps" / "information-systems-m21g9.json"
OUT = ROOT / "data" / "si-force-best-report.json"

# Abaixo disso, sempre tenta achar melhor
STRONG_SCORE = 12.0
# 2ª leva: aceita melhora menor e força queries extras
AGGRESSIVE = "--aggressive" in sys.argv


def main() -> None:
    topics = json.loads(TOPICS.read_text(encoding="utf-8"))
    nodes = topics["nodes"]
    facts = json.loads(FACTS.read_text(encoding="utf-8")).get("byId") or {}
    tree = json.loads(TREE.read_text(encoding="utf-8"))

    leaves = []
    for sec in tree["sections"]:
        for topic in sec["topics"]:
            for ch in topic["children"]:
                leaves.append(
                    {
                        "id": ch["id"],
                        "title": ch.get("title") or ch["id"],
                        "sectionId": sec["id"],
                    }
                )

    bank_raw = load_json(BANK_PATH, {"videos": []})
    bank_by_id = {
        v["videoId"]: v for v in (bank_raw.get("videos") or []) if v.get("videoId")
    }

    # used: não trava exclusividade total — permite reuso se for o melhor
    used: set[str] = set()

    candidates = []
    for leaf in leaves:
        node = nodes.get(leaf["id"]) or {}
        v0 = (node.get("videos") or [None])[0]
        terms = ((node.get("source") or {}).get("keyTerms") or []) or (
            (facts.get(leaf["id"]) or {}).get("keyTerms") or []
        )
        sc = score_candidate(v0 or {}, leaf["title"], leaf["sectionId"], terms) if v0 else -99
        hits = title_hits(leaf["title"], (v0 or {}).get("title") or "") if v0 else 0
        strong = (
            v0
            and not is_junk_title(v0.get("title") or "")
            and hits >= 1
            and sc >= STRONG_SCORE
        )
        if not strong:
            candidates.append((leaf, terms, sc, hits, v0))

    print(f"leaves={len(leaves)} toImprove={len(candidates)} strongKept={len(leaves)-len(candidates)}")

    swapped = 0
    improved_keep = 0
    no_better = 0
    samples = []

    for i, (leaf, terms, old_sc, old_hits, old_v) in enumerate(candidates, 1):
        title = leaf["title"]
        print(f"[{i}/{len(candidates)}] {title} (old {old_sc:.1f}) …", flush=True)
        # libera o vídeo atual desta aula para poder reescolher
        local_used = set(used)
        if old_v and old_v.get("videoId"):
            local_used.discard(old_v["videoId"])

        before = len(bank_by_id)
        found = pick_best_video(
            title,
            leaf["sectionId"],
            bank_by_id,
            local_used,
            extra_terms=terms,
            allow_yt=True,
        )
        if not found:
            no_better += 1
            print("  sem candidato")
            continue
        new_v = found[0]
        new_sc = score_candidate(new_v, title, leaf["sectionId"], terms)
        new_hits = title_hits(title, new_v.get("title") or "")
        # só troca se melhor (score) ou mesmo score com mais hits / yt-dlp fresco
        better = (
            new_sc > old_sc + (0.2 if AGGRESSIVE else 0.5)
            or (new_hits > old_hits and new_sc >= old_sc - 0.5)
            or (old_sc < STRONG_SCORE and new_sc >= STRONG_SCORE)
            or (
                old_v
                and new_v.get("videoId") != old_v.get("videoId")
                and new_sc >= old_sc
                and new_hits >= max(1, old_hits)
                and "yt-dlp" in (new_v.get("why") or "")
                and old_sc < STRONG_SCORE
            )
        )
        if AGGRESSIVE and old_v and new_v.get("videoId") != old_v.get("videoId"):
            # troca se novo tem hit e score não piora
            if new_hits >= 1 and new_sc >= old_sc - 0.1 and new_sc > old_sc:
                better = True
        if better and new_v.get("videoId") != (old_v or {}).get("videoId"):
            nodes[leaf["id"]]["videos"] = found
            if new_v.get("videoId"):
                used.add(new_v["videoId"])
            swapped += 1
            samples.append(
                {
                    "id": leaf["id"],
                    "title": title,
                    "old": (old_v or {}).get("title"),
                    "new": new_v.get("title"),
                    "oldScore": round(old_sc, 1),
                    "newScore": round(new_sc, 1),
                }
            )
            print(f"  SWAP {old_sc:.1f}→{new_sc:.1f} {(new_v.get('title') or '')[:65]}")
        else:
            no_better += 1
            print(f"  keep (new {new_sc:.1f} not better)")
            if old_v and old_v.get("videoId"):
                used.add(old_v["videoId"])
        if len(bank_by_id) > before:
            improved_keep += 0
        time.sleep(0.12)

    topics["nodes"] = nodes
    topics["videoQualityVersion"] = VIDEO_QUALITY_VERSION
    topics["forceBestVideos"] = True
    TOPICS.write_text(json.dumps(topics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    bank_raw["videos"] = list(bank_by_id.values())
    bank_raw["version"] = max(6, int(bank_raw.get("version") or 0))
    save_json(BANK_PATH, bank_raw)

    report = {
        "leaves": len(leaves),
        "attempted": len(candidates),
        "swapped": swapped,
        "noBetter": no_better,
        "strongKept": len(leaves) - len(candidates),
        "samples": samples[:40],
        "videoQualityVersion": VIDEO_QUALITY_VERSION,
        "strongScore": STRONG_SCORE,
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("attempted", "swapped", "noBetter", "strongKept")}, indent=2))


if __name__ == "__main__":
    main()
