#!/usr/bin/env python3
"""
Curadoria inteligente aula a aula (SI + Grok).

Classifica a aula (seção + título), monta summary/learn/example/jobBridge/check
com cenários do ciclo trabalho (Bom Sabor / peer → proposta → build → feedback),
e escolhe vídeos do banco por score semântico.

Uso:
  python sync/curate_lessons.py
  python sync/curate_lessons.py --section foundations
  python sync/generate_quizzes.py   # depois, para alinhar quizzes
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "data" / "roadmaps" / "information-systems-m21g9.json"
TOPICS = ROOT / "data" / "si-topics.json"
BANK = ROOT / "data" / "video-bank.json"
GROK = ROOT / "data" / "grok-bridge.json"
REPORT = ROOT / "data" / "curate-report.json"
FACTS = ROOT / "data" / "free-facts-cache.json"
ROADMAP_URL = "https://roadmap.sh/ai/roadmap/information-systems-m21g9"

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
    "grok-bridge": "Você usa Grok Build no ciclo real: conversa → brief → build → evidência.",
}

SECTION_VERB = {
    "foundations": "nomear o conceito no mapa entrada → processo → saída → feedback",
    "organizational-context": "ligar o conceito ao processo as-is/to-be e aos stakeholders",
    "data-management": "tratar dado com qualidade, modelo e propósito antes da ferramenta",
    "systems-analysis": "transformar conversa em requisito verificável",
    "system-design": "escolher estrutura que suporte o fluxo e o feedback",
    "software-development": "entregar incremento testável com qualidade",
    "infrastructure": "garantir ambiente, rede e operação alinhados ao sistema",
    "security-and-privacy": "proteger dado e acesso com rastreio e mínimo privilégio",
    "enterprise-systems": "integrar processos entre sistemas sem duplicar trabalho",
    "analytics-and-decision-support": "gerar informação que muda decisão, não só gráfico",
    "project-and-service-management": "cortar escopo com aceite e serviço contínuo",
    "implementation-and-operations": "implantar com treinamento, monitoração e rollback",
    "governance-and-strategy": "alinhar TI a valor, risco e governança",
    "advanced-topics": "avaliar fit da tecnologia ao problema, não ao hype",
    "grok-bridge": "usar o agent com objetivo verificável e evidência",
}

# Extra keywords per section to bias video search
SECTION_VIDEO_KEYS = {
    "foundations": ["information system", "data information knowledge", "MIS", "system thinking"],
    "organizational-context": ["business process", "stakeholder", "requirements", "user story", "BPM"],
    "data-management": ["database", "SQL", "data quality", "ERD", "normalization", "ETL"],
    "systems-analysis": ["systems analysis", "use case", "UML", "sequence diagram", "DFD", "requirements"],
    "system-design": ["system design", "architecture", "API", "design pattern", "modularity"],
    "software-development": ["software development", "testing", "CI", "message queue", "integration", "code review"],
    "infrastructure": ["cloud", "networking", "docker", "server", "DevOps", "infrastructure"],
    "security-and-privacy": ["cybersecurity", "privacy", "authentication", "CIA triad", "risk", "GDPR"],
    "enterprise-systems": ["ERP", "CRM", "enterprise", "integration", "SOA"],
    "analytics-and-decision-support": ["business intelligence", "analytics", "KPI", "dashboard", "decision tree"],
    "project-and-service-management": ["agile", "scrum", "ITIL", "project management", "backlog"],
    "implementation-and-operations": ["deployment", "change management", "monitoring", "incident", "runbook"],
    "governance-and-strategy": ["IT governance", "strategy", "compliance", "COBIT"],
    "advanced-topics": ["AI", "blockchain", "IoT", "emerging technology"],
    "grok-bridge": ["AI coding", "prompt engineering", "copilot", "cursor", "agent"],
}

STOP = {
    "the", "and", "for", "with", "from", "into", "that", "this", "what", "when",
    "how", "are", "is", "of", "to", "in", "a", "an", "or", "on", "by", "as",
}


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "")).strip()


def title_words(title: str) -> list[str]:
    return [w for w in re.findall(r"[A-Za-zÀ-ÿ0-9]+", title) if w.lower() not in STOP and len(w) > 2]


def classify_hints(title: str) -> list[str]:
    t = title.lower()
    hints = []
    # Tokens curtos com \b para não casar dentro de Decision/Architecture etc.
    rules = [
        (r"data|dado|metadata|quality|model|schema|\bsql\b|warehouse|lake|\betl\b|normalization", "dado"),
        (r"info|knowledge|conhecimento|dikw|wisdom", "info"),
        (r"process|workflow|bottleneck|\bbpm\b|value chain|as-is|to-be|mapping", "processo"),
        (r"require|stakeholder|interview|workshop|user stor|use case|aceit|persona|elicitation", "requisito"),
        (r"design|architect|pattern|\bapi\b|modular|component|interface|\buml\b|sequence|class diagram|\berd\b|\bdfd\b|queue|message|integrat", "design"),
        (r"\btest\b|\bqa\b|review|\bci\b|\bcd\b|\bcode\b|debug|refactor|unit test|\btdd\b", "qualidade"),
        (r"secur|privacy|auth|threat|risk|\bcia\b|encrypt|access|compliance|gdpr|continuity", "segurança"),
        (r"cloud|network|server|infra|docker|kubern|virtual|\bos\b|storage|\bdns\b|load balanc", "infra"),
        (r"analytic|\bbi\b|decision|metric|\bkpi\b|dashboard|tree|forecast|visualization|report", "analytics"),
        (r"project|scrum|agile|service|\bitil\b|backlog|sprint|kanban|incident|\bsla\b|change", "projeto"),
        (r"\berp\b|\bcrm\b|enterprise|\bsoa\b|\besb\b|middleware|master data", "enterprise"),
        (r"govern|strateg|policy|cobit|portfolio|alignment", "governança"),
        (r"\bops\b|monitor|runbook|rollback|training|go-live|release|incident", "ops"),
        (r"system|feedback|boundar|open|closed|sociotechnical|\btps\b|\bmis\b|\bdss\b", "sistema"),
        (r"hardware|software|people|procedure|network", "componente"),
    ]
    for pat, tag in rules:
        if re.search(pat, t):
            hints.append(tag)
    return hints or ["geral"]


def load_facts() -> dict:
    if not FACTS.exists():
        return {}
    try:
        return json.loads(FACTS.read_text(encoding="utf-8")).get("byId") or {}
    except Exception:
        return {}


def curated_block(
    section_id: str,
    title: str,
    topic_title: str,
    fact: dict | None = None,
) -> dict:
    scene = SECTION_SCENE.get(section_id, SECTION_SCENE["foundations"])
    verb = SECTION_VERB.get(section_id, "aplicar o conceito no ciclo de trabalho")
    # Classifica com título da aula + do tópico (reduz “geral”)
    hints = classify_hints(f"{title} {topic_title}")
    hint = hints[0]
    words = title_words(title)
    focus = " ".join(words[:4]) if words else title
    fact = fact if isinstance(fact, dict) and fact.get("ok") else None
    terms = list((fact or {}).get("keyTerms") or [])[:6]

    hook = ""
    if fact:
        hook = (fact.get("extract") or fact.get("ptHook") or "").strip()
        hook = re.sub(r"\s+", " ", hook)
        if len(hook) > 220:
            hook = hook[:217].rsplit(" ", 1)[0] + "…"
    if hook:
        summary = (
            f"{title}, em “{topic_title}”, serve para {verb}. "
            f"{hook} "
            f"Na prática, use {title} para separar o fato da opinião e decidir o próximo passo."
        )
    else:
        summary = (
            f"{title} faz parte de “{topic_title}” e serve para {verb}. "
            f"Explique o conceito com um exemplo do fluxo, diga o que entra, o que sai "
            f"e qual erro aparece se {title} for ignorado."
        )

    learn_by_hint = {
        "dado": [
            f"Separar fato bruto de interpretação ao falar de {title}",
            f"Exigir unidade, origem e qualidade antes de usar {title}",
            f"Ligar {title} a uma pergunta de negócio mensurável",
        ],
        "info": [
            f"Mostrar como {title} transforma dado em decisão",
            f"Citar um exemplo concreto de {title} no Bom Sabor / no trabalho",
            f"Explicar o que muda se {title} estiver errado",
        ],
        "processo": [
            f"Mapear as-is envolvendo {title} antes do to-be",
            f"Achar gargalo ou medida ligada a {title}",
            f"Não automatizar {title} sem regra e dono claros",
        ],
        "requisito": [
            f"Transformar conversa em requisito verificável sobre {title}",
            f"Escrever critério de aceite para {title}",
            f"Validar {title} com o stakeholder certo (não só com o peer)",
        ],
        "design": [
            f"Escolher quando {title} ajuda o fluxo (e quando é overkill)",
            f"Desenhar {title} com entrada, saída e responsabilidade claras",
            f"Revisar {title} com alguém antes de implementar",
        ],
        "qualidade": [
            f"Definir como testar {title} antes de marcar pronto",
            f"Incluir {title} no Definition of Done do ticket",
            f"Registrar evidência (log, teste, review) ligada a {title}",
        ],
        "segurança": [
            f"Nomear o ativo e o risco ligados a {title}",
            f"Aplicar mínimo privilégio em decisões de {title}",
            f"Registrar trilha (quem/quando/por quê) para {title}",
        ],
        "infra": [
            f"Documentar o ambiente onde {title} precisa existir",
            f"Comparar homologação vs produção sob a ótica de {title}",
            f"Definir dono e runbook mínimo para {title}",
        ],
        "analytics": [
            f"Ligar {title} a uma decisão (não só a um gráfico)",
            f"Checar qualidade da base antes de confiar em {title}",
            f"Definir o que muda no negócio se {title} estiver errado",
        ],
        "projeto": [
            f"Cortar escopo com {title} e Definition of Done",
            f"Usar {title} para alinhar expectativa com peer/gerente",
            f"Registrar risco/impedimento ligado a {title}",
        ],
        "enterprise": [
            f"Mapear onde {title} evita digitar o mesmo dado duas vezes",
            f"Definir contrato/integração mínima envolvendo {title}",
            f"Identificar dono do processo atravessado por {title}",
        ],
        "governança": [
            f"Ligar {title} a valor, risco ou conformidade",
            f"Explicar quem decide e quem é dono de {title}",
            f"Recusar ‘mais TI’ sem critério quando {title} estiver em jogo",
        ],
        "ops": [
            f"Preparar treinamento/rollback ligados a {title}",
            f"Definir o que monitorar após mudança envolvendo {title}",
            f"Escrever o passo a passo mínimo de {title} no go-live",
        ],
        "sistema": [
            f"Situar {title} no mapa entrada → processo → saída → feedback",
            f"Dizer o que fica dentro/fora do limite quando fala de {title}",
            f"Dar um exemplo de {title} no Bom Sabor ou no seu time",
        ],
        "componente": [
            f"Explicar o papel de {title} entre hardware, software, dados, pessoas e processos",
            f"Mostrar o que quebra se {title} falhar no fluxo",
            f"Ligar {title} a um procedimento real do dia a dia",
        ],
        "geral": [
            f"Definir {title} em uma frase no contexto de SI",
            f"Dar um exemplo de {title} no fluxo conversa → proposta → build → feedback",
            f"Identificar o risco de ignorar {title} na entrega",
        ],
    }
    learn = list(learn_by_hint.get(hint, learn_by_hint["geral"]))
    if terms:
        learn[0] = (
            f"Conectar {title} a termos reais ({', '.join(terms[:3])}) "
            f"antes de falar de ferramenta"
        )

    example_by_hint = {
        "dado": (
            f"{scene} "
            f"Com {title}: você pergunta ‘o que é fato vs opinião?’ e só então monta a visão "
            f"(unidade, origem, qualidade)."
        ),
        "info": (
            f"{scene} "
            f"Você usa {title} para transformar o caderno/planilha em resposta que o dono "
            f"consegue usar na sexta — não só uma lista de números."
        ),
        "processo": (
            f"{scene} "
            f"Você desenha o fluxo atual destacando onde {title} aparece (e onde dói), "
            f"antes de falar de app."
        ),
        "requisito": (
            f"{scene} "
            f"Você transforma o áudio/pedido em {title}: objetivo, restrições e critério de aceite "
            f"em linguagem verificável."
        ),
        "design": (
            f"{scene} "
            f"Antes de codar, você esboça {title} mostrando quem fala com quem e o que passa na fronteira."
        ),
        "qualidade": (
            f"{scene} "
            f"Você inclui {title} no DoD: sem evidência (teste, review, log), o ticket não fecha."
        ),
        "segurança": (
            f"{scene} "
            f"Antes de liberar, você aplica {title}: quem precisa, por quê, por quanto tempo, com trilha."
        ),
        "infra": (
            f"{scene} "
            f"Você confere {title} em homologação vs produção e anota a diferença antes do deploy."
        ),
        "analytics": (
            f"{scene} "
            f"Em vez de mais gráfico, você usa {title} para responder: ‘se isso estiver errado, "
            f"qual decisão muda?’"
        ),
        "projeto": (
            f"{scene} "
            f"Você usa {title} para cortar o escopo: o que entra neste sprint e o que fica explícito fora."
        ),
        "enterprise": (
            f"{scene} "
            f"Você localiza onde {title} evita retrabalho entre sistemas e quem é dono do dado mestre."
        ),
        "governança": (
            f"{scene} "
            f"Você responde com {title}: valor esperado, risco e quem decide — sem ‘mais TI’ genérico."
        ),
        "ops": (
            f"{scene} "
            f"No plano de go-live, {title} aparece com dono, checklist e critério de rollback."
        ),
        "sistema": (
            f"{scene} "
            f"Você marca no mapa do sistema onde {title} entra: entrada, processo, saída ou feedback."
        ),
        "componente": (
            f"{scene} "
            f"Você aponta qual papel {title} tem no sociotécnico (gente + procedimento + tech)."
        ),
        "geral": (
            f"{scene} "
            f"Você usa {title} assim: registra o fato, o impacto e o critério de pronto "
            f"antes de propor solução."
        ),
    }
    example = example_by_hint.get(hint, example_by_hint["geral"])

    job = (
        f"Na próxima tarefa que envolva {title}, escreva o contexto, o objetivo, "
        f"a restrição e o critério de aceite antes de construir. "
        f"O foco desta aula é {focus}."
    )
    check = f"Em uma frase: que decisão muda quando você aplica {title}?"
    if hint == "requisito":
        check = f"Escreva um critério de aceite verificável que use {title}."
    elif hint == "segurança":
        check = f"Quem, por quê e por quanto tempo — como você aplica {title} neste pedido de acesso?"
    elif hint == "analytics":
        check = f"Qual decisão muda se {title} estiver errado?"
    elif hint == "processo":
        check = f"O que você perde se automatizar sem mapear {title}?"

    queries = [
        f"{title} information systems explained",
        f"{title} {topic_title} tutorial",
        f"what is {title} in MIS",
        f"{focus} explained simply",
    ]
    if terms:
        queries = [
            f"{title} {' '.join(terms[:3])} explained",
            f"{title} information systems explained",
            f"{' '.join(terms[:2])} tutorial beginners",
            f"what is {title} in MIS",
        ]

    out = {
        "title": title,
        "summary": summary,
        "learn": learn,
        "example": example,
        "jobBridge": job,
        "check": check,
        "queries": queries,
    }
    if fact:
        out["source"] = {
            "kind": "wikipedia",
            "wikiTitle": fact.get("wikiTitle"),
            "url": fact.get("url"),
            "keyTerms": terms,
        }
    return out


def score_video(
    video: dict,
    title: str,
    section_id: str,
    tags: list[str],
    extra_terms: list[str] | None = None,
) -> float:
    vt = (video.get("title") or "").lower()
    ch = (video.get("channel") or "").lower()
    blob = f"{vt} {ch}"
    score = 0.0
    words = title_words(title)
    hits = 0
    for w in words:
        wl = w.lower()
        if wl in blob:
            score += 4.0
            hits += 1
        # soft stem: plurals / partial
        elif len(wl) >= 5 and wl[:5] in blob:
            score += 1.5
            hits += 1
    if hits == 0:
        score -= 2.0
    for t in tags:
        if t.lower() in blob:
            score += 1.2
    for kw in SECTION_VIDEO_KEYS.get(section_id, []):
        if kw.lower() in blob:
            score += 2.0
    for et in extra_terms or []:
        if et.lower() in blob:
            score += 1.8
    dur = str(video.get("duration") or "")
    m = re.search(r"(\d+)\s*m", dur)
    if m:
        minutes = int(m.group(1))
        if 3 <= minutes <= 25:
            score += 2.0
        elif minutes > 45:
            score -= 1.5
    if any(x in vt for x in ("full course", "9 hour", "hours", "complete course", "bootcamp")):
        score -= 3.0
    return score


def pick_videos(
    title: str,
    section_id: str,
    bank: list[dict],
    used: set[str],
    want: int = 1,
    prev: list | None = None,
    extra_terms: list[str] | None = None,
    allow_yt: bool = True,
) -> list[dict]:
    """Delega ao critério único (video_quality) — mesmo padrão do catálogo."""
    from video_quality import pick_best_video

    bank_by_id = {v["videoId"]: v for v in bank if v.get("videoId")}
    out = pick_best_video(
        title,
        section_id,
        bank_by_id,
        used,
        extra_terms=extra_terms,
        section_keywords=SECTION_VIDEO_KEYS.get(section_id) or [],
        allow_yt=allow_yt,
    )
    # sync new bank entries back into list
    known = {v.get("videoId") for v in bank}
    for vid, entry in bank_by_id.items():
        if vid not in known:
            bank.append(entry)
            known.add(vid)
    if out:
        return out[:want]
    # Fallback: keep previous only if still not junk/weak
    if prev:
        from video_quality import is_weak_video

        for v in prev[:want]:
            vid = v.get("videoId")
            if vid and vid not in used and not is_weak_video(title, v, extra_terms, section_id):
                used.add(vid)
                return [{**v, "why": v.get("why") or f"Mantido para “{title}”"}]
    return []


def iter_leaves(tree: dict) -> list[dict]:
    out = []
    for sec in tree.get("sections") or []:
        for topic in sec.get("topics") or []:
            for ch in topic.get("children") or []:
                out.append(
                    {
                        "id": ch["id"],
                        "title": ch.get("title") or ch["id"],
                        "sectionId": sec["id"],
                        "sectionTitle": sec.get("title") or sec["id"],
                        "topicId": topic["id"],
                        "topicTitle": topic.get("title") or topic["id"],
                    }
                )
    return out


def grok_leaves() -> list[dict]:
    if not GROK.exists():
        return []
    data = json.loads(GROK.read_text(encoding="utf-8"))
    out = []
    for step in data.get("steps") or []:
        out.append(
            {
                "id": step["id"],
                "title": step.get("title") or step["id"],
                "sectionId": "grok-bridge",
                "sectionTitle": "Grok Build",
                "topicId": "grok-bridge-core",
                "topicTitle": "Ponte Ciclo 0",
                "preset": {
                    "summary": step.get("description") or "",
                    "jobBridge": step.get("jobBridge") or "",
                },
            }
        )
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--section", default="")
    ap.add_argument("--want", type=int, default=1)
    args = ap.parse_args()

    tree = json.loads(TREE.read_text(encoding="utf-8"))
    existing = {}
    if TOPICS.exists():
        existing = (json.loads(TOPICS.read_text(encoding="utf-8")).get("nodes") or {})

    bank = []
    if BANK.exists():
        bank = list(json.loads(BANK.read_text(encoding="utf-8")).get("videos") or [])
    facts = load_facts()

    leaves = iter_leaves(tree) + grok_leaves()
    if args.section:
        leaves = [l for l in leaves if l["sectionId"] == args.section]

    used: set[str] = set()
    nodes: dict = {}
    report = {
        "curated": 0,
        "keptOfficial": 0,
        "videosAssigned": 0,
        "weakVideo": [],
        "hintCounts": {},
        "withFacts": 0,
        "withoutFacts": 0,
    }

    try:
        from deepen_content import GROK_RICH  # type: ignore
    except Exception:
        GROK_RICH = {}

    for leaf in leaves:
        nid = leaf["id"]
        prev = existing.get(nid) or {}
        if prev.get("textCurated"):
            block = {
                "title": leaf["title"],
                "summary": prev.get("summary") or "",
                "learn": prev.get("learn") or [],
                "example": prev.get("example") or "",
                "jobBridge": prev.get("jobBridge") or "",
                "check": prev.get("check") or "",
                "queries": prev.get("queries") or [],
                "lessonQuiz": prev.get("lessonQuiz"),
                "textCurated": True,
                "textVersion": prev.get("textVersion") or 1,
            }
        elif nid in GROK_RICH:
            rich = GROK_RICH[nid]
            block = {
                "title": leaf["title"],
                "summary": (leaf.get("preset") or {}).get("summary")
                or prev.get("summary")
                or rich.get("example", ""),
                "learn": rich["learn"],
                "example": rich["example"],
                "jobBridge": rich["jobBridge"],
                "check": rich["check"],
                "queries": prev.get("queries")
                or [
                    "AI coding assistant workflow",
                    "prompt engineering for developers",
                ],
            }
            if (leaf.get("preset") or {}).get("summary"):
                block["summary"] = leaf["preset"]["summary"]
        else:
            fact = facts.get(nid)
            block = curated_block(
                leaf["sectionId"], leaf["title"], leaf["topicTitle"], fact=fact
            )
            if fact and fact.get("ok"):
                report["withFacts"] += 1
            else:
                report["withoutFacts"] += 1

        fact = facts.get(nid) if nid not in GROK_RICH else None
        extra_terms = list((fact or {}).get("keyTerms") or []) if fact else []
        if prev.get("textCurated") and prev.get("videos"):
            vids = list(prev.get("videos") or [])
            for video in vids:
                vid = video.get("videoId") or video.get("url")
                if vid:
                    used.add(vid)
        else:
            vids = pick_videos(
                leaf["title"],
                leaf["sectionId"],
                bank,
                used,
                want=args.want,
                prev=prev.get("videos") or [],
                extra_terms=extra_terms,
            )
        if not vids:
            report["weakVideo"].append(nid)

        hints = classify_hints(f"{leaf['title']} {leaf['topicTitle']}")
        for h in hints:
            report["hintCounts"][h] = report["hintCounts"].get(h, 0) + 1

        reads = []
        if prev.get("textCurated") and prev.get("reads"):
            reads = list(prev.get("reads") or [])
        else:
            if fact and fact.get("ok") and fact.get("url"):
                reads.append(
                    {
                        "title": f"Wikipedia — {fact.get('wikiTitle') or leaf['title']}",
                        "url": fact["url"],
                    }
                )
            for r in (fact or {}).get("sectionReads") or []:
                if r not in reads and all(x.get("url") != r.get("url") for x in reads):
                    reads.append(r)
            reads.append({"title": f"roadmap.sh SI — {leaf['title']}", "url": ROADMAP_URL})
            # keep unique extra reads from previous that aren't duplicates
            for r in prev.get("reads") or []:
                if all(x.get("url") != r.get("url") for x in reads):
                    reads.append(r)
            reads = reads[:5]

        local_sections = {
            "cidadania-responsabilidade",
            "estudos-socioantropologicos",
            "raciocinio-logico",
            "leitura-producao-textos",
            "lgpd-texto",
        }
        if prev.get("officialLinks"):
            official = prev.get("officialLinks")
            report["keptOfficial"] += 1
        elif leaf["sectionId"] in local_sections:
            official = []
        elif nid.startswith("grok-bridge"):
            official = [{"title": "Abrir no roadmap.sh", "url": "https://roadmap.sh/grok-build"}]
        else:
            official = [{"title": "Abrir no roadmap.sh", "url": ROADMAP_URL}]

        node = {
            **prev,
            **block,
            "sectionId": leaf["sectionId"],
            "topicId": leaf["topicId"],
            "videos": vids,
            "officialLinks": official,
            "reads": reads,
            "curated": True,
            "curateHints": hints,
        }
        if prev.get("officialLinksPending") and not official:
            node["officialLinksPending"] = prev.get("officialLinksPending")
        nodes[nid] = node
        report["curated"] += 1
        report["videosAssigned"] += len(vids)

    for nid, node in existing.items():
        if nid not in nodes:
            nodes[nid] = node

    payload = {
        "version": 6,
        "schema": "si-topics-curated",
        "curateVersion": 3,
        "nodes": nodes,
    }
    TOPICS.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"Curated {report['curated']} lessons → {TOPICS} | "
        f"videos={report['videosAssigned']} | weak={len(report['weakVideo'])} | "
        f"facts={report.get('withFacts', 0)}/{report.get('withoutFacts', 0)} | "
        f"hints={report['hintCounts']}"
    )


if __name__ == "__main__":
    main()
