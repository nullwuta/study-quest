#!/usr/bin/env python3
"""Monta um estudo Study Quest a partir de uma URL pública do roadmap.sh.

A árvore vem da API do site. Aulas, quizzes e desafios usam Wikipedia, YouTube
(yt-dlp) e o próprio mapa. O gerador é rascunho: aplica o filtro de vídeo e
recusa Wikipedia ausente ou de desambiguação e, se o redirecionamento cai numa seção, grava o fragmento e o texto dessa seção. A revisão aula a aula fecha a
barra de Sistemas de Informação (ver AGENTS.md e LESSON-QUALITY.md).

Uso:
  python sync/ingest_study.py --url https://roadmap.sh/git-github --title "Git"
  python sync/ingest_study.py --url URL --skip-videos --limit 3
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sync"))

import fetch_free_facts as facts  # noqa: E402
import search_videos as videos  # noqa: E402
import video_quality as quality  # noqa: E402
from sync_roadmap import fetch_json, parse_ai_markdown, slugify  # noqa: E402

STUDIES_PATH = ROOT / "data" / "studies.json"
STUDIES_DIR = ROOT / "data" / "studies"
UA = "StudyQuest/1.0 (local study ingest)"
QUIZ_VERSION = 1


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def parse_roadmap_url(url: str) -> dict:
    raw = (url or "").strip()
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    if host not in ("roadmap.sh", "www.roadmap.sh"):
        raise ValueError("Use uma URL de roadmap.sh")
    parts = [p for p in parsed.path.split("/") if p]
    if not parts:
        raise ValueError("URL sem slug do roadmap")
    if parts[0] == "ai":
        slug = parts[-1]
        kind = "ai"
    elif parts[0] in ("api",) and len(parts) >= 2:
        raise ValueError("Cole a URL da página do roadmap, não a da API")
    else:
        slug = parts[-1]
        kind = "official"
    slug = slugify(slug)
    if not re.fullmatch(r"[a-z0-9][a-z0-9\-]{0,80}", slug or ""):
        raise ValueError("Slug inválido")
    return {"kind": kind, "slug": slug, "sourceUrl": raw}


def ensure_children(tree: dict) -> dict:
    for sec in tree.get("sections") or []:
        for topic in sec.get("topics") or []:
            kids = topic.get("children") or []
            if not kids:
                topic["children"] = [
                    {"id": f"{topic['id']}--aula", "title": topic.get("title") or topic["id"]}
                ]
    if tree.get("sections"):
        tree["sections"][0]["unlockedByDefault"] = True
    return tree


def fetch_ai_tree(slug: str) -> dict:
    payload = fetch_json(f"https://roadmap.sh/api/v1-get-ai-roadmap-by-slug/{slug}")
    tree = parse_ai_markdown(payload.get("data") or "", slug)
    tree["title"] = payload.get("title") or tree.get("title") or slug
    tree["sourceTitle"] = tree["title"]
    tree["syncedAt"] = now_iso()
    tree["sourceKind"] = "ai"
    return ensure_children(tree)


def fetch_official_as_sections(slug: str) -> dict:
    req = urllib.request.Request(
        f"https://roadmap.sh/api/v1-official-roadmap/{slug}",
        headers={"User-Agent": UA},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = json.load(resp)
    nodes = payload.get("nodes") or []
    by_id = {n.get("id"): n for n in nodes if n.get("id")}
    title_obj = payload.get("title") or {}
    title = title_obj.get("page") or title_obj.get("card") or slug

    def ypos(node: dict) -> float:
        return float((node.get("position") or {}).get("y") or 0)

    def label_of(node: dict) -> str:
        return ((node.get("data") or {}).get("label") or "").strip()

    parent: dict[str, str] = {}
    for edge in payload.get("edges") or []:
        src = by_id.get(edge.get("source"))
        dst = by_id.get(edge.get("target"))
        if not src or not dst:
            continue
        st, dt = src.get("type"), dst.get("type")
        if st == "topic" and dt == "subtopic":
            parent[dst["id"]] = src["id"]
        elif st == "subtopic" and dt == "topic":
            parent.setdefault(src["id"], dst["id"])

    changed = True
    while changed:
        changed = False
        for edge in payload.get("edges") or []:
            src_id, dst_id = edge.get("source"), edge.get("target")
            src, dst = by_id.get(src_id), by_id.get(dst_id)
            if not src or not dst:
                continue
            if src.get("type") == "subtopic" and dst.get("type") == "subtopic":
                if src_id in parent and dst_id not in parent:
                    parent[dst_id] = parent[src_id]
                    changed = True
                elif dst_id in parent and src_id not in parent:
                    parent[src_id] = parent[dst_id]
                    changed = True

    # Muitos subtópicos do roadmap oficial não têm aresta: agrupa pelo tópico mais perto.
    topic_nodes_raw = [n for n in nodes if n.get("type") == "topic" and label_of(n)]

    def nearest_topic(node: dict) -> str | None:
        if not topic_nodes_raw:
            return None
        nx = float((node.get("position") or {}).get("x") or 0)
        ny = ypos(node)
        best = None
        best_d = None
        for topic in topic_nodes_raw:
            tx = float((topic.get("position") or {}).get("x") or 0)
            ty = ypos(topic)
            dist = (tx - nx) ** 2 + (ty - ny) ** 2
            if best_d is None or dist < best_d:
                best_d = dist
                best = topic["id"]
        return best

    labels = []
    for node in nodes:
        if node.get("type") not in ("label", "section"):
            continue
        name = label_of(node)
        if not name or name.lower() in ("vertical node", "horizontal node"):
            continue
        labels.append((ypos(node), name))
    labels.sort()

    def section_name_for(y: float) -> str:
        chosen = title
        for ly, name in labels:
            if ly <= y + 40:
                chosen = name
            else:
                break
        return chosen

    sections: list[dict] = []
    section_by_name: dict[str, dict] = {}

    def section_for(name: str) -> dict:
        if name in section_by_name:
            return section_by_name[name]
        sec = {
            "id": slugify(name) or f"secao-{len(sections) + 1}",
            "title": name,
            "unlockedByDefault": False,
            "topics": [],
        }
        base = sec["id"]
        n = 2
        existing = {s["id"] for s in sections}
        while sec["id"] in existing:
            sec["id"] = f"{base}-{n}"
            n += 1
        sections.append(sec)
        section_by_name[name] = sec
        return sec

    topics = [n for n in nodes if n.get("type") == "topic" and label_of(n)]
    topics.sort(key=lambda n: (ypos(n), float((n.get("position") or {}).get("x") or 0)))
    topic_nodes: dict[str, dict] = {}
    for node in topics:
        sec = section_for(section_name_for(ypos(node)))
        item = {"id": node["id"], "title": label_of(node), "children": []}
        sec["topics"].append(item)
        topic_nodes[node["id"]] = item

    orphans: list[dict] = []
    subtopics = [n for n in nodes if n.get("type") == "subtopic" and label_of(n)]
    subtopics.sort(key=lambda n: (ypos(n), float((n.get("position") or {}).get("x") or 0)))
    for node in subtopics:
        child = {"id": node["id"], "title": label_of(node)}
        owner_id = parent.get(node["id"]) or nearest_topic(node)
        owner = topic_nodes.get(owner_id or "")
        if owner is not None:
            owner["children"].append(child)
        else:
            orphans.append(child)
    if orphans:
        sec = section_for(title)
        sec["topics"].append({"id": slugify(f"{slug}-outros") or "outros", "title": "Outros", "children": orphans})

    tree = {
        "slug": slug,
        "title": title,
        "sourceKind": "official",
        "syncedAt": now_iso(),
        "sections": [s for s in sections if s.get("topics")],
    }
    if not tree["sections"]:
        raise ValueError("Roadmap oficial sem tópicos utilizáveis")
    return ensure_children(tree)


def fetch_tree(meta: dict) -> dict:
    if meta["kind"] == "ai":
        return fetch_ai_tree(meta["slug"])
    try:
        return fetch_official_as_sections(meta["slug"])
    except Exception:
        # alguns links personalizados usam o endpoint de IA
        return fetch_ai_tree(meta["slug"])


def iter_leaves(tree: dict) -> list[dict]:
    out = []
    for sec in tree.get("sections") or []:
        for topic in sec.get("topics") or []:
            for child in topic.get("children") or []:
                out.append(
                    {
                        "id": child["id"],
                        "title": child.get("title") or child["id"],
                        "sectionId": sec["id"],
                        "sectionTitle": sec.get("title") or sec["id"],
                        "topicId": topic["id"],
                        "topicTitle": topic.get("title") or topic["id"],
                    }
                )
    return out


def first_sentence(text: str) -> str:
    text = re.sub(r"\s+", " ", (text or "").strip())
    if not text:
        return ""
    part = re.split(r"(?<=[.!?])\s+", text, maxsplit=1)[0]
    return part[:220]


def hit_matches(query: str, cand: str, hit: dict) -> bool:
    """Aceita a página resolvida; redirecionamento para seção vale se o fragmento é o conceito."""
    wiki = hit.get("wikiTitle") or cand
    if fact_matches(query, wiki):
        return True
    fragment = hit.get("fragment") or ""
    if not fragment:
        return False
    return (
        fact_matches(query, fragment)
        or fact_matches(cand, fragment)
        or fact_matches(query, cand)
    )


def fact_matches(query: str, wiki_title: str) -> bool:
    if not facts.wiki_title_related(query, wiki_title):
        return False
    long_tokens = {t for t in re.findall(r"[a-z0-9]+", (query or "").lower()) if len(t) >= 4}
    if not long_tokens:
        return True
    wiki_tokens = set(re.findall(r"[a-z0-9]+", (wiki_title or "").lower()))
    compact = re.sub(r"[^a-z0-9]+", "", (wiki_title or "").lower())
    return bool(long_tokens & wiki_tokens) or any(tok in compact for tok in long_tokens)


def wiki_query(title: str) -> str:
    text = re.sub(r"[?!.,;:]+", " ", title or "")
    text = re.sub(
        r"^(what is|what are|why use|why|how to|introduction to|intro to)\s+",
        "",
        text.strip(),
        flags=re.I,
    )
    return re.sub(r"\s+", " ", text).strip() or title


def wiki_search_related(query: str) -> str | None:
    q = urllib.parse.urlencode(
        {
            "action": "opensearch",
            "search": query,
            "limit": 8,
            "namespace": 0,
            "format": "json",
        }
    )
    data = facts.http_get_json(f"https://en.wikipedia.org/w/api.php?{q}")
    if not isinstance(data, list) or len(data) < 2:
        return None
    for found in data[1] or []:
        if str(found).lower().endswith("(disambiguation)"):
            continue
        if fact_matches(query, found):
            return found
    return None


def resolve_fact(title: str, topic: str, study_title: str) -> dict | None:
    cleaned = wiki_query(title)
    candidates = [cleaned, title, f"{cleaned} {study_title}"]
    tried = set()
    for cand in candidates:
        if not cand or cand in tried:
            continue
        tried.add(cand)
        hit = facts.wiki_summary(cand)
        if hit and facts.page_is_disambiguation(hit.get("wikiTitle") or cand, hit.get("extract") or ""):
            hit = None
        if hit and hit_matches(cleaned, cand, hit):
            return hit
        found = wiki_search_related(cand)
        if found and found not in tried:
            tried.add(found)
            hit = facts.wiki_summary(found)
            if hit and facts.page_is_disambiguation(hit.get("wikiTitle") or found, hit.get("extract") or ""):
                hit = None
            if hit and hit_matches(cleaned, found, hit):
                return hit
        time.sleep(0.12)
    return None


def lesson_from_leaf(leaf: dict, study_title: str, fact: dict | None) -> dict:
    title = leaf["title"]
    extract = (fact or {}).get("extract") or ""
    hook = first_sentence(extract)
    second = ""
    if extract:
        parts = re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", extract.strip()))
        if len(parts) > 1:
            second = clip(parts[1], 180)
    terms = facts.key_terms(extract, title) if extract else [title]
    term_bit = ", ".join(terms[:3]) if terms else title
    section = leaf.get("sectionTitle") or leaf["topicTitle"]
    # Base automática: rascunho. A revisão reescreve cada aula no padrão de LESSON-QUALITY.md.
    if hook:
        summary = f"{title}, em {study_title}, trata deste ponto: {hook}"
        if second:
            summary += f" {second}"
    else:
        summary = (
            f"{title} é uma aula de “{leaf['topicTitle']}” em {study_title}. "
            f"A revisão precisa explicar o conceito com um caso próprio deste estudo."
        )
    example = (
        f"Caso de “{title}” em {study_title}, bloco “{leaf['topicTitle']}”: "
        f"descreva uma situação concreta deste estudo em que {title} muda a decisão."
    )
    reads = []
    if fact and fact.get("url"):
        reads.append(
            {
                "title": f"Wikipedia — {fact.get('wikiTitle') or title}",
                "url": fact["url"],
                "type": "article",
                "source": "free",
            }
        )
    reads.append(
        {
            "title": f"roadmap.sh — {study_title}",
            "url": leaf.get("sourceUrl") or "https://roadmap.sh",
            "type": "roadmap",
            "source": "free",
        }
    )
    return {
        "title": title,
        "sectionId": leaf["sectionId"],
        "topicId": leaf["topicId"],
        "summary": summary,
        "learn": [
            f"Explicar {title} com um fato da fonte e um caso de {study_title}",
            f"Mostrar o que muda em “{leaf['topicTitle']}” quando {title} entra",
            f"Nomear o erro de {section} se {title} for ignorado",
        ],
        "example": example,
        "jobBridge": (
            f"Na próxima tarefa de {study_title}, use {title} para decidir um passo concreto "
            f"de “{leaf['topicTitle']}” e registre o critério de pronto."
        ),
        "check": f"Qual decisão de “{leaf['topicTitle']}” muda quando {title} fica claro?",
        "videos": [],
        "queries": study_video_queries(title, study_title, section, leaf.get("topicTitle") or ""),
        "sectionTitle": section,
        "reads": reads,
        "officialLinks": [
            {
                "title": f"roadmap.sh — {study_title}",
                "url": leaf.get("sourceUrl") or "https://roadmap.sh",
            }
        ],
        "source": {
            "wikiTitle": (fact or {}).get("wikiTitle"),
            "url": (fact or {}).get("url") or "",
            "keyTerms": terms[:6],
            "ptHook": hook,
            "extract": facts.clean_extract(extract, 500) if extract else "",
        },
        "estimatedMinutes": 15,
    }


def clip(text: str, n: int = 140) -> str:
    text = re.sub(r"\s+", " ", (text or "").strip())
    if len(text) <= n:
        return text
    return text[: n - 1].rsplit(" ", 1)[0] + "…"


def rotate(options: list[str], seed: str) -> tuple[list[str], int]:
    correct = options[0]
    h = sum(ord(c) for c in seed) % len(options)
    ordered = options[h:] + options[:h]
    return ordered, ordered.index(correct)


def build_quizzes(tree: dict, nodes: dict, study_title: str) -> dict:
    questions = {}
    leaves = iter_leaves(tree)
    titles = [leaf["title"] for leaf in leaves]
    for leaf in leaves:
        node = nodes.get(leaf["id"]) or {}
        fact = first_sentence((node.get("source") or {}).get("extract") or "") or first_sentence(
            node.get("summary") or ""
        )
        learn = [str(x).strip() for x in (node.get("learn") or []) if str(x).strip()]
        correct = clip(learn[0] if learn else (fact or f"Aplicar {leaf['title']} no caso do estudo."), 140)
        siblings = [
            other
            for other in leaves
            if other["topicId"] == leaf["topicId"] and other["id"] != leaf["id"]
        ]
        pool = siblings + [other for other in leaves if other["id"] != leaf["id"] and other not in siblings]
        wrong = []
        for other in pool:
            other_node = nodes.get(other["id"]) or {}
            other_learn = [str(x).strip() for x in (other_node.get("learn") or []) if str(x).strip()]
            other_tip = other_learn[0] if other_learn else ""
            if other_tip and other_tip != correct:
                wrong.append(clip(other_tip, 140))
            else:
                wrong.append(clip(f"{other['title']} substitui {leaf['title']} e dispensa o critério.", 140))
            if len(wrong) == 3:
                break
        while len(wrong) < 3:
            wrong.append(f"Basta reconhecer o nome {leaf['title']} no mapa, sem exemplo nem critério.")
        # distrator não pode repetir a resposta
        wrong = [w for w in wrong if w != correct][:3]
        while len(wrong) < 3:
            wrong.append("A ferramenta resolve o caso sozinha, sem definir o conceito.")
        opts, ans = rotate([correct] + wrong[:3], leaf["id"])
        questions[leaf["id"]] = {
            "scenario": node.get("example") or f"Caso de estudo em {study_title}: {leaf['topicTitle']}.",
            "prompt": node.get("check") or f"Qual ação mostra “{leaf['title']}” neste caso?",
            "options": opts,
            "answer": ans,
            "explain": clip(node.get("summary") or correct, 280),
        }
    topics = {}
    for sec in tree.get("sections") or []:
        for topic in sec.get("topics") or []:
            kids = topic.get("children") or []
            tid = topic["id"]
            title = topic.get("title") or tid
            first = kids[0]["title"] if kids else title
            last = kids[-1]["title"] if kids else title
            names = ", ".join((k.get("title") or k["id"]) for k in kids[:4]) or title
            q1_opts, q1_ans = rotate(
                [
                    f"Explicar “{title}” ligando {names}.",
                    "Marcar as aulas como feitas sem abrir o material.",
                    "Pular o bloco e ir direto para a ferramenta.",
                    "Decorar a lista sem ligar os itens entre si.",
                ],
                tid + ":1",
            )
            q2_opts, q2_ans = rotate(
                [
                    f"Começar por “{first}” e só avançar com o critério da aula.",
                    "Escolher o item mais longo do mapa.",
                    "Ignorar a ordem e misturar todos os blocos.",
                    "Assistir um vídeo qualquer e marcar o bloco.",
                ],
                tid + ":2",
            )
            q3_opts, q3_ans = rotate(
                [
                    f"Mostrar como “{first}” chega até “{last}” com um critério de checagem.",
                    "Entregar só o nome da tecnologia.",
                    "Pedir a resposta pronta sem critério de aceite.",
                    "Repetir o título do bloco como se fosse a solução.",
                ],
                tid + ":3",
            )
            topics[tid] = {
                "title": title,
                "questions": [
                    {
                        "id": f"{tid}::scope",
                        "scenario": f"Você terminou as aulas de “{title}” em {study_title}. O bloco cobre {names}.",
                        "prompt": "O que significa ter fechado o bloco?",
                        "options": q1_opts,
                        "answer": q1_ans,
                        "explain": f"Fechar “{title}” é explicar a ligação entre {names}, não marcar checkbox.",
                    },
                    {
                        "id": f"{tid}::start",
                        "scenario": f"Um colega pede para começar “{title}” do jeito mais seguro.",
                        "prompt": "Qual é o primeiro passo coerente?",
                        "options": q2_opts,
                        "answer": q2_ans,
                        "explain": f"A ordem do mapa existe para “{first}” ancorar o restante.",
                    },
                    {
                        "id": f"{tid}::apply",
                        "scenario": f"Precisa demonstrar “{title}” num caso real de {study_title}.",
                        "prompt": "Como você mostra que aprendeu?",
                        "options": q3_opts,
                        "answer": q3_ans,
                        "explain": f"Aprender “{title}” vira prática quando “{first}” e “{last}” aparecem com critério.",
                    },
                ],
            }
    return {
        "version": QUIZ_VERSION,
        "xpPerCorrect": 15,
        "xpPerfectBonus": 40,
        "xpTopicPass": 45,
        "note": "Quizzes gerados com fato da aula e distratores do mesmo bloco.",
        "questions": questions,
        "topics": topics,
    }


def build_projects(tree: dict, study_title: str) -> dict:
    projects = []
    for sec in tree.get("sections") or []:
        leaves = []
        for topic in sec.get("topics") or []:
            for child in topic.get("children") or []:
                leaves.append(child.get("title") or child["id"])
        anchors = leaves[:6] or [sec.get("title") or sec["id"]]
        groups = [[name, name.lower()] for name in anchors[:4]]
        projects.append(
            {
                "id": f"proj-{sec['id']}",
                "afterSectionId": sec["id"],
                "title": f"Mapa prático · {sec.get('title')}",
                "eyebrow": f"Mini-projeto · {sec.get('title')}",
                "scenario": (
                    f"Em {study_title}, a seção “{sec.get('title')}” precisa ser aplicada antes da ferramenta. "
                    f"A pessoa pediu o atalho. Monte a seção com estes conceitos: {', '.join(anchors)}. "
                    f"A saída tem de mostrar o que entra, a ordem e como conferir o resultado."
                ),
                "goal": "Monte a estrutura da seção. A entrada está no cenário; a saída são os campos. Sem entregar código.",
                "constraints": [
                    "Use o vocabulário desta seção.",
                    "Listas em palavras-chave separadas por vírgula.",
                    "Não pule para uma ferramenta antes de nomear o conceito.",
                ],
                "inputNote": "ENTRADA: o caso descrito no cenário.",
                "outputNote": "SAÍDA: preencha os campos. O gabarito fica oculto.",
                "fields": [
                    {
                        "id": "conceitos",
                        "label": "Conceitos da seção",
                        "hint": "Nomes que esta seção ensinou",
                        "type": "tokens",
                        "placeholder": ", ".join(anchors[:3]),
                    },
                    {
                        "id": "ordem",
                        "label": "Ordem de uso",
                        "hint": "O que vem antes da ferramenta",
                        "type": "choice",
                        "options": [
                            {"value": "conceito", "label": "Conceito e critério, depois a ferramenta"},
                            {"value": "atalho", "label": "Ferramenta primeiro, conceito depois"},
                            {"value": "pular", "label": "Pular a seção e marcar como feita"},
                        ],
                    },
                    {
                        "id": "checagem",
                        "label": "Como conferir",
                        "hint": "Sinais de que o resultado ficou certo",
                        "type": "tokens",
                        "placeholder": "exemplo, critério, resultado",
                    },
                ],
                "answer": {
                    "conceitos": {"anyOf": groups, "minGroups": min(2, len(groups) or 1)},
                    "ordem": {"equals": "conceito"},
                    "checagem": {
                        "anyOf": [["exemplo"], ["criterio", "critério", "aceite"], ["resultado", "saida", "saída"]],
                        "minGroups": 1,
                    },
                },
                "hintsOnFail": [
                    "Releia os títulos das aulas desta seção.",
                    "O critério vem antes da ferramenta.",
                ],
            }
        )
    return {
        "version": 1,
        "xpPass": 120,
        "passRatio": 1,
        "note": "Desafios por seção, com âncoras reais do mapa e gabarito oculto.",
        "projects": projects,
    }


def write_status(study_id: str, payload: dict) -> None:
    save_json(STUDIES_DIR / study_id / "status.json", payload)


def upsert_registry(entry: dict) -> None:
    reg = load_json(STUDIES_PATH, {"version": 1, "defaultStudyId": "information-systems", "studies": []})
    studies = [s for s in reg.get("studies") or [] if s.get("id") != entry["id"]]
    studies.append(entry)
    reg["studies"] = studies
    save_json(STUDIES_PATH, reg)


def study_video_queries(title: str, study_title: str, section: str, topic: str) -> list[str]:
    section = section or topic or study_title
    return [
        f"{title} {study_title} concepts and examples".strip(),
        f"how {title} is used in {section}".strip(),
        f"{title} {topic or section} case".strip(),
    ]


def video_fits_lesson(title: str, item: dict, study_id: str) -> bool:
    if not item or not item.get("videoId"):
        return False
    if videos.video_rejected(item):
        return False
    if quality.is_junk_video(item) or quality.is_long_course(item):
        return False
    if quality.off_topic_reason(title, item, study_id):
        return False
    return not quality.is_weak_video(title, item, context_id=study_id)


def pick_study_videos(title: str, queries: list[str], study_id: str, used: set[str], want: int = 2) -> list[dict]:
    cache = videos.load_json(videos.CACHE_PATH, {})
    ranked: list[tuple[float, dict]] = []
    seen: set[str] = set()
    for query in queries:
        for item in videos.search_with_cache(query, n=12, cache=cache):
            vid = item.get("videoId")
            if not vid or vid in used or vid in seen:
                continue
            seen.add(vid)
            if not video_fits_lesson(title, item, study_id):
                continue
            score = quality.score_candidate(item, title, study_id)
            ranked.append((score, item))
        time.sleep(0.2)
    ranked.sort(key=lambda pair: -pair[0])
    picked = []
    for _score, item in ranked:
        picked.append(
            {
                "videoId": item["videoId"],
                "title": item.get("title") or title,
                "channel": item.get("channel") or "YouTube",
                "duration": item.get("duration") or "~?m",
                "url": item.get("url") or f"https://www.youtube.com/watch?v={item['videoId']}",
                "why": f"Filtro da aula: {title}",
            }
        )
        used.add(item["videoId"])
        if len(picked) >= want:
            break
    return picked


def fill_videos(study_id: str, nodes: dict, study_title: str, limit: int | None) -> int:
    used: set[str] = set()
    filled = 0
    items = list(nodes.items())
    if limit:
        items = items[:limit]
    for i, (nid, node) in enumerate(items, 1):
        title = node.get("title") or nid
        section = node.get("sectionTitle") or study_title
        queries = node.get("queries") or study_video_queries(title, study_title, section, "")
        node["queries"] = queries
        picked = pick_study_videos(title, queries, study_id, used, want=2)
        node["videos"] = picked
        if picked:
            filled += 1
        write_status(
            study_id,
            {
                "id": study_id,
                "status": "filling",
                "phase": "videos",
                "message": f"Vídeos {i}/{len(items)}",
                "progress": int(55 + 40 * i / max(1, len(items))),
                "updatedAt": now_iso(),
            },
        )
    return filled


def ingest(url: str, title: str = "", skip_videos: bool = False, limit: int | None = None) -> dict:
    meta = parse_roadmap_url(url)
    study_id = meta["slug"]
    if study_id in ("information-systems", "information-systems-m21g9"):
        raise ValueError("Sistemas de Informação já é a trilha principal")
    folder = STUDIES_DIR / study_id
    folder.mkdir(parents=True, exist_ok=True)
    write_status(study_id, {"id": study_id, "status": "running", "phase": "tree", "message": "Baixando roadmap…", "progress": 8, "updatedAt": now_iso()})
    tree = fetch_tree(meta)
    study_title = (title or tree.get("title") or study_id).strip()
    tree["sourceUrl"] = meta["sourceUrl"]
    save_json(folder / "tree.json", tree)

    leaves = iter_leaves(tree)
    if limit:
        leaves = leaves[:limit]
    nodes = {}
    for i, leaf in enumerate(leaves, 1):
        leaf = {**leaf, "sourceUrl": meta["sourceUrl"]}
        write_status(
            study_id,
            {
                "id": study_id,
                "status": "running",
                "phase": "lessons",
                "message": f"Aula {i}/{len(leaves)} · {leaf['title']}",
                "progress": int(12 + 40 * i / max(1, len(leaves))),
                "updatedAt": now_iso(),
            },
        )
        fact = None
        try:
            fact = resolve_fact(leaf["title"], leaf["topicTitle"], study_title)
        except Exception:
            fact = None
        nodes[leaf["id"]] = lesson_from_leaf(leaf, study_title, fact)

    # aulas fora do limite continuam no mapa, com texto base
    if limit:
        for leaf in iter_leaves(tree):
            if leaf["id"] not in nodes:
                nodes[leaf["id"]] = lesson_from_leaf({**leaf, "sourceUrl": meta["sourceUrl"]}, study_title, None)

    topics = {
        "version": 1,
        "schema": "study-topics",
        "studyId": study_id,
        "nodes": nodes,
    }
    save_json(folder / "topics.json", topics)
    save_json(folder / "quizzes.json", build_quizzes(tree, nodes, study_title))
    save_json(folder / "projects.json", build_projects(tree, study_title))

    entry = {
        "id": study_id,
        "title": study_title,
        "short": study_title,
        "kind": meta["kind"],
        "status": "partial",
        "grade": False,
        "sourceUrl": meta["sourceUrl"],
        "tree": f"data/studies/{study_id}/tree.json",
        "topics": f"data/studies/{study_id}/topics.json",
        "quizzes": f"data/studies/{study_id}/quizzes.json",
        "projects": f"data/studies/{study_id}/projects.json",
        "leafCount": len(iter_leaves(tree)),
        "sectionCount": len(tree.get("sections") or []),
    }
    upsert_registry(entry)
    write_status(study_id, {"id": study_id, "status": "partial", "phase": "base", "message": "Base pronta. Completando vídeos…", "progress": 55, "updatedAt": now_iso()})

    if not skip_videos:
        filled = fill_videos(study_id, nodes, study_title, limit)
        topics["nodes"] = nodes
        save_json(folder / "topics.json", topics)
        missing_video = sum(1 for n in nodes.values() if not (n.get("videos") or []))
        thin = sum(1 for n in nodes.values() if len(n.get("summary") or "") < 80)
        entry["videoLessons"] = filled
        # Vídeo completo ainda não é barra SI: o texto precisa de revisão aula a aula.
        entry["status"] = "partial"
        entry["needsLessonReview"] = True
        upsert_registry(entry)
    write_status(
        study_id,
        {
            "id": study_id,
            "status": entry["status"],
            "phase": "done",
            "message": "Estudo disponível",
            "progress": 100,
            "updatedAt": now_iso(),
        },
    )
    return entry


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingere um roadmap.sh como estudo")
    parser.add_argument("--url", required=True)
    parser.add_argument("--title", default="")
    parser.add_argument("--skip-videos", action="store_true")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    entry = ingest(args.url, args.title, skip_videos=args.skip_videos, limit=args.limit or None)
    print(json.dumps({"ok": True, "study": entry}, ensure_ascii=False))


if __name__ == "__main__":
    main()
