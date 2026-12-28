#!/usr/bin/env python3
"""
Gera conteúdo leve para roadmaps do catálogo:
data/catalog-content/{slug}.json — summary + 1 MCQ por tópico/subtópico.

Uso:
  python sync/enrich_catalog_content.py              # priority de career-order
  python sync/enrich_catalog_content.py --all        # todos os 98
  python sync/enrich_catalog_content.py --slug python
"""
from __future__ import annotations

import argparse
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data" / "roadmap-catalog.json"
ORDER = ROOT / "data" / "career-order.json"
OUT_DIR = ROOT / "data" / "catalog-content"
API = "https://roadmap.sh/api/v1-official-roadmap/"
UA = "StudyQuest/1.0"


def fetch(slug: str) -> dict:
    req = urllib.request.Request(API + slug, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def mcq(title: str, slug: str, nid: str, parent: str = "") -> dict:
    """Enunciado + pergunta alinhados (aplicar / risco / significado)."""
    mode = sum(ord(c) for c in nid) % 3
    ctx = f" no grupo “{parent}”" if parent else ""
    scenario = (
        f"No trabalho, um pedido envolve “{title}”{ctx} (roadmap {slug}). "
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
        explain = f"“{title}” só conta se vira ação com aceite — não checkbox."
    elif mode == 1:
        prompt = f"Qual o risco principal se ignorar “{title}” neste caso?"
        correct = f"Entregar/decidir no escuro — falha ligada a “{title}” aparece tarde"
        wrong = [
            "Nenhum — prazo importa mais que o conceito",
            "Só estético: a tela fica feia, o processo segue",
            "Só de documentação; produção se corrige sozinha",
        ]
        explain = f"Ignorar “{title}” empurra o custo para produção/peer review."
    else:
        prompt = f"O que “{title}” significa na prática?"
        correct = f"Uma prática/conceito a aplicar com exemplo e risco claros no ciclo de trabalho"
        wrong = [
            f"Só o nome da ferramenta que substitui “{title}”",
            "Jargão de slide sem efeito em entrada/processo/saída",
            f"Algo só do gerente — quem constrói pode ignorar “{title}”",
        ]
        explain = f"No roadmap {slug}, “{title}” pede compreensão aplicável."
    opts = [correct] + wrong
    rot = sum(ord(c) for c in nid) % 4
    opts = opts[rot:] + opts[:rot]
    return {
        "scenario": scenario,
        "prompt": prompt,
        "options": opts,
        "answer": opts.index(correct),
        "explain": explain,
    }


def add_node(nodes: dict, order: list, nid: str, label: str, kind: str, slug: str, page: str, parent: str = "") -> None:
    if nid in nodes:
        return
    order.append(nid)
    parent_bit = f" (grupo: {parent})" if parent else ""
    nodes[nid] = {
        "title": label,
        "kind": kind,
        "summary": (
            f"{label}{parent_bit} no guia {page}. "
            "Entenda o porquê, um exemplo concreto e o risco se ignorar."
        ),
        "learn": [
            f"Explicar {label} em uma frase",
            "Dar um exemplo do seu trabalho/ciclo",
            f"Saber o risco de ignorar {label}",
        ],
        "check": f"Você aplica “{label}” com critério claro antes de considerar pronto?",
        "officialLinks": [{"title": f"roadmap.sh/{slug}", "url": f"https://roadmap.sh/{slug}"}],
        "quiz": mcq(label, slug, nid, parent=parent),
    }


def refresh_quizzes_only() -> int:
    """Atualiza só o campo quiz dos packs locais (sem refetch da API)."""
    n = 0
    for path in sorted(OUT_DIR.glob("*.json")):
        pack = json.loads(path.read_text(encoding="utf-8"))
        slug = pack.get("slug") or path.stem
        nodes = pack.get("nodes") or {}
        # parent map: checklist items keep title; group from kind
        for nid, node in nodes.items():
            title = node.get("title") or nid
            parent = ""
            if node.get("kind") == "checklist":
                m = re.search(r"\(grupo:\s*([^)]+)\)", node.get("summary") or "")
                if m:
                    parent = m.group(1).strip()
            node["quiz"] = mcq(title, slug, nid, parent=parent)
            n += 1
        pack["quizVersion"] = 2
        path.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return n


def build_pack(slug: str, payload: dict) -> dict:
    title = payload.get("title") or {}
    page = title.get("page") or title.get("card") or slug
    nodes: dict = {}
    order: list = []
    for n in payload.get("nodes") or []:
        ntype = n.get("type")
        data = n.get("data") or {}
        if ntype in ("topic", "subtopic"):
            label = (data.get("label") or "").strip()
            if not label:
                continue
            add_node(nodes, order, n["id"], label, ntype, slug, page)
        elif ntype == "checklist":
            group = (data.get("label") or "").strip() or "Checklist"
            add_node(nodes, order, n["id"], group, "checklist-group", slug, page)
            for item in data.get("checklists") or []:
                ilabel = (item.get("label") or "").strip()
                iid = item.get("id") or ""
                if not ilabel or not iid:
                    continue
                add_node(nodes, order, iid, ilabel, "checklist", slug, page, parent=group)
    return {
        "slug": slug,
        "title": page,
        "type": payload.get("type"),
        "order": order,
        "nodes": nodes,
        "rich": bool(nodes),
        "note": "Conteúdo leve gerado localmente; inclui checklist de best-practices.",
    }


def slugs_to_run(args: argparse.Namespace) -> list[str]:
    if args.slug:
        return [args.slug]
    cat = json.loads(CATALOG.read_text(encoding="utf-8"))
    all_slugs = [r["slug"] for r in cat.get("roadmaps") or []]
    if args.all:
        return all_slugs
    order = json.loads(ORDER.read_text(encoding="utf-8"))
    pri = [s for s in (order.get("priority") or []) if s in set(all_slugs)]
    # include first 20 of catalog if priority short
    extra = [s for s in all_slugs if s not in pri][:10]
    return pri + extra


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--slug", type=str, default="")
    ap.add_argument(
        "--quizzes-only",
        action="store_true",
        help="Só regenera quizzes dos packs locais (sem API)",
    )
    args = ap.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if args.quizzes_only:
        n = refresh_quizzes_only()
        print(f"Quizzes atualizados em {n} nós → {OUT_DIR}")
        return
    targets = slugs_to_run(args)
    ok = 0
    for i, slug in enumerate(targets, 1):
        try:
            payload = fetch(slug)
            pack = build_pack(slug, payload)
            path = OUT_DIR / f"{slug}.json"
            path.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            ok += 1
            print(f"[{i}/{len(targets)}] {slug} → {len(pack['nodes'])} nodes")
        except Exception as e:  # noqa: BLE001
            print(f"[{i}/{len(targets)}] FAIL {slug}: {e}")
    print(f"Done {ok}/{len(targets)} → {OUT_DIR}")


if __name__ == "__main__":
    main()
