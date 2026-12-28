#!/usr/bin/env python3
"""
Pré-cura todos os roadmaps do catálogo para curateVersion 6.
Oficial + wiki + yt-dlp (video-limit baixo por mapa para caber no tempo).

Uso:
  py -3 sync/batch_curate_catalog_v6.py
  py -3 sync/batch_curate_catalog_v6.py --video-limit 2 --limit 10
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sync"))

from curate_catalog_si import CURATE_VERSION, curate_slug, read_status  # noqa: E402

OUT_DIR = ROOT / "data" / "catalog-content"
CATALOG = ROOT / "data" / "roadmap-catalog.json"
LOG = ROOT / "data" / "catalog-v6-batch-log.json"


def list_slugs() -> list[str]:
    slugs: list[str] = []
    if CATALOG.exists():
        raw = json.loads(CATALOG.read_text(encoding="utf-8"))
        for r in raw.get("roadmaps") or raw.get("items") or []:
            s = (r.get("slug") or "").strip()
            if s:
                slugs.append(s)
    if not slugs and OUT_DIR.exists():
        slugs = sorted(p.stem for p in OUT_DIR.glob("*.json"))
    # únicos preservando ordem
    seen = set()
    out = []
    for s in slugs:
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def needs_v6(slug: str) -> bool:
    path = OUT_DIR / f"{slug}.json"
    if not path.exists():
        return True
    try:
        pack = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return True
    return int(pack.get("curateVersion") or 0) < CURATE_VERSION


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video-limit", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0, help="Máx. de mapas nesta rodada (0=todos)")
    ap.add_argument("--only-stale", action="store_true", default=True)
    ap.add_argument("--all", action="store_true", help="Força todos, mesmo já v6")
    args = ap.parse_args()
    only_stale = not args.all

    slugs = list_slugs()
    if only_stale:
        slugs = [s for s in slugs if needs_v6(s)]
    if args.limit > 0:
        slugs = slugs[: args.limit]

    print(f"Batch v{CURATE_VERSION}: {len(slugs)} mapa(s) · video-limit={args.video_limit}")
    results = []
    t0 = time.time()
    for i, slug in enumerate(slugs, 1):
        print(f"\n[{i}/{len(slugs)}] {slug}", flush=True)
        try:
            r = curate_slug(slug, force=True, video_limit=args.video_limit)
            ok = bool(r.get("ok"))
            print(json.dumps(r, ensure_ascii=False), flush=True)
            results.append({"slug": slug, "ok": ok, "result": r})
        except Exception as e:  # noqa: BLE001
            print(f"FAIL {slug}: {e}", flush=True)
            results.append({"slug": slug, "ok": False, "error": str(e)})
            write = read_status(slug)
            write.update({"status": "error", "error": str(e), "message": str(e)})
            (ROOT / "data" / "catalog-curate-status" / f"{slug}.json").write_text(
                json.dumps(write, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )

    summary = {
        "version": CURATE_VERSION,
        "finishedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsedSec": round(time.time() - t0, 1),
        "total": len(results),
        "ok": sum(1 for x in results if x.get("ok")),
        "fail": sum(1 for x in results if not x.get("ok")),
        "results": results,
    }
    LOG.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"\nDone · ok={summary['ok']} fail={summary['fail']} "
        f"em {summary['elapsedSec']}s · log={LOG}",
        flush=True,
    )
    if summary["fail"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
