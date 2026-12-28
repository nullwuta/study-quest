#!/usr/bin/env python3
"""
Busca Free Resources oficiais por nó do roadmap.sh:
GET /api/v1-official-roadmap-topic/{slug}/{nodeId}

Usa description + resources (article / official / video / roadmap / …)
+ lessonPacks (quando o mapa tem curso/projetos).
Amplifica com Wikipedia + yt-dlp no curate — nunca substitui.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE_DIR = ROOT / "data" / "catalog-official-topics"
UA = "StudyQuest/1.0 (local; enrich official resources)"


def youtube_id(url: str) -> str | None:
    u = url or ""
    m = re.search(
        r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/|youtube\.com/shorts/)([\w-]{6,})",
        u,
    )
    return m.group(1) if m else None


def fetch_official_topic(slug: str, node_id: str, *, force: bool = False) -> dict | None:
    slug = (slug or "").strip()
    node_id = (node_id or "").strip()
    if not slug or not node_id:
        return None
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = CACHE_DIR / f"{slug}__{node_id}.json"
    if cache_path.exists() and not force:
        try:
            return json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            pass

    url = f"https://roadmap.sh/api/v1-official-roadmap-topic/{slug}/{node_id}"
    req = urllib.request.Request(
        url, headers={"User-Agent": UA, "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            data = {"nodeId": node_id, "roadmapSlug": slug, "resources": [], "missing": True}
        else:
            return None
    except Exception:
        return None

    if not isinstance(data, dict):
        return None
    cache_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    time.sleep(0.08)
    return data


def split_resources(topic: dict | None) -> tuple[list[dict], list[dict], str]:
    """
    (reads, free_videos, description)

    reads = Free Resources não-vídeo (article, official, roadmap, course/project packs…)
    free_videos = só vídeos gratuitos do resources[] (YouTube etc.)
    Vídeos pagos do campo top-level `videos` são ignorados — yt-dlp cobre o gap.
    """
    if not topic:
        return [], [], ""
    desc = (topic.get("description") or "").strip()
    articles: list[dict] = []
    videos: list[dict] = []

    for r in topic.get("resources") or []:
        if not isinstance(r, dict):
            continue
        rurl = (r.get("url") or "").strip()
        if not rurl:
            continue
        rtype = (r.get("type") or "article").lower()
        title = (r.get("title") or rtype).strip()
        if rtype == "video" or youtube_id(rurl):
            vid = youtube_id(rurl)
            videos.append(
                {
                    "videoId": vid or "",
                    "title": title,
                    "channel": "roadmap.sh Free Resources",
                    "duration": "",
                    "url": rurl,
                    "why": "Free Resource oficial (@video)",
                    "source": "roadmap-official",
                    "resourceType": "video",
                }
            )
        else:
            # article, official, opensource, course, book, feed, podcast, roadmap…
            articles.append(
                {
                    "title": title,
                    "url": rurl,
                    "type": rtype,
                    "source": "roadmap-official",
                    "resourceType": rtype,
                }
            )

    # lessonPacks = cursos/projetos do próprio mapa (ex.: frontend)
    for pack in topic.get("lessonPacks") or []:
        if not isinstance(pack, dict):
            continue
        pslug = (pack.get("slug") or "").strip()
        ptitle = (pack.get("title") or pslug or "Lesson pack").strip()
        if not pslug:
            continue
        projects = int(pack.get("projectCount") or 0)
        rtype = "project" if projects > 0 else "course"
        articles.append(
            {
                "title": ptitle
                + (f" ({projects} projetos)" if projects else ""),
                "url": f"https://roadmap.sh/courses/{pslug}",
                "type": rtype,
                "source": "roadmap-official",
                "resourceType": rtype,
            }
        )

    return articles, videos, desc


def merge_reads(*groups: list[dict], limit: int = 12) -> list[dict]:
    """Oficiais Free Resources primeiro; wiki/livres completam — não substitui."""
    out: list[dict] = []
    seen = set()
    for group in groups:
        for r in group or []:
            u = (r.get("url") or "").strip()
            if not u or u in seen:
                continue
            seen.add(u)
            out.append(r)
            if len(out) >= limit:
                return out
    return out


def merge_videos(official: list[dict], searched: list[dict], *, limit: int = 3) -> list[dict]:
    """Free Resource vídeo primeiro e intacto; yt-dlp amplifica — nunca apaga oficial."""
    out: list[dict] = []
    seen = set()

    def add(v: dict, *, force: bool = False) -> bool:
        key = v.get("videoId") or v.get("url")
        if not key or key in seen:
            return False
        if not v.get("videoId") and not v.get("url"):
            return False
        if not force and len(out) >= limit:
            return False
        seen.add(key)
        out.append(v)
        return True

    for v in official or []:
        add(v, force=True)
    floor = max(limit, len(official or []))
    for v in searched or []:
        if len(out) >= floor:
            break
        add(v, force=False)
    return out
