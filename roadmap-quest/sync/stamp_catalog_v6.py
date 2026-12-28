#!/usr/bin/env python3
"""
Stamp rápido curateVersion 6 em todos os packs do catálogo:
- puxa Free Resources oficiais (article/video/course/…)
- mantém vídeos/leituras já existentes
- Wikipedia se já houver fact cache; senão só oficiais + links
- NÃO faz busca yt-dlp (rápido; yt continua sob demanda / batch)

Uso:
  py -3 sync/stamp_catalog_v6.py
  py -3 sync/stamp_catalog_v6.py --limit 5
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sync"))

from official_topic_resources import (  # noqa: E402
    fetch_official_topic,
    merge_reads,
    merge_videos,
    split_resources,
)
from video_quality import VIDEO_QUALITY_VERSION  # noqa: E402

OUT_DIR = ROOT / "data" / "catalog-content"
FACTS_DIR = ROOT / "data" / "catalog-facts"
CATALOG = ROOT / "data" / "roadmap-catalog.json"
CURATE_VERSION = 6
LOG = ROOT / "data" / "catalog-v6-stamp-log.json"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def list_slugs() -> list[str]:
    slugs: list[str] = []
    if CATALOG.exists():
        raw = json.loads(CATALOG.read_text(encoding="utf-8"))
        for r in raw.get("roadmaps") or []:
            s = (r.get("slug") or "").strip()
            if s:
                slugs.append(s)
    if not slugs and OUT_DIR.exists():
        slugs = sorted(p.stem for p in OUT_DIR.glob("*.json"))
    seen, out = set(), []
    for s in slugs:
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def stamp_slug(slug: str) -> dict:
    path = OUT_DIR / f"{slug}.json"
    if not path.exists():
        return {"ok": False, "slug": slug, "error": "pack missing"}
    pack = json.loads(path.read_text(encoding="utf-8"))
    nodes = pack.get("nodes") or {}
    facts = {}
    fp = FACTS_DIR / f"{slug}.json"
    if fp.exists():
        try:
            facts = json.loads(fp.read_text(encoding="utf-8")).get("byId") or {}
        except Exception:
            facts = {}

    off_art_n = off_vid_n = 0
    for nid, node in list(nodes.items()):
        if not isinstance(node, dict):
            continue
        title = (node.get("title") or nid).strip()
        official = fetch_official_topic(slug, nid)
        arts, vids, desc = split_resources(official)
        off_art_n += len(arts)
        off_vid_n += len(vids)

        wiki = []
        fact = facts.get(nid) or {}
        if fact.get("url"):
            wiki.append(
                {
                    "title": f"Wikipedia — {fact.get('wikiTitle') or title}",
                    "url": fact["url"],
                    "type": "article",
                    "source": "wikipedia",
                    "resourceType": "wikipedia",
                }
            )
        base = list(node.get("officialLinks") or []) + [
            {"title": f"roadmap.sh/{slug}", "url": f"https://roadmap.sh/{slug}", "type": "roadmap", "source": "roadmap"}
        ]
        prev_reads = list(node.get("reads") or [])
        node["reads"] = merge_reads(arts, wiki, prev_reads, base, limit=12)
        prev_vids = list(node.get("videos") or [])
        node["videos"] = merge_videos(vids, prev_vids, limit=max(3, len(vids) + 2))
        if desc and len(desc) > 40 and not (node.get("summary") or "").strip():
            clean = desc.strip().replace("\n", " ")
            node["summary"] = clean[:360] + ("…" if len(clean) > 360 else "")
        node["officialResources"] = {
            "articles": len(arts),
            "videos": len(vids),
            "fromRoadmap": True,
            "amplifiedWith": ["existing-videos", "wikipedia-cache"],
        }
        nodes[nid] = node

    pack["nodes"] = nodes
    pack["curateVersion"] = CURATE_VERSION
    pack["videoCurateVersion"] = VIDEO_QUALITY_VERSION
    pack["videoQualityVersion"] = VIDEO_QUALITY_VERSION
    pack["siLevelCurated"] = True
    pack["rich"] = True
    pack["curatedAt"] = now_iso()
    pack["note"] = (
        f"Stamp v{CURATE_VERSION}: Free Resources oficiais + leituras/vídeos existentes "
        f"(sem yt-dlp neste passo)."
    )
    path.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "slug": slug,
        "nodes": len(nodes),
        "officialArticles": off_art_n,
        "officialVideos": off_vid_n,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--force", action="store_true", help="Re-stamp mesmo se já v6")
    args = ap.parse_args()
    slugs = list_slugs()
    if not args.force:
        keep = []
        for s in slugs:
            p = OUT_DIR / f"{s}.json"
            if not p.exists():
                keep.append(s)
                continue
            try:
                v = int(json.loads(p.read_text(encoding="utf-8")).get("curateVersion") or 0)
            except Exception:
                v = 0
            if v < CURATE_VERSION:
                keep.append(s)
        slugs = keep
    if args.limit > 0:
        slugs = slugs[: args.limit]

    print(f"Stamp v{CURATE_VERSION}: {len(slugs)} mapa(s)", flush=True)
    results = []
    t0 = time.time()
    for i, slug in enumerate(slugs, 1):
        print(f"[{i}/{len(slugs)}] {slug}", flush=True)
        try:
            r = stamp_slug(slug)
            print(
                f"  nodes={r.get('nodes')} arts={r.get('officialArticles')} vids={r.get('officialVideos')}",
                flush=True,
            )
            results.append(r)
        except Exception as e:  # noqa: BLE001
            print(f"  FAIL {e}", flush=True)
            results.append({"ok": False, "slug": slug, "error": str(e)})

    summary = {
        "mode": "stamp",
        "version": CURATE_VERSION,
        "finishedAt": now_iso(),
        "elapsedSec": round(time.time() - t0, 1),
        "ok": sum(1 for x in results if x.get("ok")),
        "fail": sum(1 for x in results if not x.get("ok")),
        "results": results,
    }
    LOG.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Done · ok={summary['ok']} fail={summary['fail']} · {summary['elapsedSec']}s", flush=True)
    if summary["fail"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
