#!/usr/bin/env python3
"""
Busca vídeos no YouTube via yt-dlp (sem API key / OAuth).

Uso:
  python sync/search_videos.py --query "transaction processing system concepts" --n 8
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE_PATH = ROOT / "data" / "video-search-cache.json"
BANK_PATH = ROOT / "data" / "video-bank.json"

# Prefer 3–25 min (seconds)
MIN_DUR = 180
MAX_DUR = 25 * 60


def load_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def fmt_dur(sec: int | None) -> str:
    if not sec:
        return "~?m"
    sec = int(sec)
    m, s = divmod(sec, 60)
    h, m = divmod(m, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"~{m}m" if s < 30 else f"~{m + 1}m"


def tokenize(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(t) > 2}


def score_candidate(item: dict, query: str) -> float:
    title = item.get("title") or ""
    q_tokens = tokenize(query)
    t_tokens = tokenize(title)
    overlap = len(q_tokens & t_tokens) / max(1, len(q_tokens))
    # Descrição/tags (quando hidratados) reforçam o match — mesmo critério do filtro SI
    blob = " ".join(
        [
            title,
            item.get("channel") or "",
            item.get("description") or "",
            " ".join(str(t) for t in (item.get("tags") or [])),
        ]
    )
    b_tokens = tokenize(blob)
    blob_overlap = len(q_tokens & b_tokens) / max(1, len(q_tokens))
    overlap = max(overlap, blob_overlap * 0.85)
    views = float(item.get("view_count") or 0)
    view_score = min(1.0, (views / 50_000) ** 0.5) if views else 0.15
    dur = item.get("durationSec")
    if dur is None:
        raw = item.get("duration")
        if isinstance(raw, (int, float)):
            dur = int(raw)
        else:
            dur = None
    if dur is None:
        dur_score = 0.4
    elif MIN_DUR <= int(dur) <= MAX_DUR:
        dur_score = 1.0
    elif int(dur) < MIN_DUR:
        dur_score = 0.25
    elif int(dur) <= 45 * 60:
        dur_score = 0.2
    else:
        dur_score = -1.0
    # Prefer educational-ish titles; "course" sozinho não ganha bônus
    edu = 0.15 if re.search(
        r"explain|tutorial|intro|basics|overview|what is|lecture|mis|system|concept|example",
        title,
        re.I,
    ) else 0.0
    return overlap * 3.0 + view_score * 1.2 + dur_score + edu


def _yt_dlp_cmds(query: str, n: int) -> list[list[str]]:
    """Tenta o Python atual, depois `yt-dlp` no PATH, depois Pythons locais comuns."""
    args = [
        f"ytsearch{n}:{query}",
        "--flat-playlist",
        "--skip-download",
        "--quiet",
        "--no-warnings",
        "--dump-json",
    ]
    cmds: list[list[str]] = [[sys.executable, "-m", "yt_dlp", *args], ["yt-dlp", *args]]
    # Windows: outros installs (3.14 sem pacote → 3.15 com)
    local = Path.home() / "AppData" / "Local" / "Programs" / "Python"
    if local.exists():
        for py in sorted(local.glob("Python3*/python.exe"), reverse=True):
            cmds.append([str(py), "-m", "yt_dlp", *args])
    return cmds


def ytdlp_search(query: str, n: int = 12, timeout: int = 90) -> list[dict]:
    """Return list of {videoId,title,channel,duration,view_count,url,why}."""
    proc = None
    for cmd in _yt_dlp_cmds(query, n):
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
        except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
            continue
        # módulo ausente → stderr típico; tenta próximo interpretador
        err = (proc.stderr or "") + (proc.stdout or "")
        if proc.returncode != 0 and "No module named" in err:
            continue
        if proc.returncode == 0 or (proc.stdout or "").strip():
            break
    else:
        return []
    if proc is None:
        return []

    out: list[dict] = []
    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            continue
        vid = raw.get("id") or raw.get("url")
        if not vid or not isinstance(vid, str):
            continue
        # flat playlist sometimes returns full URL
        m = re.search(r"(?:v=|youtu\.be/|/shorts/)([\w-]{6,})", str(vid))
        if m:
            vid = m.group(1)
        if len(vid) < 6:
            continue
        dur = raw.get("duration")
        if dur is not None:
            try:
                dur = int(dur)
            except (TypeError, ValueError):
                dur = None
        desc = raw.get("description") or ""
        if isinstance(desc, str) and len(desc) > 1200:
            desc = desc[:1200]
        tags = raw.get("tags") or []
        if not isinstance(tags, list):
            tags = []
        out.append(
            {
                "videoId": vid,
                "title": raw.get("title") or query,
                "channel": raw.get("channel")
                or raw.get("uploader")
                or raw.get("channel_id")
                or "YouTube",
                "duration": fmt_dur(dur),
                "durationSec": dur,
                "view_count": raw.get("view_count") or 0,
                "description": desc,
                "tags": [str(t) for t in tags[:20]],
                "url": f"https://www.youtube.com/watch?v={vid}",
                "why": f"Busca yt-dlp: {query}",
            }
        )
    return out


def search_with_cache(
    query: str,
    n: int = 12,
    cache: dict | None = None,
    force: bool = False,
) -> list[dict]:
    cache = cache if cache is not None else load_json(CACHE_PATH, {})
    key = f"{n}::{query.strip().lower()}"
    if not force and key in cache and cache[key].get("results") is not None:
        cached = cache[key]["results"]
        # Cache antigo sem descrição: a busca plana do yt-dlp já traz description
        if cached and not any((r or {}).get("description") for r in cached[:3]):
            force = True
        else:
            return cached
    results = ytdlp_search(query, n=n)
    cache[key] = {"query": query, "n": n, "at": time.time(), "results": results}
    save_json(CACHE_PATH, cache)
    return results


def bank_candidates(tags: list[str] | None = None) -> list[dict]:
    bank = load_json(BANK_PATH, {"videos": []})
    videos = bank.get("videos") or []
    if not tags:
        return list(videos)
    tagset = {t.lower() for t in tags}
    scored = []
    for v in videos:
        vt = {t.lower() for t in (v.get("tags") or [])}
        hit = len(tagset & vt)
        scored.append((hit, v))
    scored.sort(key=lambda x: -x[0])
    return [v for hit, v in scored if hit > 0] or list(videos)


def video_rejected(item: dict) -> bool:
    title = (item.get("title") or "").lower()
    if any(mark in title for mark in ("full course", "complete course", "bootcamp")):
        return True
    if re.search(r"\b\d+\s*hours?\b", title):
        return True
    dur = item.get("durationSec")
    if isinstance(dur, (int, float)) and dur > 45 * 60:
        return True
    try:
        from video_quality import is_junk_video, is_long_course
    except Exception:
        return False
    return bool(is_junk_video(item) or is_long_course(item))


def pick_best(
    queries: list[str],
    want: int = 2,
    used_ids: set[str] | None = None,
    tags: list[str] | None = None,
    use_ytdlp: bool = True,
    force: bool = False,
) -> tuple[list[dict], str]:
    """
    Returns (videos, source) where source is 'ytdlp' | 'mixed' | 'bank'.
    """
    used_ids = used_ids if used_ids is not None else set()
    cache = load_json(CACHE_PATH, {})
    pool: list[dict] = []
    seen_pool: set[str] = set()
    ytdlp_ok = False

    if use_ytdlp:
        for q in queries:
            for item in search_with_cache(q, n=12, cache=cache, force=force):
                vid = item["videoId"]
                if vid in seen_pool or vid in used_ids:
                    continue
                if video_rejected(item):
                    continue
                item = {**item, "_score": score_candidate(item, q)}
                pool.append(item)
                seen_pool.add(vid)
                ytdlp_ok = True
            time.sleep(0.35)  # gentileza com o YouTube

    pool.sort(key=lambda x: -x.get("_score", 0))
    picked: list[dict] = []
    for item in pool:
        if len(picked) >= want:
            break
        clean = {
            "videoId": item["videoId"],
            "title": item["title"],
            "channel": item["channel"],
            "duration": item.get("duration") or "~10m",
            "url": item["url"],
            "why": item.get("why") or "Selecionado por relevância",
        }
        picked.append(clean)
        used_ids.add(item["videoId"])

    source = "ytdlp" if ytdlp_ok and picked else "bank"
    if len(picked) < want:
        # 1) prefer tagged bank  2) any remaining bank video
        for pool in (bank_candidates(tags), bank_candidates(None)):
            query_tokens = set()
            for q in queries:
                query_tokens |= tokenize(q)
            for fb in pool:
                vid = fb.get("videoId")
                if not vid or vid in used_ids or video_rejected(fb):
                    continue
                title_tokens = tokenize(fb.get("title") or "")
                if query_tokens and not (title_tokens & query_tokens):
                    continue
                picked.append(
                    {
                        "videoId": vid,
                        "title": fb.get("title") or vid,
                        "channel": fb.get("channel") or "Curated",
                        "duration": fb.get("duration") or "~10m",
                        "url": fb.get("url") or f"https://www.youtube.com/watch?v={vid}",
                        "why": fb.get("why") or "Fallback do video-bank",
                    }
                )
                used_ids.add(vid)
                if len(picked) >= want:
                    break
            if len(picked) >= want:
                break
        source = "mixed" if ytdlp_ok and picked else "bank"

    return picked[:want], source


def main() -> None:
    parser = argparse.ArgumentParser(description="Search YouTube via yt-dlp")
    parser.add_argument("--query", required=True)
    parser.add_argument("--n", type=int, default=8)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    results = search_with_cache(args.query, n=args.n, force=args.force)
    print(json.dumps(results[: args.n], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
