#!/usr/bin/env python3
"""Compara a árvore oficial ao vivo com o pack local do catálogo."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PACK_DIR = ROOT / "data" / "catalog-content"
SAMPLE = 8


def _norm_title(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip()).casefold()


def _chat_prompt(slug: str) -> str:
    return (
        "Monta o estudo deste roadmap oficial e confere se está atualizado: "
        f"https://roadmap.sh/{slug}"
    )


def _load_pack(slug: str) -> dict[str, Any] | None:
    path = PACK_DIR / f"{slug}.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def check_official(slug: str, live: dict[str, Any] | None = None) -> dict[str, Any]:
    """Detector só para mapa oficial do catálogo. Estudos gerados pelo usuário ficam de fora."""
    slug = (slug or "").strip().lower()
    prompt = _chat_prompt(slug)
    source_url = f"https://roadmap.sh/{slug}"
    if live is None:
        try:
            import roadmap_bridge as rb

            live = rb.fetch_official_tree(slug)
        except Exception as exc:  # noqa: BLE001
            live = {"ok": False, "message": str(exc), "slug": slug}

    pack = _load_pack(slug)
    nodes = (pack or {}).get("nodes") or {}
    pack_ok = bool(nodes)

    if not live or live.get("ok") is False:
        return {
            "ok": False,
            "slug": slug,
            "status": "offline",
            "fresh": False,
            "pack": pack_ok,
            "sourceUrl": source_url,
            "chatPrompt": prompt,
            "message": (live or {}).get("message") or "Não deu para ler o mapa oficial agora.",
            "added": [],
            "removed": [],
            "renamed": [],
        }

    live_topics = [t for t in (live.get("topics") or []) if t.get("id")]
    live_by_id = {str(t["id"]): t for t in live_topics}
    pack_ids = {str(nid) for nid in nodes.keys()}

    added = []
    renamed = []
    for tid, topic in live_by_id.items():
        live_title = str(topic.get("title") or tid)
        if tid not in pack_ids:
            added.append({"id": tid, "title": live_title})
            continue
        local_title = str((nodes.get(tid) or {}).get("title") or "")
        if local_title and _norm_title(local_title) != _norm_title(live_title):
            renamed.append(
                {"id": tid, "local": local_title, "live": live_title}
            )

    removed = []
    for nid in pack_ids:
        if nid not in live_by_id:
            removed.append(
                {
                    "id": nid,
                    "title": str((nodes.get(nid) or {}).get("title") or nid),
                }
            )

    if not pack_ok:
        status = "missing"
        fresh = False
        message = "Este mapa oficial ainda não tem aula local."
    elif added or removed or renamed:
        status = "stale"
        fresh = False
        message = "O mapa oficial mudou em relação ao pack local."
    else:
        status = "fresh"
        fresh = True
        message = "Pack local alinhado com o mapa oficial."

    return {
        "ok": True,
        "slug": slug,
        "status": status,
        "fresh": fresh,
        "pack": pack_ok,
        "liveCount": len(live_by_id),
        "packCount": len(pack_ids),
        "sourceUrl": source_url,
        "chatPrompt": prompt,
        "message": message,
        "added": added[:SAMPLE],
        "removed": removed[:SAMPLE],
        "renamed": renamed[:SAMPLE],
        "addedCount": len(added),
        "removedCount": len(removed),
        "renamedCount": len(renamed),
        "title": live.get("title") or slug,
    }
