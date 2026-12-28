#!/usr/bin/env python3
"""
Curadoria nível Trilha SI para 1 roadmap do catálogo.
Wikipedia + keyTerms + summary/learn/reads + vídeo (bank) + quiz enriquecido.

Uso:
  python sync/curate_catalog_si.py --slug html
  python sync/curate_catalog_si.py --slug python --force
  python sync/curate_catalog_si.py --slug html --status-only

Status: data/catalog-curate-status/{slug}.json
Pack:   data/catalog-content/{slug}.json  (siLevelCurated=true)
Facts:  data/catalog-facts/{slug}.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sync"))

from enrich_catalog_content import build_pack, fetch  # noqa: E402
from fetch_free_facts import key_terms, pt_hook, resolve_fact  # noqa: E402
from official_topic_resources import (  # noqa: E402
    fetch_official_topic,
    merge_reads,
    merge_videos,
    split_resources,
)
from search_videos import BANK_PATH, load_json, save_json  # noqa: E402
from video_quality import VIDEO_QUALITY_VERSION, pick_best_video  # noqa: E402

OUT_DIR = ROOT / "data" / "catalog-content"
FACTS_DIR = ROOT / "data" / "catalog-facts"
STATUS_DIR = ROOT / "data" / "catalog-curate-status"
CURATE_VERSION = 6
VIDEO_CURATE_VERSION = VIDEO_QUALITY_VERSION  # mesmo padrão da Trilha SI


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def status_path(slug: str) -> Path:
    return STATUS_DIR / f"{slug}.json"


def write_status(slug: str, **kwargs) -> None:
    STATUS_DIR.mkdir(parents=True, exist_ok=True)
    path = status_path(slug)
    prev = {}
    if path.exists():
        try:
            prev = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            prev = {}
    prev.update(kwargs)
    prev["slug"] = slug
    prev["updatedAt"] = now_iso()
    path.write_text(json.dumps(prev, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_status(slug: str) -> dict:
    path = status_path(slug)
    if not path.exists():
        return {"slug": slug, "status": "idle"}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {"slug": slug, "status": "idle"}


def ensure_base_pack(slug: str) -> dict:
    path = OUT_DIR / f"{slug}.json"
    if path.exists():
        pack = json.loads(path.read_text(encoding="utf-8"))
        if pack.get("nodes"):
            return pack
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    payload = fetch(slug)
    pack = build_pack(slug, payload)
    path.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return pack


def enrich_quiz(title: str, slug: str, nid: str, terms: list[str], summary: str) -> dict:
    mode = sum(ord(c) for c in nid) % 3
    term_bit = f" (âncoras: {', '.join(terms[:3])})" if terms else ""
    scenario = (
        f"No trabalho, um pedido envolve “{title}” no roadmap {slug}{term_bit}. "
        "Há prazo e alguém quer pular critério de aceite."
    )
    if mode == 0:
        prompt = f"Qual próxima ação está alinhada com “{title}”?"
        correct = f"Definir critério de pronto e aplicar “{title}” antes de construir/entregar"
        wrong = [
            f"Abrir a ferramenta primeiro e só depois pensar em “{title}”",
            "Pedir ao agent gerar tudo sem contexto nem restrições",
            f"Marcar Done em “{title}” sem exemplo verificável",
        ]
    elif mode == 1:
        prompt = f"Qual o risco principal se ignorar “{title}” neste caso?"
        correct = f"Entregar/decidir no escuro — falha ligada a “{title}” aparece tarde"
        wrong = [
            "Nenhum — prazo importa mais que o conceito",
            "Só estético: a tela fica feia, o processo segue",
            "Só de documentação; produção se corrige sozinha",
        ]
    else:
        prompt = f"O que “{title}” significa na prática?"
        correct = f"Uma prática/conceito a aplicar com exemplo e risco claros no ciclo de trabalho"
        wrong = [
            f"Só o nome da ferramenta que substitui “{title}”",
            "Jargão de slide sem efeito em entrada/processo/saída",
            f"Algo só do gerente — quem constrói pode ignorar “{title}”",
        ]
    opts = [correct] + wrong
    rot = sum(ord(c) for c in nid) % 4
    opts = opts[rot:] + opts[:rot]
    first = re.split(r"(?<=[.!?])\s+", (summary or "").strip(), maxsplit=1)[0].strip()
    explain = (first[:220] + ("…" if len(first) > 220 else "")) or f"Revise “{title}”."
    if terms:
        explain += " Termos-âncora: " + ", ".join(terms[:4]) + "."
    return {
        "scenario": scenario,
        "prompt": prompt,
        "options": opts,
        "answer": opts.index(correct),
        "explain": explain,
    }


def curate_slug(slug: str, *, force: bool = False, video_limit: int = 40) -> dict:
    slug = (slug or "").strip().lower()
    if not slug or "/" in slug or ".." in slug:
        write_status(slug or "?", status="error", message="slug inválido")
        return {"ok": False, "message": "slug inválido"}

    pack_path = OUT_DIR / f"{slug}.json"
    if pack_path.exists() and not force:
        prev = json.loads(pack_path.read_text(encoding="utf-8"))
        if (
            prev.get("siLevelCurated")
            and int(prev.get("curateVersion") or 0) >= CURATE_VERSION
            and int(prev.get("videoCurateVersion") or 0) >= VIDEO_CURATE_VERSION
        ):
            write_status(
                slug,
                status="done",
                progress=100,
                message="Já curado no nível SI (vídeos OK)",
                nodes=len(prev.get("nodes") or {}),
            )
            return {"ok": True, "skipped": True, "slug": slug, "nodes": len(prev.get("nodes") or {})}

    write_status(
        slug,
        status="running",
        progress=1,
        message="Preparando pack base…",
        startedAt=now_iso(),
        error=None,
    )

    try:
        pack = ensure_base_pack(slug)
    except Exception as e:  # noqa: BLE001
        write_status(slug, status="error", progress=0, message=str(e), error=str(e))
        return {"ok": False, "message": str(e)}

    nodes = pack.get("nodes") or {}
    order = pack.get("order") or list(nodes.keys())
    total = max(1, len(order))
    facts_by_id: dict = {}
    # Reusa facts se já curado (só melhora vídeos / bump de versão)
    reuse_facts = (
        not force
        and pack.get("siLevelCurated")
        and int(pack.get("curateVersion") or 0) >= 3
    )
    facts_file = FACTS_DIR / f"{slug}.json"
    if reuse_facts and facts_file.exists():
        try:
            facts_by_id = json.loads(facts_file.read_text(encoding="utf-8")).get("byId") or {}
        except Exception:
            facts_by_id = {}

    bank_raw = load_json(BANK_PATH, {"videos": []})
    bank_by_id = {
        v["videoId"]: v for v in (bank_raw.get("videos") or []) if v.get("videoId")
    }
    used_videos: set[str] = set()
    ok_facts = 0
    with_vid = 0
    yt_searches = 0

    for i, nid in enumerate(order):
        node = nodes.get(nid) or {}
        title = (node.get("title") or nid).strip()
        pct = int(5 + (i / total) * 85)
        write_status(
            slug,
            status="running",
            progress=pct,
            message=f"Curando {i + 1}/{total}: {title}",
            current=title,
        )

        terms: list[str] = []
        prev_fact = facts_by_id.get(nid) if reuse_facts else None
        hit = None
        if prev_fact and prev_fact.get("ok") and prev_fact.get("extract"):
            hit = {
                "wikiTitle": prev_fact.get("wikiTitle"),
                "extract": prev_fact.get("extract"),
                "url": prev_fact.get("url"),
                "description": "",
            }
            terms = list(prev_fact.get("keyTerms") or [])
        else:
            try:
                hit = resolve_fact(title, pack.get("title") or slug, use_aliases=False)
            except Exception:  # noqa: BLE001
                hit = None

        # Recursos oficiais do roadmap.sh (artigos + vídeos do subtópico)
        official = fetch_official_topic(slug, nid)
        off_articles, off_videos, off_desc = split_resources(official)

        if hit and hit.get("extract"):
            if not terms:
                terms = key_terms(hit["extract"], title)
            hook = pt_hook(title, hit["extract"], hit.get("description") or "")
            # Prefer description oficial quando existir (mais alinhada ao mapa)
            if off_desc and len(off_desc) > 40:
                # tira markdown # título
                clean = re.sub(r"^#+\s*", "", off_desc.strip())
                clean = re.sub(r"\n+", " ", clean)
                summary = (
                    f"{clean[:320]}{'…' if len(clean) > 320 else ''} "
                    f"No ciclo: use “{title}” para decidir o próximo passo — não só decorar."
                )
            else:
                summary = (
                    f"{hook} "
                    f"No roadmap “{pack.get('title') or slug}”, {title} serve para decidir o próximo passo "
                    f"no ciclo conversa → proposta → build → feedback — não só decorar o rótulo."
                )
            learn = [
                f"Conectar {title} a termos reais ({', '.join(terms[:3]) or 'conceito'}) antes da ferramenta",
                f"Dar um exemplo concreto de {title} no seu trabalho/ciclo",
                f"Saber o risco de ignorar {title} com critério de aceite",
            ]
            wiki = (
                [
                    {
                        "title": f"Wikipedia — {hit.get('wikiTitle') or title}",
                        "url": hit["url"],
                        "type": "article",
                        "source": "wikipedia",
                    }
                ]
                if hit.get("url")
                else []
            )
            base_links = list(node.get("officialLinks") or []) + [
                {"title": f"roadmap.sh/{slug}", "url": f"https://roadmap.sh/{slug}"}
            ]
            node["summary"] = summary
            node["learn"] = learn
            node["example"] = (
                f"Peer menciona “{title}”. Você explica em 1 frase com "
                f"{terms[0] if terms else 'o conceito'}, dá um exemplo e o risco se pular."
            )
            node["jobBridge"] = (
                f"No seu trabalho: na próxima tarefa ligada a {title}, escreva contexto, "
                "objetivo, restrições e aceite — depois construa."
            )
            node["check"] = f"Você aplica “{title}” com critério claro antes de marcar pronto?"
            # Free Resources oficiais + wiki + links — juntos, sem substituir
            node["reads"] = merge_reads(off_articles, wiki, base_links, limit=12)
            node["officialResources"] = {
                "articles": len(off_articles),
                "videos": len(off_videos),
                "fromRoadmap": True,
                "amplifiedWith": ["wikipedia", "yt-dlp"],
            }
            node["source"] = {
                "wikiTitle": hit.get("wikiTitle"),
                "url": hit.get("url"),
                "keyTerms": terms[:6],
                "ptHook": hook,
                "officialDescription": bool(off_desc),
            }
            node["quiz"] = enrich_quiz(title, slug, nid, terms, summary)
            facts_by_id[nid] = {
                "ok": True,
                "title": title,
                "wikiTitle": hit.get("wikiTitle"),
                "url": hit.get("url"),
                "extract": hit.get("extract"),
                "keyTerms": terms,
                "ptHook": hook,
            }
            ok_facts += 1
            if not prev_fact:
                time.sleep(0.12)
        else:
            if off_desc and len(off_desc) > 40:
                clean = re.sub(r"^#+\s*", "", off_desc.strip())
                clean = re.sub(r"\n+", " ", clean)
                node["summary"] = clean[:360] + ("…" if len(clean) > 360 else "")
            elif not (node.get("summary") or "").strip():
                node["summary"] = (
                    f"{title} no guia {pack.get('title') or slug}. "
                    "Entenda o porquê, um exemplo e o risco se ignorar."
                )
            node.setdefault(
                "learn",
                [
                    f"Explicar {title} em uma frase",
                    "Dar um exemplo do seu trabalho/ciclo",
                    f"Saber o risco de ignorar {title}",
                ],
            )
            node["reads"] = merge_reads(
                off_articles,
                list(node.get("officialLinks") or []),
                [{"title": f"roadmap.sh/{slug}", "url": f"https://roadmap.sh/{slug}"}],
                limit=12,
            )
            node["officialResources"] = {
                "articles": len(off_articles),
                "videos": len(off_videos),
                "fromRoadmap": True,
                "amplifiedWith": ["yt-dlp"],
            }
            node["quiz"] = enrich_quiz(title, slug, nid, [], node.get("summary") or "")
            facts_by_id[nid] = {"ok": False, "title": title}
            time.sleep(0.05)

        # Vídeos: oficiais do roadmap.sh + busca yt-dlp (não apaga oficiais)
        prev_vids = list(node.get("videos") or [])
        searched: list[dict] = []
        if i < video_limit:
            before = len(bank_by_id)
            searched = pick_best_video(
                title,
                slug,
                bank_by_id,
                used_videos,
                extra_terms=terms,
                allow_yt=True,
            )
            if len(bank_by_id) > before:
                yt_searches += 1
        # Oficias + busca: nunca corta oficiais; deixa espaço p/ yt-dlp
        vid_limit = max(3, len(off_videos) + 2)
        merged = merge_videos(off_videos, searched + prev_vids, limit=vid_limit)
        if merged:
            node["videos"] = merged
            with_vid += 1
        nodes[nid] = node

    pack["nodes"] = nodes
    pack["siLevelCurated"] = True
    pack["curateVersion"] = CURATE_VERSION
    pack["videoCurateVersion"] = VIDEO_CURATE_VERSION
    pack["curatedAt"] = now_iso()
    pack["note"] = (
        f"Curadoria v{CURATE_VERSION}: Free Resources do roadmap.sh "
        f"(Official/Article/Video/Roadmap/Course/Project) + Wikipedia + yt-dlp "
        f"— juntos para amplificar, sem substituir + quiz."
    )
    pack["videoQualityVersion"] = VIDEO_QUALITY_VERSION
    pack["rich"] = True
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pack_path.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Persiste vídeos novos no bank global
    bank_raw["videos"] = list(bank_by_id.values())
    bank_raw["version"] = max(4, int(bank_raw.get("version") or 0))
    save_json(BANK_PATH, bank_raw)

    FACTS_DIR.mkdir(parents=True, exist_ok=True)
    (FACTS_DIR / f"{slug}.json").write_text(
        json.dumps(
            {
                "version": 1,
                "slug": slug,
                "source": "wikipedia-en",
                "curateVersion": CURATE_VERSION,
                "byId": facts_by_id,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    write_status(
        slug,
        status="done",
        progress=100,
        message=f"Pronto · {ok_facts}/{total} facts · {with_vid} vídeos · yt={yt_searches}",
        nodes=total,
        factsOk=ok_facts,
        videos=with_vid,
        ytSearches=yt_searches,
        finishedAt=now_iso(),
        error=None,
    )
    return {
        "ok": True,
        "slug": slug,
        "nodes": total,
        "factsOk": ok_facts,
        "videos": with_vid,
        "ytSearches": yt_searches,
    }


def video_coverage(pack: dict) -> float:
    nodes = pack.get("nodes") or {}
    if not nodes:
        return 1.0
    with_v = sum(1 for n in nodes.values() if isinstance(n, dict) and (n.get("videos") or []))
    return with_v / max(1, len(nodes))


def needs_video_fill(pack: dict, *, min_coverage: float = 0.85) -> bool:
    if int(pack.get("curateVersion") or 0) < CURATE_VERSION:
        return True
    return video_coverage(pack) < min_coverage


def fill_missing_videos(slug: str, *, video_limit: int = 40) -> dict:
    """Só completa nós sem vídeo (yt-dlp + bank). Mantém oficiais e curateVersion."""
    slug = (slug or "").strip().lower()
    pack_path = OUT_DIR / f"{slug}.json"
    if not pack_path.exists():
        write_status(slug, status="error", message="pack ausente", error="missing")
        return {"ok": False, "message": "pack ausente"}

    pack = json.loads(pack_path.read_text(encoding="utf-8"))
    nodes = pack.get("nodes") or {}
    order = pack.get("order") or list(nodes.keys())
    need = [
        nid
        for nid in order
        if isinstance(nodes.get(nid), dict) and not (nodes[nid].get("videos") or [])
    ]
    if not need:
        cov = video_coverage(pack)
        if cov >= 0.85:
            pack["videoCurateVersion"] = VIDEO_CURATE_VERSION
            pack_path.write_text(
                json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        write_status(
            slug,
            status="done",
            progress=100,
            message=f"Vídeos OK · cobertura {cov:.0%}",
            nodes=len(nodes),
        )
        return {"ok": True, "slug": slug, "filled": 0, "coverage": cov, "skipped": True}

    write_status(
        slug,
        status="running",
        progress=5,
        message=f"Completando vídeos · {len(need)} sem vídeo…",
        startedAt=now_iso(),
        error=None,
    )

    bank_raw = load_json(BANK_PATH, {"videos": []})
    bank_by_id = {v["videoId"]: v for v in (bank_raw.get("videos") or []) if v.get("videoId")}
    used_videos: set[str] = set()
    for n in nodes.values():
        for v in n.get("videos") or []:
            if v.get("videoId"):
                used_videos.add(v["videoId"])

    filled = 0
    yt_searches = 0
    batch = need[: max(0, video_limit)]
    for i, nid in enumerate(batch):
        node = nodes[nid]
        title = (node.get("title") or nid).strip()
        terms = list((node.get("source") or {}).get("keyTerms") or [])
        write_status(
            slug,
            status="running",
            progress=min(95, 5 + int(90 * (i + 1) / max(1, len(batch)))),
            message=f"Vídeo {i + 1}/{len(batch)}: {title[:48]}",
            current=title,
        )
        before = len(bank_by_id)
        searched = pick_best_video(
            title,
            slug,
            bank_by_id,
            used_videos,
            extra_terms=terms,
            allow_yt=True,
        )
        if len(bank_by_id) > before:
            yt_searches += 1
        # preserva oficiais se já houver no nó (não deveria — need é sem vídeo)
        prev = list(node.get("videos") or [])
        merged = merge_videos([], searched + prev, limit=3)
        if merged:
            node["videos"] = merged
            nodes[nid] = node
            filled += 1
            for v in merged:
                if v.get("videoId"):
                    used_videos.add(v["videoId"])

    pack["nodes"] = nodes
    pack["curateVersion"] = max(int(pack.get("curateVersion") or 0), CURATE_VERSION)
    cov = video_coverage(pack)
    if cov >= 0.85:
        pack["videoCurateVersion"] = VIDEO_CURATE_VERSION
    else:
        # ainda falta — próxima abertura continua
        pack["videoCurateVersion"] = min(
            int(pack.get("videoCurateVersion") or 0), VIDEO_CURATE_VERSION - 1
        )
    pack["videoFillAt"] = now_iso()
    pack["note"] = (
        f"v{pack['curateVersion']}: oficiais + fill YT · cobertura vídeos {cov:.0%} "
        f"(+{filled} nesta rodada, yt={yt_searches})"
    )
    pack_path.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    bank_raw["videos"] = list(bank_by_id.values())
    save_json(BANK_PATH, bank_raw)

    done = cov >= 0.85
    write_status(
        slug,
        status="done" if done else "partial",
        progress=100 if done else max(10, int(cov * 100)),
        message=f"Fill vídeos · +{filled} · cobertura {cov:.0%} · yt={yt_searches}",
        nodes=len(nodes),
        videos=sum(1 for n in nodes.values() if n.get("videos")),
        ytSearches=yt_searches,
        finishedAt=now_iso(),
        error=None,
    )
    return {
        "ok": True,
        "slug": slug,
        "filled": filled,
        "remaining": max(0, len(need) - filled),
        "coverage": cov,
        "ytSearches": yt_searches,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--status-only", action="store_true")
    ap.add_argument("--video-limit", type=int, default=40)
    ap.add_argument(
        "--fill-videos",
        action="store_true",
        help="Só completa nós sem vídeo (não re-curate tudo)",
    )
    args = ap.parse_args()
    if args.status_only:
        print(json.dumps(read_status(args.slug), ensure_ascii=False, indent=2))
        return
    if args.fill_videos:
        result = fill_missing_videos(args.slug, video_limit=args.video_limit)
    else:
        result = curate_slug(args.slug, force=args.force, video_limit=args.video_limit)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result.get("ok"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
