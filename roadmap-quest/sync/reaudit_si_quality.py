#!/usr/bin/env python3
"""
Reanalisa a Trilha SI com o critério único de qualidade (video_quality)
e regenera quizzes/projetos. O mesmo padrão vale para o catálogo via curate_catalog_si.

Uso:
  python sync/reaudit_si_quality.py              # só vídeos fracos + regen
  python sync/reaudit_si_quality.py --limit 20
  python sync/reaudit_si_quality.py --scan-only
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sync"))

from search_videos import BANK_PATH, load_json, save_json  # noqa: E402
from video_quality import (  # noqa: E402
    VIDEO_QUALITY_VERSION,
    is_weak_video,
    pick_best_video,
)

TOPICS = ROOT / "data" / "si-topics.json"
FACTS = ROOT / "data" / "free-facts-cache.json"
TREE = ROOT / "data" / "roadmaps" / "information-systems-m21g9.json"
REPORT = ROOT / "data" / "si-reaudit-report.json"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan-only", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--no-regen", action="store_true")
    args = ap.parse_args()

    topics = json.loads(TOPICS.read_text(encoding="utf-8"))
    nodes = topics.get("nodes") or {}
    facts = {}
    if FACTS.exists():
        facts = json.loads(FACTS.read_text(encoding="utf-8")).get("byId") or {}
    tree = json.loads(TREE.read_text(encoding="utf-8"))

    leaves = []
    for sec in tree.get("sections") or []:
        for topic in sec.get("topics") or []:
            for ch in topic.get("children") or []:
                leaves.append(
                    {
                        "id": ch["id"],
                        "title": ch.get("title") or ch["id"],
                        "sectionId": sec["id"],
                    }
                )

    weak = []
    for leaf in leaves:
        nid = leaf["id"]
        node = nodes.get(nid) or {}
        v0 = (node.get("videos") or [None])[0]
        terms = ((node.get("source") or {}).get("keyTerms") or []) or (
            (facts.get(nid) or {}).get("keyTerms") or []
        )
        if is_weak_video(leaf["title"], v0, terms, leaf["sectionId"]):
            weak.append(
                {
                    "id": nid,
                    "title": leaf["title"],
                    "sectionId": leaf["sectionId"],
                    "video": (v0 or {}).get("title"),
                    "terms": terms[:4],
                }
            )

    print(f"SI leaves={len(leaves)} weakVideos={len(weak)}")
    if args.scan_only:
        REPORT.write_text(
            json.dumps(
                {
                    "scanned": len(leaves),
                    "weak": len(weak),
                    "samples": weak[:40],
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
        ((nodes.get(l["id"]) or {}).get("videos") or [{}])[0].get("videoId")
        for l in leaves
        if ((nodes.get(l["id"]) or {}).get("videos") or [{}])[0].get("videoId")
    }
    used.discard(None)
    # libera ids dos fracos para reatribuir
    for w in targets:
        v0 = ((nodes.get(w["id"]) or {}).get("videos") or [{}])[0]
        vid = v0.get("videoId")
        if vid in used:
            used.discard(vid)

    fixed = 0
    still_weak = []
    for i, w in enumerate(targets, 1):
        nid = w["id"]
        node = nodes[nid]
        title = w["title"]
        terms = w.get("terms") or []
        print(f"[{i}/{len(targets)}] {title} …", flush=True)
        vids = pick_best_video(
            title,
            w["sectionId"],
            bank_by_id,
            used,
            extra_terms=terms,
            allow_yt=True,
        )
        if vids and not is_weak_video(title, vids[0], terms, w["sectionId"]):
            node["videos"] = vids
            fixed += 1
            print(f"  OK → {vids[0].get('title')[:70]}")
        else:
            still_weak.append(nid)
            print("  STILL WEAK")
        time.sleep(0.15)

    topics["nodes"] = nodes
    topics["videoQualityVersion"] = VIDEO_QUALITY_VERSION
    topics["curateVersion"] = max(3, int(topics.get("curateVersion") or 0))
    TOPICS.write_text(json.dumps(topics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    bank_raw["videos"] = list(bank_by_id.values())
    bank_raw["version"] = max(5, int(bank_raw.get("version") or 0))
    save_json(BANK_PATH, bank_raw)

    report = {
        "scanned": len(leaves),
        "weakBefore": len(weak),
        "attempted": len(targets),
        "fixed": fixed,
        "stillWeak": still_weak,
        "videoQualityVersion": VIDEO_QUALITY_VERSION,
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))

    if not args.no_regen:
        print("Regenerando quizzes + projects…", flush=True)
        import subprocess

        for script in ("generate_quizzes.py", "build_projects.py", "validate_enrichment.py"):
            subprocess.run(
                [sys.executable, str(ROOT / "sync" / script)],
                cwd=str(ROOT),
                check=False,
            )


if __name__ == "__main__":
    main()
