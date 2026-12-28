#!/usr/bin/env python3
"""Aprofunda o texto das aulas SI com fato da fonte e o caso da própria aula."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOPICS = ROOT / "data" / "si-topics.json"
TREE = ROOT / "data" / "roadmaps" / "information-systems-m21g9.json"
FACTS = ROOT / "data" / "free-facts-cache.json"
GROK = ROOT / "data" / "grok-bridge.json"

SECTION_SCENE = {
    "foundations": "A lanchonete Bom Sabor anota pedidos no caderno; o dono não sabe o que vende na sexta.",
    "organizational-context": "O gerente pede um app ‘igual o do concorrente’, sem mapear o processo atual.",
    "data-management": "Chega uma planilha com colunas bagunçadas e números sem unidade.",
    "systems-analysis": "O peer descreve o problema em áudio de 3 minutos; faltam critérios de aceite.",
    "system-design": "Há três formas de modelar o mesmo fluxo; o prazo aperta.",
    "software-development": "O patch ‘pequeno’ quebrou dois fluxos em produção.",
    "infrastructure": "O ambiente de homologação difere do de produção e ninguém documentou.",
    "security-and-privacy": "Alguém pediu acesso ‘rápido’ a dados de cliente sem trilha.",
    "enterprise-systems": "Dois sistemas da empresa falam mal um com o outro; o usuário digita duas vezes.",
    "analytics-and-decision-support": "O dashboard está bonito, mas a decisão do gerente não mudou.",
    "project-and-service-management": "O escopo cresceu no meio do sprint; o ticket não tem Definition of Done.",
    "implementation-and-operations": "O go-live foi marcado; treinamento e rollback estão vagos.",
    "governance-and-strategy": "A diretoria quer ‘mais TI’, sem critério de valor nem risco.",
    "advanced-topics": "Apareceu uma tendência nova; o time quer adotar sem critério de fit.",
}

SECTION_MOVE = {
    "foundations": "separar fato, interpretação e decisão",
    "organizational-context": "ligar o conceito ao processo atual e a quem decide",
    "data-management": "exigir origem, unidade e qualidade antes de usar o dado",
    "systems-analysis": "transformar o pedido em requisito e critério de aceite",
    "system-design": "mostrar fronteira, responsabilidade e o que passa entre as partes",
    "software-development": "mudar o sistema sem quebrar o fluxo que já funciona",
    "infrastructure": "dizer onde isso roda e o que muda entre homologação e produção",
    "security-and-privacy": "definir quem acessa, por quê e como fica o rastro",
    "enterprise-systems": "evitar digitar o mesmo dado duas vezes entre sistemas",
    "analytics-and-decision-support": "ligar o número a uma decisão, não só a um gráfico",
    "project-and-service-management": "cortar escopo e dizer quando a entrega está pronta",
    "implementation-and-operations": "preparar treino, monitoramento e volta atrás",
    "governance-and-strategy": "ligar tecnologia a valor, risco e quem decide",
    "advanced-topics": "julgar se a novidade serve antes de adotar",
}

STOP = {
    "the", "and", "for", "with", "from", "that", "this", "are", "was", "were",
    "which", "into", "than", "then", "also", "such", "their", "they", "have",
    "been", "being", "over", "under", "about", "between", "through", "other",
    "more", "most", "some", "any", "can", "may", "used", "use", "using",
    "each", "one", "only", "take", "takes", "taken", "often", "usually",
    "typically", "including", "include", "includes", "called", "known",
    "within", "without", "among", "across", "where", "when", "while",
    "both", "either", "neither", "because", "however", "therefore",
    "its", "not", "set", "according", "back", "cause", "allow", "allowed",
    "represented", "values", "focuses", "there", "these", "those", "them",
    "has", "had", "does", "did", "will", "would", "should", "could",
    "into", "onto", "upon", "very", "much", "many", "same", "like",
    "form", "forms", "part", "parts", "type", "types", "based", "using",
    "information", "data", "system", "systems", "process", "processes",
    "whereas", "abstract", "concept", "refers", "something",
}


def clip(text: str, n: int = 240) -> str:
    text = re.sub(r"\s+", " ", (text or "").strip())
    if len(text) <= n:
        return text
    return text[: n - 1].rsplit(" ", 1)[0] + "…"


def first_sentence(text: str) -> str:
    text = re.sub(r"\s+", " ", (text or "").strip())
    if not text:
        return ""
    return re.split(r"(?<=[.!?])\s+", text, maxsplit=1)[0].strip()


def topic_titles() -> dict[str, str]:
    out = {}
    if TREE.exists():
        tree = json.loads(TREE.read_text(encoding="utf-8"))
        for sec in tree.get("sections") or []:
            for topic in sec.get("topics") or []:
                out[topic["id"]] = topic.get("title") or topic["id"]
    if GROK.exists():
        out["grok-bridge-core"] = "Ponte Ciclo 0"
    return out


def useful_terms(extract: str, title: str, fallback: list[str]) -> list[str]:
    title_words = {w.lower() for w in re.findall(r"[A-Za-z]{3,}", title)}
    scored: dict[str, int] = {}
    for word in re.findall(r"[A-Za-z][A-Za-z0-9\-]{3,}", extract or ""):
        low = word.lower()
        if low in STOP or low in title_words:
            continue
        scored[low] = scored.get(low, 0) + (2 if word[0].isupper() else 1)
    ranked = [w for w, _ in sorted(scored.items(), key=lambda item: (-item[1], item[0]))]
    for term in fallback:
        low = str(term).lower()
        if low and low not in STOP and low not in ranked and len(low) >= 4:
            ranked.append(low)
    return ranked[:3]


def example_bit(node: dict) -> str:
    return clip(node.get("example") or "", 240)


def fact_sentence(node: dict, fact: dict) -> str:
    extract = (fact.get("extract") or "").strip()
    if extract:
        return clip(first_sentence(extract), 260)
    hook = ((node.get("source") or {}).get("ptHook") or "").strip()
    hook = re.sub(r"^“[^”]+”:\s*", "", hook)
    hook = re.sub(r"^Em SI, “[^”]+” não é só rótulo no mapa — ancore no conceito:\s*", "", hook)
    if hook and "não é só rótulo" not in hook:
        return clip(hook, 260)
    summary = node.get("summary") or ""
    match = re.search(
        r"(?:interpretação e decisão|O teste é simples)[.:]?\s*(.+?)(?:\s+Os termos|\s+O teste|$)",
        summary,
    )
    if match:
        return clip(match.group(1), 260)
    return ""


def deepen_node(nid: str, node: dict, topic_title: str, fact: dict) -> bool:
    if node.get("textCurated"):
        return False
    if (node.get("sectionId") or "") == "grok-bridge":
        return False
    title = node.get("title") or "este conceito"
    section = node.get("sectionId") or ""
    move = SECTION_MOVE.get(section, "aplicar o conceito antes de escolher ferramenta")
    extract = fact.get("extract") or ""
    terms = useful_terms(extract, title, list((node.get("source") or {}).get("keyTerms") or []))
    term_bit = ", ".join(terms) if terms else title
    fact_bit = fact_sentence(node, fact)
    scene = SECTION_SCENE.get(section, "O time precisa decidir o próximo passo sem um critério claro.")
    if fact_bit:
        node["example"] = (
            f"{scene} Em “{topic_title}”, o ponto é {title}: {fact_bit} "
            f"Você responde isso no caso com {term_bit}, e só então escolhe a ferramenta."
        )
    else:
        node["example"] = (
            f"{scene} Em “{topic_title}”, o ponto é {title}. "
            f"Você define {title} com {term_bit}, diz o que entra e o que sai, e só então escolhe a ferramenta."
        )
    example = example_bit(node)
    variant = sum(ord(c) for c in nid) % 4

    scene = SECTION_SCENE.get(section, "O time precisa decidir o próximo passo sem um critério claro.")
    if fact_bit:
        shapes = [
            (
                f"{title}, em “{topic_title}”, existe para {move}. "
                f"{fact_bit} "
                f"No caso: {scene} "
                f"Aplique {title} com {term_bit} antes de escolher a ferramenta."
            ),
            (
                f"O caso pede {title} antes da ferramenta. {scene} "
                f"Em “{topic_title}”, isso serve para {move}. "
                f"A fonte resume o conceito assim: {fact_bit}"
            ),
            (
                f"Sem {title}, “{topic_title}” não consegue {move}. "
                f"{fact_bit} "
                f"A aula testa isso aqui: {scene}"
            ),
            (
                f"{title} muda o trabalho em “{topic_title}” quando você precisa {move}. "
                f"{scene} "
                f"O conceito, na fonte, é: {fact_bit}"
            ),
        ]
        node["summary"] = shapes[variant]
    elif fact_bit:
        node["summary"] = (
            f"{title}, em “{topic_title}”, existe para {move}. {fact_bit} "
            f"Explique o conceito com {term_bit} e diga qual decisão ele muda."
        )
    else:
        node["summary"] = (
            f"{title}, em “{topic_title}”, existe para {move}. "
            f"Defina {title} com {term_bit}, mostre o que entra e o que sai, "
            f"e nomeie o erro que aparece quando isso é ignorado."
        )

    node["learn"] = [
        f"Definir {title} com {term_bit} e um fato do caso da aula",
        f"Apontar, no exemplo, o que muda quando {title} entra na decisão",
        f"Dizer o critério de “{topic_title}” que mostra {title} aplicado",
    ]
    if example:
        node["jobBridge"] = (
            f"Leve o caso para a próxima tarefa: {example} "
            f"Antes da ferramenta, registre o que {title} exige em “{topic_title}” e o critério de pronto."
        )
    else:
        node["jobBridge"] = (
            f"Na próxima tarefa de “{topic_title}”, use {title} para {move}. "
            f"Feche com um critério verificável antes de escolher ferramenta."
        )
    node["check"] = (
        f"No caso da aula, o que muda na decisão quando {title} é aplicado em “{topic_title}”?"
    )
    source = dict(node.get("source") or {})
    if terms:
        source["keyTerms"] = terms
    if fact.get("extract") and not source.get("extract"):
        source["extract"] = clip(fact["extract"], 500)
    node["source"] = source
    return True


def main() -> None:
    pack = json.loads(TOPICS.read_text(encoding="utf-8"))
    facts = {}
    if FACTS.exists():
        facts = (json.loads(FACTS.read_text(encoding="utf-8")).get("byId") or {})
    topics = topic_titles()
    changed = 0
    for nid, node in (pack.get("nodes") or {}).items():
        topic_title = topics.get(node.get("topicId") or "", node.get("topicId") or "este bloco")
        if deepen_node(nid, node, topic_title, facts.get(nid) or {}):
            changed += 1
    pack["deepTextVersion"] = 2
    TOPICS.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    molds = (
        "não é só rótulo",
        "entra quando você precisa",
        "O teste é simples",
        "Os termos que ancoram",
    )
    left = sum(
        1
        for n in (pack.get("nodes") or {}).values()
        if any(m in (n.get("summary") or "") for m in molds)
    )
    print(f"deepened {changed} · ainda molde {left}")


if __name__ == "__main__":
    main()
