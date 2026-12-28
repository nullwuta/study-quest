#!/usr/bin/env python3
"""Monta estudos locais das lacunas da Grade sem mapa oficial."""
from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sync"))

import fetch_free_facts as facts  # noqa: E402
import search_videos as videos  # noqa: E402
from local_gap_curricula import STUDIES  # noqa: E402
from video_quality import is_junk_video, is_long_course, is_weak_video  # noqa: E402

STUDIES_DIR = ROOT / "data" / "studies"
REGISTRY = ROOT / "data" / "studies.json"
UA = "StudyQuest/1.0 (local study app; free enrichment; contact: local)"


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def wiki_get(host: str, params: dict) -> dict | None:
    url = f"https://{host}/w/api.php?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except Exception as exc:
            if "429" in str(exc) and attempt < 4:
                time.sleep(4 * (attempt + 1))
                continue
            return None
    return None


def wiki_page(title: str, lang: str = "en") -> dict | None:
    host = "pt.wikipedia.org" if lang == "pt" else "en.wikipedia.org"
    requested = (title or "").strip()
    fragment = ""
    if "#" in requested:
        requested, fragment = requested.split("#", 1)
        fragment = fragment.replace("_", " ").strip()
    data = wiki_get(
        host,
        {
            "action": "query",
            "titles": requested,
            "prop": "extracts|info",
            "inprop": "url",
            "exintro": 1,
            "explaintext": 1,
            "redirects": 1,
            "format": "json",
        },
    )
    if not data:
        return None
    query = data.get("query") or {}
    for red in query.get("redirects") or []:
        if red.get("tofragment") and not fragment:
            fragment = str(red.get("tofragment") or "").replace("_", " ").strip()
    pages = query.get("pages") or {}
    for pid, page in pages.items():
        if str(pid) == "-1":
            continue
        raw = page.get("extract") or ""
        page_title = page.get("title") or requested
        if facts.page_is_disambiguation(str(page_title), raw):
            continue
        full = page.get("fullurl") or (
            f"https://{host}/wiki/" + urllib.parse.quote(str(page_title).replace(" ", "_"), safe="")
        )
        extract_src = raw
        if fragment:
            full_data = wiki_get(
                host,
                {
                    "action": "query",
                    "titles": page_title,
                    "prop": "extracts",
                    "explaintext": 1,
                    "redirects": 1,
                    "format": "json",
                },
            )
            full_extract = ""
            if full_data:
                for full_page in ((full_data.get("query") or {}).get("pages") or {}).values():
                    full_extract = full_page.get("extract") or ""
                    break
            body = facts.section_extract(full_extract, fragment)
            if not body or len(body) < 40:
                continue
            extract_src = body
            full = full.split("#", 1)[0] + "#" + urllib.parse.quote(fragment.replace(" ", "_"), safe="")
        extract = facts.clean_extract(extract_src, limit=4000)
        if not extract or len(extract) < 40:
            continue
        return {"wikiTitle": page_title, "extract": extract, "url": full}
    return None


def pick_video(lesson: dict, used: set[str], context_id: str) -> dict | None:
    queries = [lesson["query"], f"{lesson['title']} {lesson['query']}"]
    pool = []
    for query in queries:
        try:
            pool.extend(videos.search_with_cache(query, n=8))
        except Exception:
            continue
        time.sleep(0.4)
    scored = []
    for item in pool:
        vid = item.get("videoId")
        if not vid or vid in used:
            continue
        if is_junk_video(item) or is_long_course(item):
            continue
        title = item.get("title") or ""
        blob = f"{title} {item.get('description') or ''}".lower()
        keys = [w for w in lesson["query"].lower().replace("-", " ").split() if len(w) > 3]
        hits = sum(1 for w in keys if w in blob)
        if hits < 1 and lesson["title"].lower() not in blob:
            continue
        minutes = 0
        raw_dur = str(item.get("duration") or "")
        digits = "".join(ch for ch in raw_dur if ch.isdigit())
        if digits:
            minutes = int(digits)
        pref = 0 if 3 <= minutes <= 25 else 1
        scored.append((pref, -hits, item))
    scored.sort(key=lambda row: (row[0], row[1]))
    for _pref, _hits, item in scored:
        used.add(item["videoId"])
        return {
            "videoId": item.get("videoId"),
            "title": item.get("title"),
            "channel": item.get("channel") or item.get("uploader") or "",
            "duration": item.get("duration") or "",
            "url": item.get("url") or f"https://www.youtube.com/watch?v={item.get('videoId')}",
            "why": f"local · {lesson['title']}",
        }
    return None


def rotate(options: list[str], seed: str) -> tuple[list[str], int]:
    correct = options[0]
    h = sum(ord(c) for c in seed) % len(options)
    ordered = options[h:] + options[:h]
    return ordered, ordered.index(correct)


def iter_lessons(study: dict):
    for sec in study["sections"]:
        for topic in sec["topics"]:
            for lesson in topic["lessons"]:
                yield sec, topic, lesson


def build_tree(study: dict) -> dict:
    sections = []
    for i, sec in enumerate(study["sections"]):
        topics = []
        for topic in sec["topics"]:
            children = []
            for lesson in topic["lessons"]:
                children.append(
                    {
                        "id": f"{study['id']}-{sec['id']}-{topic['id']}-{lesson['id']}",
                        "title": lesson["title"],
                    }
                )
            topics.append({"id": f"{study['id']}-{topic['id']}", "title": topic["title"], "children": children})
        sections.append(
            {
                "id": f"{study['id']}-{sec['id']}",
                "title": sec["title"],
                "unlockedByDefault": i == 0,
                "topics": topics,
            }
        )
    return {
        "slug": study["id"],
        "title": study["title"],
        "sourceKind": "local",
        "sections": sections,
    }


def lesson_id(study: dict, sec: dict, topic: dict, lesson: dict) -> str:
    return f"{study['id']}-{sec['id']}-{topic['id']}-{lesson['id']}"


def build_study(study: dict, used_videos: set[str]) -> dict:
    folder = STUDIES_DIR / study["id"]
    folder.mkdir(parents=True, exist_ok=True)
    tree = build_tree(study)
    nodes = {}
    questions = {}
    topics_quiz = {}
    missing_wiki = []
    missing_video = []

    for sec, topic, lesson in iter_lessons(study):
        lid = lesson_id(study, sec, topic, lesson)
        wiki = wiki_page(lesson["wiki"], lesson.get("wikiLang") or study.get("wikiLang") or "en")
        if not wiki:
            missing_wiki.append(lid)
            wiki = {"wikiTitle": lesson["wiki"], "extract": "", "url": ""}
        video = pick_video(lesson, used_videos, sec["id"])
        if not video:
            missing_video.append(lid)
        reads = []
        if wiki.get("url"):
            reads.append(
                {
                    "title": f"Wikipedia — {wiki['wikiTitle']}",
                    "url": wiki["url"],
                    "source": "wikipedia",
                    "type": "article",
                }
            )
        if study.get("lawUrl") and sec["id"] in {"dados-pessoais", "bases-direitos", "deveres"}:
            reads.append(
                {
                    "title": "Lei 13.709/2018 — LGPD",
                    "url": study["lawUrl"],
                    "source": "planalto",
                    "type": "article",
                }
            )
        quiz = lesson["quiz"]
        opts, ans = rotate([quiz["correct"]] + list(quiz["wrong"]), lid)
        nodes[lid] = {
            "title": lesson["title"],
            "sectionId": f"{study['id']}-{sec['id']}",
            "topicId": f"{study['id']}-{topic['id']}",
            "summary": lesson["summary"],
            "learn": lesson["learn"],
            "example": lesson["example"],
            "jobBridge": lesson["jobBridge"],
            "check": lesson["check"],
            "videos": [video] if video else [],
            "reads": reads,
            "queries": [lesson["query"]],
            "textCurated": True,
            **(
                {
                    "officialLinks": [
                        {"title": "Lei 13.709/2018 — LGPD", "url": study["lawUrl"]},
                        *(
                            [{"title": "ANPD — página oficial", "url": "https://www.gov.br/anpd/pt-br"}]
                            if lesson.get("id") == "anpd" or lid.endswith("-anpd")
                            else []
                        ),
                    ]
                }
                if study.get("lawUrl")
                else {
                    "officialLinksPending": (
                        "Sem página oficial do conceito. A leitura desta aula fica na Wikipedia já citada."
                    )
                }
            ),
            "source": {
                "kind": "wikipedia",
                "wikiTitle": wiki.get("wikiTitle"),
                "url": wiki.get("url"),
                "extract": wiki.get("extract"),
            },
            "lessonQuiz": {
                "prompt": quiz["prompt"],
                "correct": quiz["correct"],
                "wrong": quiz["wrong"],
                "explain": quiz["explain"],
            },
        }
        questions[lid] = {
            "scenario": lesson["example"],
            "prompt": quiz["prompt"],
            "options": opts,
            "answer": ans,
            "explain": quiz["explain"],
        }

    for sec in study["sections"]:
        for topic in sec["topics"]:
            tid = f"{study['id']}-{topic['id']}"
            kids = topic["lessons"][:3]
            block_qs = []
            for i, lesson in enumerate(kids):
                lid = lesson_id(study, sec, topic, lesson)
                q = questions[lid]
                block_qs.append({**q, "id": f"{tid}::c{i}"})
            topics_quiz[tid] = {"title": topic["title"], "questions": block_qs}

    projects = []
    for proj in study["projects"]:
        projects.append(
            {
                "id": f"proj-{study['id']}-{proj['section']}",
                "afterSectionId": f"{study['id']}-{proj['section']}",
                "title": proj["title"],
                "eyebrow": f"Mini-projeto · {proj['section']}",
                "scenario": proj["scenario"],
                "goal": proj["goal"],
                "constraints": [
                    "Use o vocabulário das aulas desta seção.",
                    "Responda a partir do cenário dado.",
                ],
                "inputNote": "ENTRADA: o cenário acima.",
                "outputNote": "SAÍDA: preencha os campos. Gabarito oculto.",
                "fields": proj["fields"],
                "answer": proj["answer"],
            }
        )

    save_json(folder / "tree.json", tree)
    save_json(
        folder / "topics.json",
        {"version": 1, "schema": "study-topics", "studyId": study["id"], "nodes": nodes},
    )
    save_json(
        folder / "quizzes.json",
        {
            "version": 1,
            "xpPerCorrect": 15,
            "xpPerfectBonus": 40,
            "xpTopicPass": 45,
            "questions": questions,
            "topics": topics_quiz,
        },
    )
    save_json(
        folder / "projects.json",
        {"version": 1, "xpPass": 120, "passRatio": 1, "projects": projects},
    )
    return {
        "id": study["id"],
        "title": study["title"],
        "short": study["short"],
        "kind": "local",
        "status": "ready" if not missing_wiki and not missing_video else "partial",
        "grade": False,
        "sourceUrl": "",
        "tree": f"data/studies/{study['id']}/tree.json",
        "topics": f"data/studies/{study['id']}/topics.json",
        "quizzes": f"data/studies/{study['id']}/quizzes.json",
        "projects": f"data/studies/{study['id']}/projects.json",
        "leafCount": len(nodes),
        "sectionCount": len(study["sections"]),
        "missingWiki": missing_wiki,
        "missingVideo": missing_video,
    }


def upsert(entry: dict) -> None:
    pack = json.loads(REGISTRY.read_text(encoding="utf-8"))
    studies = [row for row in pack.get("studies") or [] if row.get("id") != entry["id"]]
    clean = {k: v for k, v in entry.items() if k not in {"missingWiki", "missingVideo"}}
    studies.append(clean)
    pack["studies"] = studies
    save_json(REGISTRY, pack)


def main() -> None:
    used: set[str] = set()
    report = []
    for study in STUDIES:
        print("building", study["id"], flush=True)
        entry = build_study(study, used)
        upsert(entry)
        report.append(entry)
        print(
            study["id"],
            "lessons",
            entry["leafCount"],
            "wiki-miss",
            entry["missingWiki"],
            "video-miss",
            entry["missingVideo"],
            flush=True,
        )
    save_json(ROOT / "data" / "local-gap-build-report.json", report)


if __name__ == "__main__":
    main()
