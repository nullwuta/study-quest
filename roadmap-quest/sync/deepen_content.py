#!/usr/bin/env python3
"""
Aprofunda conteúdo opcional:
- Grok: exemplos/checks/jobBridge por passo + 2º vídeo quando houver
- Catálogo: summary/learn/example/jobBridge mais concretos (local, sem API)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOPICS = ROOT / "data" / "si-topics.json"
BANK = ROOT / "data" / "video-bank.json"
CAT_DIR = ROOT / "data" / "catalog-content"

GROK_RICH = {
    "grok-bridge/introduction": {
        "example": (
            "Peer manda um print de erro. Você escreve em 1 frase o problema e o impacto "
            "antes de abrir o agent — ele acelera a exploração, não decide o negócio."
        ),
        "jobBridge": (
            "No seu trabalho: use o agent para mapear arquivos e resumir o fluxo "
            "depois da conversa com o peer, nunca no lugar do diagnóstico."
        ),
        "check": "Quando o peer manda um print, o que você faz antes de pedir código ao Grok Build?",
        "learn": [
            "Tratar o agent como acelerador, não como substituto do diagnóstico de SI",
            "Separar exploração de código de decisão de negócio",
            "Só pedir ajuda ao agent depois de ter o problema em uma frase",
        ],
    },
    "grok-bridge/setting-up": {
        "example": (
            "Antes do próximo ticket, você fecha abas/contexto antigo, abre só a pasta "
            "do pedido atual e confirma que a conta/ambiente está limpa."
        ),
        "jobBridge": (
            "No seu trabalho: workspace limpo por problema — não misture tickets no mesmo chat do agent."
        ),
        "check": "O que você garante no ambiente antes de misturar outro ticket no agent?",
        "learn": [
            "Abrir um workspace limpo só do problema atual",
            "Conferir conta/ambiente antes de misturar tickets",
            "Não levar contexto de outro pedido para o agent",
        ],
    },
    "grok-bridge/first-task": {
        "example": (
            "Em vez de “refatora o módulo”, você pede: “explique a função X e proponha "
            "um patch de ~10 linhas com como testar”."
        ),
        "jobBridge": (
            "No seu trabalho: comece pelo menor incremento testável — evita prompt genérico e entrega inútil."
        ),
        "check": "Qual pedido ao agent é melhor como primeira tarefa?",
        "learn": [
            "Pedir o menor incremento testável (ler arquivo, explicar fluxo, patch mínimo)",
            "Definir o que “pronto” significa antes do prompt",
            "Evitar pedido genérico do tipo “faça tudo”",
        ],
    },
    "grok-bridge/requirements-prompt": {
        "example": (
            "Após a daily, você monta: contexto, objetivo, restrições, critérios de aceite "
            "e fora de escopo — e só então cola no agent."
        ),
        "jobBridge": (
            "No seu trabalho: depois de falar com o gerente, cole um brief estruturado antes de gerar código."
        ),
        "check": "O que precisa estar no brief antes de gerar código?",
        "learn": [
            "Montar brief: contexto, objetivo, restrições, aceite, fora de escopo",
            "Colar o brief no agent só depois da conversa com peer/gerente",
            "Não gerar código sem critério de aceite",
        ],
    },
    "grok-bridge/feedback-loop": {
        "example": (
            "O deploy falhou no passo 3. Você cola o log + o passo exato e pede correção "
            "focada nisso — não “arruma aí”."
        ),
        "jobBridge": (
            "No seu trabalho: após produção, registre o feedback do usuário e use como input da próxima iteração no agent."
        ),
        "check": "O teste falhou. O que você manda de volta ao agent?",
        "learn": [
            "Fechar o loop com evidência (erro, teste, passo que falhou)",
            "Pedir correção apontando o sintoma, não “arruma aí”",
            "Registrar feedback de produção como input da próxima iteração",
        ],
    },
}


def load_bank_videos() -> list[dict]:
    bank = json.loads(BANK.read_text(encoding="utf-8"))
    return list(bank.get("videos") or [])


def pick_extra_video(existing: list[dict], pool: list[dict], used: set[str]) -> dict | None:
    have = {(v.get("videoId") or v.get("url")) for v in existing}
    keywords = ("prompt", "agent", "ai coding", "copilot", "cursor", "assistant")
    ranked = []
    for v in pool:
        vid = v.get("videoId") or v.get("url")
        if not vid or vid in have or vid in used:
            continue
        title = (v.get("title") or "").lower()
        score = sum(1 for k in keywords if k in title)
        if score:
            ranked.append((score, v))
    ranked.sort(key=lambda x: -x[0])
    if not ranked:
        return None
    v = ranked[0][1]
    return {
        "videoId": v.get("videoId"),
        "title": v.get("title"),
        "channel": v.get("channel"),
        "duration": v.get("duration"),
        "url": v.get("url") or (f"https://www.youtube.com/watch?v={v['videoId']}" if v.get("videoId") else ""),
        "why": "Complemento prático para o passo Grok Build",
    }


def deepen_grok() -> None:
    pack = json.loads(TOPICS.read_text(encoding="utf-8"))
    nodes = pack["nodes"]
    pool = load_bank_videos()
    used = set()
    for nid, rich in GROK_RICH.items():
        node = nodes.get(nid) or {}
        if node.get("textCurated"):
            nodes[nid] = node
            continue
        node.update(
            {
                "title": node.get("title") or nid.split("/")[-1],
                "example": rich["example"],
                "jobBridge": rich["jobBridge"],
                "check": rich["check"],
                "learn": rich["learn"],
                "sectionId": "grok-bridge",
                "topicId": "grok-bridge-core",
            }
        )
        vids = list(node.get("videos") or [])
        for v in vids:
            vid = v.get("videoId") or v.get("url")
            if vid:
                used.add(vid)
        if len(vids) < 2:
            extra = pick_extra_video(vids, pool, used)
            if extra and extra.get("videoId"):
                vids.append(extra)
                used.add(extra["videoId"])
        node["videos"] = vids
        nodes[nid] = node
    pack["nodes"] = nodes
    TOPICS.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Grok deepen OK ({len(GROK_RICH)} passos)")


def deepen_catalog() -> int:
    n = 0
    for path in sorted(CAT_DIR.glob("*.json")):
        pack = json.loads(path.read_text(encoding="utf-8"))
        slug = pack.get("slug") or path.stem
        page = pack.get("title") or slug
        nodes = pack.get("nodes") or {}
        for nid, node in nodes.items():
            title = node.get("title") or nid
            parent = ""
            m = re.search(r"\(grupo:\s*([^)]+)\)", node.get("summary") or "")
            if m:
                parent = m.group(1).strip()
            parent_bit = f" (grupo: {parent})" if parent else ""
            node["summary"] = (
                f"“{title}”{parent_bit} no roadmap {page}. "
                f"No ciclo pedido → proposta → build → feedback: saiba o quê é, um exemplo "
                f"e o que quebra se ignorar."
            )
            node["example"] = (
                f"Caso: peer/gerente cita algo ligado a “{title}”. "
                f"Você anota fato, impacto e critério de aceite antes de agir."
            )
            node["jobBridge"] = (
                f"No seu trabalho: na próxima tarefa envolvendo “{title}”, "
                f"escreva contexto, objetivo, restrições e aceite em 4 linhas."
            )
            node["learn"] = [
                f"Explicar “{title}” em uma frase no contexto de {page}",
                f"Dar um exemplo concreto do seu ciclo com “{title}”",
                f"Nomear o risco se “{title}” for ignorado na entrega",
            ]
            node["check"] = (
                f"Você consegue aplicar “{title}” com critério de pronto "
                f"antes de considerar a tarefa fechada?"
            )
            n += 1
        pack["deepenVersion"] = 1
        path.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Catálogo deepen OK ({n} nós)")
    return n


def main() -> None:
    deepen_grok()
    deepen_catalog()


if __name__ == "__main__":
    main()
