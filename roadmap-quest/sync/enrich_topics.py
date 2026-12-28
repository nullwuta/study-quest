#!/usr/bin/env python3
"""
Gera data/si-topics.json para TODAS as leaves do roadmap SI + Grok bridge.

- Textos ricos PT (padrão Foundations)
- Vídeos via yt-dlp (search_videos) com dedupe global; fallback video-bank
- Sem OAuth / YouTube Data API

Uso:
  python sync/enrich_topics.py
  python sync/enrich_topics.py --bank-only
  python sync/enrich_topics.py --section foundations
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sync"))

from search_videos import pick_best  # noqa: E402

TREE = ROOT / "data" / "roadmaps" / "information-systems-m21g9.json"
CICLO0 = ROOT / "data" / "ciclo0-topics.json"
GROK = ROOT / "data" / "grok-bridge.json"
OUT = ROOT / "data" / "si-topics.json"
REPORT = ROOT / "data" / "enrich-report.json"

# Import foundations lessons if present
try:
    from enrich_ciclo0 import LESSONS as FOUNDATION_LESSONS  # type: ignore
except Exception:
    FOUNDATION_LESSONS = {}


SECTION_BLURB = {
    "foundations": "base conceitual de Sistemas de Informação",
    "organizational-context": "contexto organizacional e processos de negócio",
    "data-management": "dados, modelagem e qualidade da informação",
    "systems-analysis": "análise de sistemas e requisitos",
    "system-design": "design e arquitetura de soluções",
    "software-development": "construção e qualidade de software",
    "infrastructure": "infraestrutura, redes e cloud",
    "security-and-privacy": "segurança e privacidade",
    "enterprise-systems": "sistemas empresariais integrados",
    "analytics-and-decision-support": "analytics e apoio à decisão",
    "project-and-service-management": "projetos e gestão de serviços de TI",
    "implementation-and-operations": "implantação e operação",
    "governance-and-strategy": "governança e estratégia de TI",
    "advanced-topics": "temas avançados e tendências em SI",
    "grok-bridge": "ponte prática com Grok Build no ciclo de trabalho",
}


def title_case_words(s: str) -> str:
    return re.sub(r"[-_]+", " ", s).strip()


def tags_for(section_id: str, title: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", (section_id + " " + title).lower())
    base = [section_id.split("-")[0], section_id]
    return list(dict.fromkeys(base + words[:8]))


def queries_for(section_id: str, title: str) -> list[str]:
    t = title.strip()
    sec = SECTION_BLURB.get(section_id, "information systems")
    return [
        f"{t} {sec} concepts and examples",
        f"how {t} is used in {sec}",
        f"{t} information systems case",
    ]


def rich_scaffold(section_id: str, title: str, topic_title: str) -> dict:
    blurb = SECTION_BLURB.get(section_id, "Sistemas de Informação")
    return {
        "title": title,
        "summary": (
            f"{title} faz parte de {topic_title} no bloco {blurb}. "
            f"Em SI, entender {title.lower()} ajuda a ligar o problema do negócio "
            f"à solução tecnológica sem pular diagnóstico."
        ),
        "learn": [
            f"Definir o que é {title} no contexto de SI",
            f"Relacionar {title} com o fluxo conversa → proposta → entrega",
            "Identificar riscos se este conceito for ignorado na prática",
        ],
        "example": (
            f"No trabalho: um ticket ou pedido que envolve {title.lower()} — "
            f"registre o fato, o impacto e a decisão tomada."
        ),
        "jobBridge": (
            f"No seu trabalho: ao falar com peer/gerente sobre algo ligado a {title}, "
            f"escreva contexto, objetivo, restrições e critério de aceite antes de construir."
        ),
        "check": f"Em uma frase: como {title} aparece no ciclo ponta a ponta do seu emprego?",
        "queries": queries_for(section_id, title),
        "reads": [],
    }


def load_existing_rich() -> dict[str, dict]:
    out: dict[str, dict] = {}
    if CICLO0.exists():
        data = json.loads(CICLO0.read_text(encoding="utf-8"))
        for nid, node in (data.get("nodes") or {}).items():
            out[nid] = node
    for nid, lesson in (FOUNDATION_LESSONS or {}).items():
        if nid not in out:
            out[nid] = {
                "title": lesson["title"],
                "summary": lesson["summary"],
                "learn": lesson["learn"],
                "example": lesson["example"],
                "jobBridge": lesson["jobBridge"],
                "check": lesson["check"],
                "reads": lesson.get("reads") or [],
                "queries": lesson.get("queries") or queries_for("foundations", lesson["title"]),
            }
        else:
            out[nid].setdefault(
                "queries", lesson.get("queries") or queries_for("foundations", lesson["title"])
            )
    return out


def iter_leaves(tree: dict):
    for sec in tree.get("sections") or []:
        for topic in sec.get("topics") or []:
            for child in topic.get("children") or []:
                yield {
                    "id": child["id"],
                    "title": child["title"],
                    "sectionId": sec["id"],
                    "sectionTitle": sec["title"],
                    "topicId": topic["id"],
                    "topicTitle": topic["title"],
                }


GROK_STEP_LEARN = {
    "grok-bridge/introduction": [
        "Tratar o agent como acelerador, não como substituto do diagnóstico de SI",
        "Separar exploração de código de decisão de negócio",
        "Só pedir ajuda ao agent depois de ter o problema em uma frase",
    ],
    "grok-bridge/setting-up": [
        "Abrir um workspace limpo só do problema atual",
        "Conferir conta/ambiente antes de misturar tickets",
        "Não levar contexto de outro pedido para o agent",
    ],
    "grok-bridge/first-task": [
        "Pedir o menor incremento testável (ler arquivo, explicar fluxo, patch mínimo)",
        "Definir o que “pronto” significa antes do prompt",
        "Evitar pedido genérico do tipo “faça tudo”",
    ],
    "grok-bridge/requirements-prompt": [
        "Montar brief: contexto, objetivo, restrições, aceite, fora de escopo",
        "Colar o brief no agent só depois da conversa com peer/gerente",
        "Não gerar código sem critério de aceite",
    ],
    "grok-bridge/feedback-loop": [
        "Fechar o loop com evidência (erro, teste, passo que falhou)",
        "Pedir correção apontando o sintoma, não “arruma aí”",
        "Registrar feedback de produção como input da próxima iteração",
    ],
}

GROK_STEP_EXAMPLE = {
    "grok-bridge/introduction": "Peer manda um print. Você resume o problema em 1 frase e só então abre o agent para explorar o código.",
    "grok-bridge/setting-up": "Antes do próximo ticket, você fecha abas/contexto antigo e abre só a pasta do pedido atual.",
    "grok-bridge/first-task": "Em vez de “refatora o módulo”, você pede: “explique a função X e proponha um patch de 10 linhas com teste”.",
    "grok-bridge/requirements-prompt": "Após a daily, você escreve contexto/objetivo/restrições/aceite e cola isso no agent.",
    "grok-bridge/feedback-loop": "O deploy falhou no passo 3. Você cola o log + o passo e pede correção focada nisso.",
}

GROK_STEP_CHECK = {
    "grok-bridge/introduction": "Quando o peer manda um print, o que você faz antes de pedir código ao Grok Build?",
    "grok-bridge/setting-up": "O que você garante no ambiente antes de misturar outro ticket no agent?",
    "grok-bridge/first-task": "Qual pedido ao agent é melhor como primeira tarefa?",
    "grok-bridge/requirements-prompt": "O que precisa estar no brief antes de gerar código?",
    "grok-bridge/feedback-loop": "O teste falhou. O que você manda de volta ao agent?",
}


def grok_leaves() -> list[dict]:
    if not GROK.exists():
        return []
    data = json.loads(GROK.read_text(encoding="utf-8"))
    out = []
    for step in data.get("steps") or []:
        sid = step["id"]
        out.append(
            {
                "id": sid,
                "title": step["title"],
                "sectionId": "grok-bridge",
                "sectionTitle": "Grok Build",
                "topicId": "grok-bridge-core",
                "topicTitle": "Ponte Ciclo 0",
                "rich": {
                    "title": step["title"],
                    "summary": step.get("description") or "",
                    "learn": GROK_STEP_LEARN.get(
                        sid,
                        [
                            "Usar o agent com objetivo verificável",
                            "Não substituir diagnóstico de SI por prompt genérico",
                            "Fechar o loop com evidência (erro, teste, feedback)",
                        ],
                    ),
                    "example": GROK_STEP_EXAMPLE.get(sid) or (step.get("description") or ""),
                    "jobBridge": step.get("jobBridge") or "",
                    "check": GROK_STEP_CHECK.get(
                        sid,
                        f"O que você pediria ao Grok Build na próxima tarefa de '{step['title']}'?",
                    ),
                    "queries": [
                        "AI coding assistant workflow explained",
                        "prompt engineering for software developers",
                        "how to use coding agents effectively",
                    ],
                    "reads": [
                        {"title": r["title"], "url": r["url"]}
                        for r in (step.get("resources") or [])
                        if r.get("url")
                    ],
                    "videos": [],
                },
            }
        )
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bank-only", action="store_true", help="Não chama yt-dlp")
    parser.add_argument("--section", default="", help="Filtra section id")
    parser.add_argument("--want", type=int, default=2)
    args = parser.parse_args()

    tree = json.loads(TREE.read_text(encoding="utf-8"))
    existing = load_existing_rich()
    used: set[str] = set()
    nodes: dict[str, dict] = {}
    report = {
        "syncedAt": datetime.now(timezone.utc).isoformat(),
        "mode": "bank-only" if args.bank_only else "ytdlp+bank",
        "nodes": {},
        "stats": {},
    }

    leaves = list(iter_leaves(tree))
    if args.section:
        leaves = [l for l in leaves if l["sectionId"] == args.section]
    # Grok always included unless filtering other section
    if not args.section or args.section == "grok-bridge":
        leaves = leaves + grok_leaves()

    for i, leaf in enumerate(leaves, 1):
        nid = leaf["id"]
        print(f"[{i}/{len(leaves)}] {nid}")
        if "rich" in leaf:
            base = leaf["rich"]
        elif nid in existing and existing[nid].get("summary"):
            base = {
                **existing[nid],
                "queries": existing[nid].get("queries")
                or queries_for(leaf["sectionId"], leaf["title"]),
            }
        else:
            base = rich_scaffold(leaf["sectionId"], leaf["title"], leaf["topicTitle"])

        queries = base.get("queries") or queries_for(leaf["sectionId"], leaf["title"])
        tags = tags_for(leaf["sectionId"], leaf["title"])
        videos, source = pick_best(
            queries,
            want=args.want,
            used_ids=used,
            tags=tags,
            use_ytdlp=not args.bank_only,
        )
        # ensure at least 1 video even if want=2 fails
        if not videos:
            videos, source = pick_best(
                queries,
                want=1,
                used_ids=used,
                tags=tags,
                use_ytdlp=False,
            )

        node = {
            "title": base.get("title") or leaf["title"],
            "sectionId": leaf["sectionId"],
            "topicId": leaf["topicId"],
            "summary": base["summary"],
            "learn": base["learn"],
            "example": base["example"],
            "jobBridge": base["jobBridge"],
            "check": base["check"],
            "videos": videos,
            "reads": base.get("reads") or [],
        }
        nodes[nid] = node
        report["nodes"][nid] = {
            "source": source,
            "videoIds": [v["videoId"] for v in videos],
            "queries": queries,
        }

    # coverage stats
    all_vids = [v["videoId"] for n in nodes.values() for v in n.get("videos") or []]
    dupes = len(all_vids) - len(set(all_vids))
    missing_vid = [nid for nid, n in nodes.items() if not n.get("videos")]
    missing_text = [nid for nid, n in nodes.items() if not n.get("summary")]
    report["stats"] = {
        "nodes": len(nodes),
        "videoSlots": len(all_vids),
        "uniqueVideos": len(set(all_vids)),
        "duplicateVideoAssignments": dupes,
        "missingVideos": missing_vid,
        "missingText": missing_text,
    }

    payload = {
        "version": 3,
        "schema": ["summary", "learn", "example", "jobBridge", "check", "videos", "reads"],
        "nodes": nodes,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} ({len(nodes)} nodes)")
    print(f"Wrote {REPORT}")
    print(
        f"uniqueVideos={report['stats']['uniqueVideos']} "
        f"dupes={dupes} missingVideos={len(missing_vid)}"
    )
    if dupes or missing_vid or missing_text:
        sys.exit(2)


if __name__ == "__main__":
    main()
