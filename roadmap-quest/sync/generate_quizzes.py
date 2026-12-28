#!/usr/bin/env python3
"""
Gera data/si-quizzes.json com enunciado + pergunta separados e opções
que respondem à pergunta (não misturam classificação com “atitude de estudo”).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOPICS = ROOT / "data" / "si-topics.json"
SI_TREE = ROOT / "data" / "roadmaps" / "information-systems-m21g9.json"
GROK_BRIDGE = ROOT / "data" / "grok-bridge.json"
OUT = ROOT / "data" / "si-quizzes.json"


def clip(s: str, n: int = 130) -> str:
    s = re.sub(r"\s+", " ", (s or "")).strip()
    if len(s) <= n:
        return s
    cut = s[: n - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut + "…"


def first_sentence(s: str) -> str:
    s = re.sub(r"\s+", " ", (s or "")).strip()
    if not s:
        return ""
    m = re.split(r"(?<=[.!?])\s+", s, maxsplit=1)
    return m[0].strip()


def rot_opts(opts: list[str], key: str) -> tuple[list[str], int]:
    correct = opts[0]
    h = sum(ord(c) for c in key) % len(opts)
    ordered = opts[h:] + opts[:h]
    return ordered, ordered.index(correct)


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip().lower()


def scenario_of(node: dict, title: str, *, avoid: str = "") -> str:
    """Enunciado = situação. Nunca reusa o texto que será a resposta."""
    example = (node.get("example") or "").strip()
    job = (node.get("jobBridge") or "").strip()
    summary = (node.get("summary") or "").strip()
    src = node.get("source") or {}
    terms = [str(t) for t in (src.get("keyTerms") or [])[:3] if t]
    hook = (src.get("ptHook") or "").strip()
    # Situação curta ancorada no vocabulário atual (não cola o hook inteiro = evita leak)
    fact_scene = ""
    if terms:
        fact_scene = (
            f"No Bom Sabor / no trabalho, surge um caso que exige “{title}” "
            f"(vocabulário atual: {', '.join(terms)}). "
            "Há pressão por prazo e alguém quer ir direto à ferramenta."
        )
    elif hook:
        fact_scene = (
            f"Situação: aplicar “{title}” com base no conceito atual da aula — "
            "não só o rótulo do mapa. Peer quer atalho; você precisa de critério."
        )
    avoid_n = _norm(avoid)

    def ok(s: str) -> bool:
        if not s:
            return False
        n = _norm(s)
        if avoid_n and (n == avoid_n or n in avoid_n or avoid_n in n):
            return False
        # example idêntico ao summary → não serve como enunciado separado
        if summary and _norm(example) == _norm(summary) and n == _norm(summary):
            return False
        return True

    for cand in (example, job, fact_scene):
        if ok(cand):
            return cand
    if job and ok(job):
        return job
    return (
        f"Peer pede ajuda numa tarefa ligada a “{title}”. "
        "Você precisa decidir o próximo passo com critério, sem pular diagnóstico."
    )


def explain_of(node: dict, title: str) -> str:
    summary = first_sentence(node.get("summary") or "") or f"Revise a aula {title}."
    job = (node.get("jobBridge") or "").strip()
    src = node.get("source") or {}
    terms = src.get("keyTerms") or []
    extra = ""
    if terms:
        extra = " Termos-âncora: " + ", ".join(terms[:4]) + "."
    if job and "trabalho" not in summary.lower():
        return clip(summary, 200) + " · " + clip(job, 140) + extra
    return clip(summary, 360) + extra


def no_leak(q: dict) -> dict:
    """Garante que o enunciado não copia a opção correta (nem vice-versa)."""
    sc = (q.get("scenario") or "").strip()
    opts = list(q.get("options") or [])
    ans_i = q.get("answer", 0)
    if not opts or ans_i >= len(opts):
        return q
    correct = opts[ans_i]
    if sc and (
        _norm(sc) == _norm(correct)
        or _norm(sc) in _norm(correct)
        or _norm(correct) in _norm(sc)
    ):
        # troca enunciado por situação genérica + prompt de aplicação
        title_hint = q.get("_title") or "este conceito"
        q["scenario"] = (
            f"Situação: você precisa aplicar “{title_hint}” depois de falar com o peer. "
            "Há pressão por prazo e alguém quer ir direto à ferramenta."
        )
        # se a correta ainda for cópia do summary longo, preferir learn-style curto
        if len(correct) > 80 and correct == sc:
            q["options"] = list(opts)
            q["options"][ans_i] = clip(
                f"Usar “{title_hint}” com objetivo verificável e evidência no loop",
                140,
            )
    q.pop("_title", None)
    return q


def dik_quiz(nid: str, node: dict, title: str) -> dict | None:
    check = (node.get("check") or "").lower()
    if not re.search(r"dado.+informa|informa.+conhec", check):
        t = title.lower()
        if t not in ("data", "information", "knowledge", "dado", "informação", "conhecimento"):
            return None
        if "data" not in nid and "information" not in nid and "knowledge" not in nid:
            return None

    opts = [
        "Dado — fato bruto, sem unidade/contexto",
        "Informação — dado com contexto e propósito",
        "Conhecimento — padrão/experiência que guia ação",
        "Processo — sequência de atividades",
    ]
    t = title.lower()
    if "data" in t or t == "dado" or nid.endswith("-data"):
        correct = opts[0]
    elif "information" in t or "informa" in t:
        correct = opts[1]
    elif "knowledge" in t or "conhec" in t:
        correct = opts[2]
    else:
        return None

    ordered, answer = rot_opts([correct] + [o for o in opts if o != correct], nid)
    return {
        "scenario": scenario_of(node, title, avoid=correct),
        "prompt": "No enunciado, isso é:",
        "options": ordered,
        "answer": answer,
        "explain": explain_of(node, title),
    }


def why_quiz(nid: str, node: dict, title: str, check: str) -> dict | None:
    if not re.match(r"(?i)por\s*que\b", check.strip()):
        return None
    summary = first_sentence(node.get("summary") or "")
    learn = node.get("learn") or []
    # Prefer a full causal claim from summary; fall back to learn tip.
    if summary:
        body = summary
        if body.lower().startswith(title.lower()):
            # "Sistema é um conjunto..." → reason about the whole
            correct = f"Porque o sistema é um todo interligado — {clip(body, 100)}"
        else:
            correct = "Porque " + body[0].lower() + body[1:] if body else body
    elif learn:
        tip = learn[0]
        correct = tip if tip.lower().startswith(("porque", "por que")) else f"Porque {tip[0].lower() + tip[1:]}"
    else:
        correct = f"Porque {title} muda entradas, processos, saídas ou feedback."
    wrong = [
        f"Porque {title} é só nome de ferramenta e não muda o processo.",
        "Porque dá para pular o conceito e ir direto à implementação.",
        "Porque o negócio não precisa desse tipo de distinção.",
    ]
    ordered, answer = rot_opts([clip(correct, 150)] + wrong, nid)
    return {
        "scenario": scenario_of(node, title, avoid=correct),
        "prompt": clip(check if "?" in check else f"Por que {title} importa?", 200),
        "options": ordered,
        "answer": answer,
        "explain": explain_of(node, title),
    }


def lesson_question(nid: str, node: dict) -> dict:
    title = node.get("title") or nid
    summary = (node.get("summary") or "").strip()
    learn = [str(x).strip() for x in (node.get("learn") or []) if str(x).strip()]
    check = (node.get("check") or "").strip()
    curated = bool(node.get("curated"))
    hints = node.get("curateHints") or []

    gist = first_sentence(summary) or (
        learn[0] if learn else f"{title} liga problema de negócio à solução."
    )
    tip = learn[0] if learn else gist
    tip2 = learn[1] if len(learn) > 1 else f"ligar {title} ao fluxo conversa → proposta → entrega"
    # Curated lessons: prefer learn tip that matches the check intent
    if curated and learn:
        tip = learn[0]
        tip2 = learn[1] if len(learn) > 1 else tip2

    special = dik_quiz(nid, node, title)
    if special:
        special["_title"] = title
        return no_leak(special)
    special = why_quiz(nid, node, title, check)
    if special:
        special["_title"] = title
        return no_leak(special)

    # Prefer check como pergunta quando for acionável (ex.: Grok / curadoria)
    if check and re.search(
        r"(?i)o que você pediria|qual .+ pediria|próxima tarefa|critério de aceite|"
        r"quem, por quê|qual decisão muda|como .+ aparece|como você aplica",
        check,
    ):
        scenario_txt = scenario_of(node, title, avoid=tip)
        correct = clip(tip, 140)
        wrong = [
            "Um prompt genérico sem objetivo nem critério de pronto",
            "Pedir para gerar tudo e pular diagnóstico de SI",
            "Só pedir código sem evidência (erro, teste, feedback)",
        ]
        if "segurança" in hints or re.search(r"(?i)acesso|trilha|privilégio", tip + check):
            wrong = [
                "Liberar acesso amplo ‘só por agora’ sem trilha nem prazo",
                "Ignorar quem pediu e por quê — o prazo justifica",
                "Documentar depois; primeiro liberar e ver o que acontece",
            ]
        elif "analytics" in hints:
            wrong = [
                "Mais um gráfico bonito sem ligar a decisão",
                "Confiar no número sem checar origem/qualidade",
                "Trocar a métrica toda semana sem critério",
            ]
        elif "requisito" in hints or re.search(r"(?i)aceite", check):
            wrong = [
                "Aceite vago do tipo ‘ficar bom’ / ‘igual o do concorrente’",
                "Só mock visual sem critério verificável",
                "Começar a construir e descobrir o aceite no meio",
            ]
        ordered, answer = rot_opts([correct] + wrong, nid)
        return no_leak(
            {
                "_title": title,
                "scenario": scenario_txt,
                "prompt": clip(check, 200),
                "options": ordered,
                "answer": answer,
                "explain": explain_of(node, title),
            }
        )

    # "O que você perde / cite / qual a diferença"
    if re.search(r"(?i)\b(o que você perde|cite|qual a diferença|dê um exemplo)\b", check):
        if re.search(r"(?i)as-is|to-be|process", check + " " + title):
            correct = "O mapa as-is (como é hoje) e o risco de automatizar o caos"
            wrong = [
                "Nada — tela pronta substitui mapear o processo",
                "Só a stack técnica; o fluxo de negócio não importa",
                "Apenas o design visual da interface",
            ]
        elif re.search(r"(?i)diferença", check):
            correct = clip(tip, 140)
            wrong = [
                "Não há diferença prática — são sinônimos",
                "A diferença é só de ferramenta, não de decisão",
                "Só muda o nome no slide; o ciclo de trabalho é igual",
            ]
        elif re.search(r"(?i)exemplo|cite|dê", check):
            correct = clip(tip, 140)
            wrong = [
                f"Um exemplo que ignora {title} e vai direto à ferramenta",
                "Decorar o termo sem caso concreto",
                "Qualquer print sem fato, impacto ou decisão",
            ]
        else:
            correct = clip(tip, 140)
            wrong = [
                clip(f"{title} é só jargão — não muda decisão nem processo.", 140),
                clip(f"Basta a ferramenta; {title} se resolve depois.", 140),
                clip(f"No ciclo real, {title} pode ser ignorado.", 140),
            ]
        scenario_txt = scenario_of(node, title, avoid=correct)
        ordered, answer = rot_opts([correct] + wrong, nid)
        return no_leak(
            {
                "_title": title,
                "scenario": scenario_txt,
                "prompt": clip(check, 200),
                "options": ordered,
                "answer": answer,
                "explain": explain_of(node, title),
            }
        )

    # Templates: aplicar / risco / significado — resposta NUNCA = enunciado
    mode = sum(ord(c) for c in nid) % 3
    if mode == 0:
        prompt = f"No cenário, qual próxima ação está alinhada com “{title}”?"
        correct = clip(tip, 140) if tip and tip != gist else clip(
            f"Usar “{title}” com objetivo verificável antes de construir",
            140,
        )
        # prefer learn tip as action; if tip looks like definition, wrap it
        if _norm(correct) == _norm(gist):
            correct = clip(f"Aplicar: {tip2}", 140)
        wrong = [
            clip(f"Abrir a ferramenta primeiro e só depois pensar em “{title}”", 140),
            clip("Pedir ao agent gerar a solução sem contexto nem restrições", 140),
            clip(f"Ignorar o cenário e decorar só a definição de “{title}”", 140),
        ]
    elif mode == 1:
        prompt = f"Qual é o risco principal se você ignorar “{title}” neste caso?"
        tip2_clean = tip2[0].lower() + tip2[1:] if tip2 else "o critério do processo"
        correct = clip(f"Seguir sem {clip(tip2_clean, 90)} — decide no escuro", 140)
        wrong = [
            "Nenhum — o prazo importa mais que o conceito",
            "Só estético: a tela fica feia, mas o processo segue",
            "Só de documentação; o sistema se corrige sozinho",
        ]
    else:
        prompt = f"Qual afirmação sobre “{title}” está correta?"
        # significado = learn tip / gist reescrito — não o texto do enunciado
        correct = clip(tip if tip else gist, 140)
        if _norm(correct) == _norm(gist) and learn:
            correct = clip(learn[0], 140)
        wrong = [
            clip(f"Só o nome da ferramenta que substitui “{title}”", 140),
            clip("Um jargão de slide sem efeito em entrada/processo/saída", 140),
            clip(f"Algo que só o gerente precisa; quem constrói pode ignorar “{title}”", 140),
        ]

    scenario_txt = scenario_of(node, title, avoid=correct)
    # se example==summary, scenario_of já evita; reforça com job/situação
    if _norm(scenario_txt) == _norm(correct) or _norm(scenario_txt) == _norm(gist):
        scenario_txt = scenario_of(node, title, avoid=gist + " " + correct)

    ordered, answer = rot_opts([correct] + wrong, nid)
    return no_leak(
        {
            "_title": title,
            "scenario": scenario_txt,
            "prompt": prompt,
            "options": ordered,
            "answer": answer,
            "explain": explain_of(node, title),
        }
    )


def topic_questions(topic_id: str, topic_title: str, children: list[dict], nodes: dict) -> list[dict]:
    qs: list[dict] = []
    titles = [c.get("title") or c.get("id") for c in children[:6]]
    # Âncoras agregadas das aulas do bloco (free facts via source.keyTerms)
    term_bag: list[str] = []
    for c in children[:8]:
        src = (nodes.get(c.get("id") or "") or {}).get("source") or {}
        for t in src.get("keyTerms") or []:
            tl = str(t).strip().lower()
            if tl and tl not in term_bag:
                term_bag.append(tl)
            if len(term_bag) >= 6:
                break
        if len(term_bag) >= 6:
            break
    term_note = f" Âncoras atuais: {', '.join(term_bag[:5])}." if term_bag else ""

    # Q1 — coverage as claims
    correct = clip(
        f"Entender em conjunto: {', '.join(titles[:3])}" + ("…" if len(titles) > 3 else ""),
        140,
    )
    wrong = [
        f"Só marcar Done nas aulas de “{topic_title}”, sem ligar os conceitos.",
        "Memorizar nomes sem conectar a processo/negócio.",
        "Estudar só a última aula do bloco.",
    ]
    opts, ans = rot_opts([correct] + wrong, topic_id + ":1")
    qs.append(
        {
            "id": f"{topic_id}::scope",
            "scenario": (
                f"Você terminou as aulas do bloco “{topic_title}”."
                + (f" Vocabulário visto: {', '.join(term_bag[:4])}." if term_bag else "")
            ),
            "prompt": "O que significa ter completado o bloco de verdade?",
            "options": opts,
            "answer": ans,
            "explain": (
                f"O bloco {topic_title} exige compreensão conjunta das aulas, "
                f"não só checkboxes.{term_note}"
            ),
        }
    )

    # Q2 — first child, reuse lesson shape
    if children:
        first = children[0]
        node = nodes.get(first["id"]) or {"title": first.get("title")}
        q = lesson_question(first["id"] + ":t", node)
        q["id"] = f"{topic_id}::c0"
        qs.append(q)

    # Q3 — apply
    correct3 = clip(
        f"Aplicar “{topic_title}” a um caso real: entrada → processo → saída → feedback",
        140,
    )
    wrong3 = [
        "Só assistir/ler sem anotar decisão nem critério de aceite.",
        "Pedir ao agent gerar tudo sem critérios de aceite.",
        "Misturar todos os blocos sem ordem nem objetivo.",
    ]
    opts3, ans3 = rot_opts([correct3] + wrong3, topic_id + ":3")
    qs.append(
        {
            "id": f"{topic_id}::apply",
            "scenario": f"Peer pede ajuda num caso que envolve “{topic_title}”.",
            "prompt": "Como você demonstra que aprendeu o bloco?",
            "options": opts3,
            "answer": ans3,
            "explain": "Bloco bem feito vira prática: você explica e aplica, não só reconhece o termo.",
        }
    )
    return qs[:3]


def curated_question(nid: str, node: dict) -> dict | None:
    quiz = node.get("lessonQuiz") or {}
    correct = (quiz.get("correct") or "").strip()
    wrong = [str(x).strip() for x in (quiz.get("wrong") or []) if str(x).strip()]
    prompt = (quiz.get("prompt") or "").strip()
    scenario = (quiz.get("scenario") or "").strip()
    if not correct or len(wrong) < 3 or not prompt or not scenario:
        return None
    example = (node.get("example") or "").strip()
    if example and _norm(scenario) == _norm(example):
        return None
    ordered, answer = rot_opts([correct] + wrong[:3], nid)
    return {
        "scenario": scenario,
        "prompt": prompt,
        "options": ordered,
        "answer": answer,
        "explain": (quiz.get("explain") or "").strip() or correct,
    }


def split_case(example: str) -> tuple[str, str]:
    text = re.sub(r"\s+", " ", (example or "").strip())
    parts = re.split(r"(?<=[.!?])\s+", text, maxsplit=1)
    if len(parts) == 2 and parts[1].strip():
        return parts[0].strip(), parts[1].strip()
    return text, ""


def humanities_question(nid: str, node: dict, nodes: dict) -> dict:
    scenario, point = split_case(node.get("example") or "")
    learn = [str(x).strip() for x in (node.get("learn") or []) if str(x).strip()]
    correct = clip(point or (learn[0] if learn else (node.get("summary") or nid)), 160)
    topic_id = node.get("topicId")
    wrong: list[str] = []
    for other_id, other in nodes.items():
        if other_id == nid or other.get("topicId") != topic_id:
            continue
        _, other_point = split_case(other.get("example") or "")
        tip = clip(other_point or ((other.get("learn") or [""])[0] or ""), 160)
        if tip and tip != correct and tip not in wrong:
            wrong.append(tip)
        if len(wrong) == 3:
            break
    while len(wrong) < 3:
        wrong.append("Tratar o caso como opinião solta, sem o critério da aula.")
    ordered, answer = rot_opts([correct] + wrong[:3], nid)
    return {
        "scenario": scenario or (node.get("example") or "").strip(),
        "prompt": (node.get("check") or "").strip() or f"Qual ação corresponde a “{node.get('title')}”?",
        "options": ordered,
        "answer": answer,
        "explain": (node.get("summary") or correct).strip(),
    }


def block_from_bank(topic_id: str, topic_title: str, saved: dict) -> list[dict] | None:
    pack = (saved or {}).get(topic_id) or {}
    questions = pack.get("questions") or []
    if len(questions) < 3:
        return None
    out = []
    for i, item in enumerate(questions[:3]):
        q = dict(item)
        q["id"] = q.get("id") or f"{topic_id}::c{i}"
        if not (q.get("scenario") and q.get("prompt") and q.get("options")):
            return None
        out.append(q)
    return out


def main() -> None:
    force = "--force" in __import__("sys").argv
    if OUT.exists() and not force:
        current = json.loads(OUT.read_text(encoding="utf-8"))
        if current.get("reviewed"):
            print(f"skip {OUT}: banco revisado. Use --force só para rascunho novo.")
            return

    topics_pack = json.loads(TOPICS.read_text(encoding="utf-8"))
    nodes = topics_pack.get("nodes") or {}
    saved_topics = {}
    if OUT.exists():
        try:
            saved_topics = (json.loads(OUT.read_text(encoding="utf-8")).get("topics") or {})
        except Exception:
            saved_topics = {}
    questions = {}
    missing = []
    for nid, node in nodes.items():
        curated = curated_question(nid, node)
        if curated:
            questions[nid] = curated
        else:
            missing.append(nid)
    if missing:
        raise SystemExit(
            "Quiz revisado ausente ou ainda no exemplo da aula: " + ", ".join(missing[:8])
        )

    topic_bank = {}
    missing_blocks = []
    if SI_TREE.exists():
        tree = json.loads(SI_TREE.read_text(encoding="utf-8"))
        for sec in tree.get("sections") or []:
            for topic in sec.get("topics") or []:
                kept = block_from_bank(topic["id"], topic.get("title") or topic["id"], saved_topics)
                if not kept:
                    missing_blocks.append(topic["id"])
                    continue
                topic_bank[topic["id"]] = {
                    "title": topic.get("title") or topic["id"],
                    "questions": kept,
                }
    if GROK_BRIDGE.exists():
        tid = "grok-bridge-core"
        kept = block_from_bank(tid, "Grok Build", saved_topics)
        if not kept:
            missing_blocks.append(tid)
        else:
            topic_bank[tid] = {"title": "Ponte Ciclo 0", "questions": kept}
    if missing_blocks:
        raise SystemExit("Quiz de bloco revisado ausente: " + ", ".join(missing_blocks[:8]))

    payload = {
        "version": 13,
        "reviewed": True,
        "xpPerCorrect": 15,
        "xpPerfectBonus": 40,
        "xpTopicPass": 45,
        "note": "v13: quiz da aula usa caso novo; bloco tem perguntas próprias.",
        "questions": questions,
        "topics": topic_bank,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} | lessons={len(questions)} topicBlocks={len(topic_bank)}")


if __name__ == "__main__":
    main()
