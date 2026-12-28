#!/usr/bin/env python3
"""
Critério único de vídeo — Trilha SI e catálogo roadmap.sh.

Regras:
- título do vídeo deve cobrir o tema (title hits / stem)
- rejeita lixo, conteúdo infantil e desvio de domínio (ex.: binário em “Data” de SI)
- prefere 3 a 25 minutos; acima de 45 minutos ou curso completo sai
- a query nomeia o conceito; sem “explained” ou “tutorial” solto como busca padrão
- olha título + canal + descrição + tags quando existirem
- bank primeiro; se fraco → yt-dlp com queries direcionadas
- usado por curate_lessons, curate_catalog_si, ingest_study e reaudit
"""
from __future__ import annotations

import re
import time
from typing import Callable

from search_videos import search_with_cache

JUNK_TITLE = (
    "earn money",
    "unlock more surveys",
    "asmr",
    "minecraft",
    "fortnite",
    "yandere",
    "medical scribe",
    "clinical documentation",
    "mukbang",
    "roblox",
    "gta 5",
    "gta san andreas",
    "gta online",
    "samp ",
    "onlyfans",
    "gemini skills",
    "brain-computer interface",
    "open brain surgery",
    "for kids",
    "kids song",
    "safety song",
    "nursery",
    "grades k-2",
    "grades k2",
    "grades 1-3",
    "hopscotch",
    "baby shark",
    "cocomelon",
    "official music video",
    "lyrics video",
    "lyric video",
    "nightcore",
    "tiktok compilation",
    "funny moments",
    "try not to laugh",
)

# Termos curtos/ambiguos: só com fronteira de palavra (evita leanvlog → vlog)
JUNK_WORD_RE = re.compile(
    r"\b(?:gameplay|walkthrough|reaction|prank|unboxing|vlog|haul|asmr|minecraft|"
    r"fortnite|roblox|mukbang)\b",
    re.I,
)

STOP = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "how",
    "what",
    "why",
    "use",
    "using",
    "its",
    "are",
    "was",
    "all",
    "any",
    "not",
    "you",
    "your",
}

# Âncoras de domínio SI / conceito de negócio — pedidas em títulos genéricos.
DOMAIN_HINTS = (
    "information system",
    "information systems",
    " mis ",
    "dikw",
    "data to wisdom",
    "data, information, knowledge",
    "data vs information",
    "data, information",
    "knowledge pyramid",
    "management information",
    "decision support",
    "business",
    "organization",
    "organisation",
    "enterprise",
    "systems theory",
    "system boundary",
    "systems boundary",
    "system boundaries",
    "systems boundaries",
    "system environment",
    "spatial computing",
    "augmented reality",
    "virtual reality",
    "mixed reality",
    "hardware vs software",
    "hardware and software",
    "software components",
    "computer hardware",
    "computer system",
    "computer basics",
    "systems thinking",
    "causal loop",
    "causal loops",
    "feedback loop",
    "feedback loops",
    "dikw",
    "ict explained",
    "components of ict",
    "components of information",
    "management reporting",
    "it governance",
    "project planning",
    "software testing",
    "software maintenance",
    "application maintenance",
    "business process",
    "capital budgeting",
    "code review",
    "configuration management",
    "cmdb",
    "scenario analysis",
    "development lifecycle",
    "requirements priorit",
    "moscow",
    "product backlog",
    "systems analysis",
    "requirements elicitation",
    "observability",
    "deployment strateg",
    "scrum",
    "kanban",
    "wcag",
    "accessibility",
    "cpu",
    "ram",
    # Grok / coding assistant (títulos de aula genéricos)
    "prompt engineering",
    "ai prompts",
    "ai agent",
    "coding agent",
    "coding assistant",
    "github copilot",
    "test-driven development",
)

# Score mínimo do bank antes de aceitar sem busca
MIN_ACCEPT_SCORE = 9.0
VIDEO_QUALITY_VERSION = 9
HARD_MAX_MINUTES = 45

# Grok Bridge: títulos de aula genéricos (First task, Setting Up…).
# Aceita plural (prompts/agents) e variações comuns de coding assistant.
GROK_TOPIC_TITLES = {
    "introduction",
    "setting up",
    "first task",
    "requirements prompt",
    "test → feedback → iterate",
    "test -> feedback -> iterate",
}
GROK_ANCHOR_RE = re.compile(
    r"\b(?:ai\s+)?agents?\b|\bcoding\s+agents?\b|\bcopilot\b|\bprompts?\b|"
    r"\bprompt\s+engineering\b|\btdd\b|\btest[- ]driven\b|\bllm\b|"
    r"\bcoding\s+assistant\b|\bgrok\b|\bgithub\s+copilot\b|\bdevtools?\b",
    re.I,
)
GROK_DOMAIN_HINTS = (
    "prompt engineering",
    "ai prompts",
    "ai agent",
    "coding agent",
    "coding assistant",
    "github copilot",
    "test-driven development",
    "software developer",
)

HUM_SECTIONS = {
    "cidadania-responsabilidade",
    "estudos-socioantropologicos",
}


def duration_minutes(video: dict) -> int:
    raw = video.get("durationSec")
    if isinstance(raw, (int, float)) and raw > 0:
        return max(1, int(round(float(raw) / 60)))
    dur = str(video.get("duration") or "")
    if ":" in dur:
        parts = [int(p) for p in dur.split(":") if p.isdigit()]
        if len(parts) == 3:
            return parts[0] * 60 + parts[1]
        if len(parts) == 2:
            return parts[0]
    match = re.search(r"(\d+)", dur)
    return int(match.group(1)) if match else 0


def is_long_course(video: dict) -> bool:
    title = (video.get("title") or "").lower()
    if any(mark in title for mark in ("full course", "complete course", "bootcamp", "full tutorial course")):
        return True
    if re.search(r"\b\d+\s*hours?\b", title):
        return True
    minutes = duration_minutes(video)
    return minutes > HARD_MAX_MINUTES


def video_blob(video: dict) -> str:
    parts = [
        video.get("title") or "",
        video.get("channel") or "",
        video.get("description") or "",
        " ".join(str(t) for t in (video.get("tags") or [])),
        video.get("why") or "",
    ]
    return " ".join(parts).lower()


def is_junk_title(title: str) -> bool:
    tl = (title or "").lower()
    if any(j in tl for j in JUNK_TITLE):
        return True
    if JUNK_WORD_RE.search(tl):
        # walkthrough/gameplay OK em tutoriais de software/cloud; lixo em jogos
        if re.search(r"\b(?:walkthrough|gameplay)\b", tl) and re.search(
            r"\b(?:software|azure|aws|tutorial|sdlc|system|cloud|api|devops|"
            r"information|requirements|security|python|java|sql)\b",
            tl,
        ):
            return False
        return True
    return False


def is_junk_video(video: dict) -> bool:
    # Título/canal: lixo explícito. Descrição inteira gera falso positivo
    # (ex.: "vlog" em link/hashtag de aula boa).
    head = f"{video.get('title') or ''} {video.get('channel') or ''}"
    if is_junk_title(head):
        return True
    desc = (video.get("description") or "")[:500].lower()
    strong = (
        "for kids",
        "kids song",
        "official music video",
        "lyrics video",
        "baby shark",
        "cocomelon",
        "onlyfans",
        "clinical documentation",
        "medical scribe",
    )
    return any(s in desc for s in strong)


def _word_variants(word: str) -> set[str]:
    """Singular/plural leve para casar prompts↔prompt, systems↔system."""
    w = (word or "").lower()
    out = {w}
    if len(w) >= 4 and w.endswith("ies"):
        out.add(w[:-3] + "y")
    elif len(w) >= 4 and w.endswith("es") and not w.endswith("ses"):
        out.add(w[:-2])
        out.add(w[:-1])
    elif len(w) >= 3 and w.endswith("s") and not w.endswith("ss"):
        out.add(w[:-1])
    else:
        out.add(w + "s")
        if w.endswith("y") and len(w) >= 4:
            out.add(w[:-1] + "ies")
    return out


def title_hits(topic_title: str, video_title: str) -> int:
    words = {
        w
        for w in re.findall(r"[a-z0-9]{3,}", (topic_title or "").lower())
        if w not in STOP
    }
    vt = (video_title or "").lower()
    hits = 0
    for w in words:
        if any(v in vt for v in _word_variants(w)):
            hits += 1
            continue
        if len(w) >= 5 and w[:5] in vt:
            hits += 1
    return hits


def _topic_key(topic_title: str) -> str:
    return re.sub(r"\s+", " ", (topic_title or "").strip().lower())


def _is_grok_context(topic_title: str, context_id: str = "") -> bool:
    ctx = (context_id or "").lower()
    return "grok" in ctx or _topic_key(topic_title) in GROK_TOPIC_TITLES


def _is_humanas_context(context_id: str = "") -> bool:
    return (context_id or "").lower() in HUM_SECTIONS


def off_topic_reason(topic_title: str, video: dict, context_id: str = "") -> str | None:
    """
    Rejeita desvio de domínio mesmo com palavra do título batendo.
    Ex.: aula Data (SI) ≠ números binários; Boundaries (sistemas) ≠ música infantil.
    """
    blob = video_blob(video)
    topic = _topic_key(topic_title)
    ctx = (context_id or "").lower()

    if is_junk_video(video):
        return "junk/kids/music"
    if is_long_course(video):
        return "long course"

    binaryish = bool(
        re.search(
            r"\bbinary numbers?\b|\bdecimal and binary\b|\bhexadecimal\b|"
            r"\b1s and 0s\b|\bones and zeros\b|\bbase[- ]?2\b|\btransistors?\b",
            blob,
        )
    )
    allows_binary = bool(
        re.search(
            r"\bbit\b|\bbyte\b|\bencoding\b|\bascii\b|\bunicode\b|"
            r"\brepresentation\b|\bdigital logic\b",
            topic,
        )
    ) or "encoding" in ctx or "representation" in ctx
    if binaryish and not allows_binary:
        # Data/Information em SI = fato → decisão, não conversão de base
        if topic in {"data", "information", "knowledge", "spatial computing"} or "foundations" in ctx:
            if not re.search(r"dikw|data vs information|information system|spatial computing|ar\b|vr\b", blob):
                return "binary/number-base off-topic"

    if topic == "data":
        if re.search(r"\bgis\b|geographic information|data mining|excel tutorial", blob) and not re.search(
            r"\bdikw\b|data vs information|what is data|raw data|information systems?",
            blob,
        ):
            return "data sibling topic"
        if binaryish:
            return "binary for SI data"

    if topic == "boundaries":
        if re.search(r"\bsong\b|\bkids\b|\bsafety\b|\bpersonal boundary|\bhealthy boundary", blob):
            return "personal/kids boundaries"
        if not re.search(
            r"system|systems|organisation|organization|enterprise|context|requirements|mis|boundary chart|environment",
            blob,
        ):
            return "missing systems-boundary context"

    if topic == "spatial computing":
        if not re.search(r"spatial computing|\bar\b|\bvr\b|\bmr\b|\bxr\b|augmented|virtual reality|mixed reality", blob):
            return "missing spatial/AR/VR context"

    if topic == "hardware":
        if re.search(r"for kids|grades k|nursery|song", blob):
            return "kids hardware"
        if not re.search(r"hardware|cpu|ram|motherboard|components|software", blob):
            return "missing hardware context"

    if topic == "procedures":
        if re.search(r"stored procedure|sql procedure|pl/?sql", blob):
            return "sql stored procedures not IS procedures"

    # --- Ambíguos da trilha SI (palavra do título bate, domínio errado) ---
    if topic == "maintenance":
        facility = bool(
            re.search(
                r"\bmaximo\b|\bpreventative\b|\bhvac\b|\bfacility\b|\bfleet\b|"
                r"\bcar maintenance\b|\boil change\b|\bpredictive maintenance sensor\b|"
                r"\bequipment maintenance\b|\bwork order\b",
                blob,
            )
        )
        softwareish = bool(
            re.search(
                r"software maintenance|application maintenance|system maintenance|"
                r"sdlc|development lifecycle|corrective|adaptive|perfective|"
                r"legacy system|bug fix|devops|release",
                blob,
            )
        )
        if facility and not softwareish:
            return "facility/asset maintenance not software"

    if topic == "prioritization":
        personal = bool(
            re.search(
                r"your tasks|to-?do list|daily routine|productivity hack|"
                r"eisenhower matrix|time management|get things done",
                blob,
            )
        )
        reqs = bool(
            re.search(
                r"requirements|backlog|moscow|product owner|sprint|user stor|"
                r"feature priorit|agile priorit|roadmap priorit",
                blob,
            )
        )
        if personal and not reqs:
            return "personal productivity not requirements prioritization"

    if topic == "networks":
        if re.search(
            r"networking event|linkedin networking|make friends|social network(?:ing)?|"
            r"career networking|business cards",
            blob,
        ) and not re.search(r"computer network|lan\b|wan\b|tcp|ip address|ict|router|packet", blob):
            return "social networking not computer networks"

    if topic == "people":
        if re.search(
            r"people skills|soft skills|charisma|how to talk to anyone|body language",
            blob,
        ) and not re.search(
            r"information system|components of|stakeholders|users?|end[- ]user|mis\b|ict",
            blob,
        ):
            return "soft skills not IS people component"

    if topic == "analysis":
        if re.search(r"technical analysis|stock chart|forex|crypto trading|candlestick", blob):
            return "market analysis not systems analysis"
        if re.search(r"preventative maintenance|maximo", blob):
            return "unrelated maintenance for analysis"

    if topic == "observation":
        if re.search(r"\bbird\b|wildlife|astronomy|telescope|nature documentary", blob):
            return "nature observation not requirements elicitation"

    if topic == "monitoring":
        if re.search(
            r"baby monitor|glucose|blood pressure|heart rate monitor|fitness tracker",
            blob,
        ) and not re.search(r"apm\b|observability|prometheus|grafana|ops|sre|uptime|server", blob):
            return "health/device monitoring not ops"

    if topic == "stakeholders":
        if re.search(r"shareholder value|stockholder meeting|equity investor", blob) and not re.search(
            r"project stakeholder|requirements|raci|sponsor|product owner",
            blob,
        ):
            return "shareholders not project stakeholders"

    if topic == "abstraction":
        if re.search(r"abstract art|art abstraction|painting", blob):
            return "art abstraction not CS abstraction"

    if topic == "encryption":
        if re.search(
            r"how to encrypt (a )?folder|bitlocker tutorial|encrypt files windows|"
            r"password protect zip",
            blob,
        ) and not re.search(r"public key|symmetric|aes|rsa|cryptography|cia triad|tls|https", blob):
            return "file-encrypt how-to not crypto concepts"

    if topic == "forecasting":
        if re.search(r"weather forecast|horoscope|sports betting", blob):
            return "non-analytics forecasting"

    if topic == "processes":
        if re.search(r"transaction processing|\btps\b", blob) and not re.search(
            r"business process|bpm\b|process mapping|workflow",
            blob,
        ):
            return "TPS not business process"

    if topic == "scenario analysis":
        if re.search(r"business context", blob) and not re.search(
            r"scenario|best case|worst case|sensitivity",
            blob,
        ):
            return "business context not scenario analysis"

    if topic == "investment planning":
        if not re.search(
            r"capital budget|investment|npv|irr|payback|capex|portfolio",
            blob,
        ):
            return "missing investment/capital budgeting context"

    if topic == "code reviews":
        if re.search(r"ai coding system|reviews its own code", blob) and not re.search(
            r"code review best|pull request|peer review",
            blob,
        ):
            return "AI self-review not team code review"

    if topic in {"presentation and reflection", "presentation"}:
        if re.search(r"ted talk|public speaking tips|perfect presentation|conference talk tips", blob) and not re.search(
            r"reflect|retrospective|lesson learned|project review|systems|information",
            blob,
        ):
            # Fraco para SI: fala pública genérica sem ponte de reflexão/projeto
            if "advanced" in ctx or "presentation" in topic:
                return "generic public speaking not SI reflection"

    # Palavra do título bate, domínio errado (física, biologia, outro produto).
    traps = (
        ("open systems", r"gcse physics|conservation of energy|thermodynamic", "physics open system"),
        ("closed systems", r"circulatory|thermodynamic|closed system physics|gcse physics", "biology/physics closed system"),
        ("systems", r"life cycle assessment|\blca\b|functional unit|goals and scope", "LCA not information system"),
        ("service contracts", r"\bplc\b|traffic light|traffic signal", "PLC contract not API contract"),
        ("generative ai", r"bellman|reinforcement learning|policy iteration", "RL not generative AI"),
        ("implementation", r"google keep|organization system for school", "personal organization not SDLC implementation"),
        ("identity integration", r"confidentiality, integrity|cia triad", "CIA triad not identity integration"),
        ("software services", r"\bsoc 1\b|\bsoc 2\b|soc 3|service organizations", "SOC audit not SaaS"),
        ("vendor management", r"nist.?s risk|ai risk management framework", "AI risk not vendor management"),
        ("storage systems", r"battery energy|bess\b|energy storage", "battery storage not computer storage"),
        ("network models", r"sdlc|waterfall|rup model|iterative", "SDLC model not network model"),
        ("service strategy", r"marketing|sales strategy", "marketing strategy not ITIL service strategy"),
        ("service operation", r"service transition", "service transition not service operation"),
        ("blockchain applications", r"building blocks|system analysis", "IS building blocks not blockchain"),
        ("quantum information systems", r"types of information systems", "IS types not quantum"),
        ("cybersecurity", r"cis vs mis|computer information systems \(cis\)", "degree comparison not cybersecurity"),
        ("validation", r"python while|input validation", "form input loop not requirements validation"),
        ("version control", r"internal controls framework", "internal control not git"),
        ("data types", r"metadata", "metadata not data types"),
        ("data warehouses", r"data lakes", "data lake not data warehouse"),
        ("indexes", r"vector database|embeddings", "vector index not database index"),
        ("workflow analysis", r"agentic ai|multi-agent", "agent workflow not business workflow"),
        ("business process management", r"risk management", "risk management not BPM"),
        ("regulatory requirements", r"bcba|aba exam|behavior analyst", "ABA exam not IS regulation"),
        ("content management systems", r"mis and digital firms|management information systems", "MIS overview not CMS"),
        ("platform services", r"e-commerce platform|checkout flow", "ecommerce design not PaaS"),
        ("hybrid architecture", r"local ai|hybrid computer", "local AI PC not hybrid architecture"),
        ("information architecture", r"linguistic information", "linguistic IS not UX information architecture"),
        ("prototyping", r"claude ai|prototype business ideas", "AI idea prototype not UX prototyping"),
        ("architecture views", r"hadoop|map reduce", "Hadoop not architecture views"),
        ("state diagrams", r"data flow diagram", "DFD not state diagram"),
        ("sequence diagrams", r"use case diagram", "use case not sequence diagram"),
        ("context diagrams", r"use case diagram", "use case not context diagram"),
        ("use case modeling", r"user interface design", "UI design not use case"),
        ("interface models", r"what is user interface|what is ui", "UI overview not interface contract"),
        ("event streams", r"event emitter|node\.js", "Node emitter not event stream"),
        ("availability objectives", r"meaning need purpose|management information system", "MIS intro not availability objective"),
        ("service-level objectives", r"service-level agreement \(sla\)|what is a service-level agreement", "SLA not SLO"),
        ("policy management", r"enhanced decision making", "MIS decision not policy"),
        ("portfolio management", r"worth it|mis major", "MIS career not portfolio"),
        ("innovation management", r"what is management information system", "MIS not innovation"),
        ("benefits realization", r"healthcare information systems", "healthcare IS not benefits realization"),
        ("responsible technology", r"network architect", "career video not responsible technology"),
        ("professional conduct", r"ai in business applications", "AI applications not professional conduct"),
        ("impact assessment", r"management information system", "MIS lecture not impact assessment"),
        ("evidence-based practice", r"data lifecycle", "data lifecycle not evidence-based practice"),
        ("problem framing", r"optimization problems in calculus|calculus", "calculus not problem framing"),
        ("business analysis", r"value chain", "value chain not business analysis"),
        ("data analytics", r"sql constraints", "SQL constraints not data analytics"),
        ("cutover strategies", r"introduction to information systems", "IS intro not cutover"),
        ("operational documentation", r"\brag\b|retrieval", "RAG not runbook documentation"),
        ("service desk", r"dikw pyramid", "DIKW not service desk"),
        ("solution configuration", r"sd-wan", "SD-WAN template not solution configuration"),
        ("deployment planning", r"cloud deployment models|public cloud, private cloud", "cloud model not deployment plan"),
        ("shared data services", r"ssrs|shared data sources|data as a service|\bdaas\b", "DaaS marketing not shared master data"),
        ("change management", r"itil|organizational change|prosci", "ITIL or org change not requirements change"),
        ("reporting", r"financial reporting and management reporting|financial statements", "financial reporting not BI management report"),
        ("performance monitoring", r"application performance|\bapm\b|latency of api", "APM not business performance monitoring"),
        ("assurance", r"quality assurance|quality control|pmp training", "QA/PMP not independent assurance"),
        ("trabalho", r"information technology in business communication", "IT communication not sociology of work"),
    )
    for trap_topic, pattern, reason in traps:
        if topic == trap_topic and re.search(pattern, blob):
            return reason

    if _is_grok_context(topic_title, context_id):
        has_grok_anchor = bool(GROK_ANCHOR_RE.search(blob))
        if re.search(r"\bpentest\b|\bpenetration test\b|\bsociotechnical systems\b", blob):
            if not has_grok_anchor:
                return "grok off-topic"
        if topic in {"introduction", "setting up", "first task", "requirements prompt"}:
            # Vídeo claramente de outro domínio e sem âncora de agent/prompt
            if not has_grok_anchor and re.search(
                r"\bpentest\b|\bsociotechnical\b|\bboundaries song\b|\bfor kids\b",
                blob,
            ):
                return "grok off-topic"

    short = len(re.findall(r"[A-Za-z0-9]+", topic_title or "")) <= 2
    if short and topic in {"data", "information", "knowledge", "boundaries", "systems", "processes", "feedback"}:
        has_domain = any(h.strip() in blob for h in DOMAIN_HINTS) or bool(
            re.search(
                r"information system|dikw|data vs|data to wisdom|management information|"
                r"systems theory|systems thinking|causal loop|feedback loop|system[s]? boundary|"
                r"system[s]? environment|decision|software component|computer system|"
                r"components of (ict|information)|management reporting",
                blob,
            )
        )
        if not has_domain and title_hits(topic_title, video.get("title") or "") <= 1:
            # Uma palavra genérica no título não basta sem âncora de domínio
            return "generic title without domain anchor"

    return None


def score_candidate(
    video: dict,
    topic_title: str,
    context_id: str,
    extra_terms: list[str] | None = None,
    section_keywords: list[str] | None = None,
) -> float:
    blob = video_blob(video)
    vt = (video.get("title") or "").lower()
    if is_junk_video(video):
        return -50.0
    reason = off_topic_reason(topic_title, video, context_id)
    if reason:
        return -40.0

    score = 0.0
    hits = title_hits(topic_title, video.get("title") or "")
    score += 4.0 * hits
    grok_ctx = _is_grok_context(topic_title, context_id)
    grok_anchor = bool(GROK_ANCHOR_RE.search(blob)) if grok_ctx else False
    if hits == 0:
        # Grok: título da aula é genérico; âncora de agent/prompt vale no lugar do hit literal
        if grok_ctx and grok_anchor:
            score += 6.0
        else:
            score -= 5.0
    elif grok_ctx and grok_anchor:
        score += 2.0

    # Termos extras ajudam, mas não salvam vídeo off-topic (já rejeitado acima).
    # Evita que "binary" da Wikipedia Digital data empurre aula de SI para conversão de base.
    safe_extras = []
    for et in extra_terms or []:
        el = (et or "").lower().strip()
        if not el:
            continue
        if el in {"binary", "bit", "bits", "digits", "string"} and _topic_key(topic_title) in {
            "data",
            "information",
            "knowledge",
        }:
            continue
        safe_extras.append(el)
    for et in safe_extras:
        if et in blob:
            score += 1.8
    for kw in section_keywords or []:
        if kw and kw.lower() in blob:
            score += 2.0
    if context_id and context_id.replace("-", " ") in blob:
        score += 1.0
    domain_hits = sum(1 for hint in DOMAIN_HINTS if hint.strip() and hint in blob)
    if domain_hits:
        score += 2.5 + min(2.0, 0.8 * (domain_hits - 1))
    if grok_ctx:
        grok_hits = sum(1 for hint in GROK_DOMAIN_HINTS if hint in blob)
        if grok_hits:
            score += 2.0 + min(2.0, 0.7 * (grok_hits - 1))

    # Descrição/tags: bônus leve quando o tema aparece fora do título
    desc = (video.get("description") or "").lower()
    tags = " ".join(str(t) for t in (video.get("tags") or [])).lower()
    topic_words = {
        w
        for w in re.findall(r"[a-z0-9]{3,}", (topic_title or "").lower())
        if w not in STOP
    }
    meta_hits = sum(1 for w in topic_words if w in desc or w in tags)
    score += min(2.4, 0.8 * meta_hits)

    minutes = duration_minutes(video)
    if 3 <= minutes <= 25:
        score += 2.0
    elif 26 <= minutes <= 45:
        score -= 1.0
    elif minutes > 45:
        score -= 6.0
    if any(x in vt for x in ("full course", "9 hour", "hours", "complete course", "bootcamp")):
        score -= 6.0
    return score


def is_weak_video(
    topic_title: str,
    video: dict | None,
    extra_terms: list[str] | None = None,
    context_id: str = "",
) -> bool:
    if not video or not video.get("videoId"):
        return True
    if is_junk_video(video):
        return True
    if is_long_course(video):
        return True
    if off_topic_reason(topic_title, video, context_id):
        return True
    hits = title_hits(topic_title, video.get("title") or "")
    sc = score_candidate(video, topic_title, context_id, extra_terms)
    blob = video_blob(video)
    # CIA triad cobre C/I/A
    vt = (video.get("title") or "").lower()
    if "cia triad" in vt or "cia triangle" in vt:
        if (topic_title or "").lower() in (
            "integrity",
            "availability",
            "confidentiality",
        ):
            return False
    # Investment Planning em SI = capital budgeting, mesmo sem as palavras no título
    if _topic_key(topic_title) == "investment planning" and re.search(
        r"capital budget|npv|irr|payback|investment appraisal",
        blob,
    ):
        return False
    # Grok Bridge: título da aula é genérico; o vídeo certo fala de agent/prompt/teste
    # (prompts/agents no plural contam — v4 falhava em "AI Prompts")
    if _is_grok_context(topic_title, context_id) and GROK_ANCHOR_RE.search(blob):
        return False
    # Humanas (PT): não exige âncora EN de SI; hit no título + não-lixo basta.
    # Aceita sinônimos comuns (Privacidade↔LGPD/GDPR, Cultura↔sociologia…).
    if _is_humanas_context(context_id):
        pt_ok = bool(
            re.search(
                r"\blgpd\b|\bgdpr\b|\bprivacidade\b|\bdados pessoais\b|"
                r"\bcidadania\b|\bdemocracia\b|\bdignidade\b|\binclus\w*\b|"
                r"\bcultura\b|\bsociologia\b|\banthropolog|\balteridade\b|"
                r"\bdiversidade\b|\bdireitos?\b|\bconstitui",
                blob,
            )
        )
        if hits >= 1 and sc >= 2.0:
            return False
        if hits >= 1:
            return False
        if pt_ok and sc > -40:
            return False
        return sc < 0
    # Só títulos genéricos de SI pedem âncora extra (Data, Systems…).
    # “Metadata” / “Normalization” são específicos mesmo com 1 palavra.
    # Só conceitos ambíguos de uma palavra em Foundations/componentes.
    generic_short = _topic_key(topic_title) in {
        "data",
        "information",
        "knowledge",
        "systems",
        "processes",
        "feedback",
        "boundaries",
        "software",
        "hardware",
        "networks",
        "people",
        "procedures",
        "governance",
    }
    has_domain = any(h.strip() in blob for h in DOMAIN_HINTS)
    if generic_short:
        # A palavra do tema no título do vídeo já é um bom sinal (ex.: …People & Procedures)
        if hits >= 1 and sc >= 7.0:
            return False
        if has_domain and hits >= 1 and sc >= 6.0:
            return False
        if has_domain and sc >= 8.0:
            return False
        return hits == 0 or sc < max(MIN_ACCEPT_SCORE, 10.0)
    # Títulos específicos: hit + score (v6: off_topic pega desvio; score não pode ser demais)
    if hits >= 1 and sc >= 6.0:
        return False
    if hits >= 1 and sc >= 5.0 and has_domain:
        return False
    if hits >= 2 and sc >= 5.0:
        return False
    return hits == 0 or sc < MIN_ACCEPT_SCORE


def build_queries(topic_title: str, context_id: str, extra_terms: list[str] | None = None) -> list[str]:
    ctx = (context_id or "").replace("-", " ").strip()
    topic = _topic_key(topic_title)
    # Para Data/Information em SI, não usar binary/string como query principal
    filtered = []
    for et in extra_terms or []:
        el = (et or "").lower().strip()
        if topic in {"data", "information", "knowledge"} and el in {
            "binary",
            "string",
            "digits",
            "bit",
            "bits",
        }:
            continue
        if el:
            filtered.append(et)
    terms = " ".join(filtered[:3])
    short = len(re.findall(r"[A-Za-z0-9]+", topic_title or "")) <= 2
    qs = [
        f"{topic_title} {ctx} concepts and examples".strip(),
        f"how {topic_title} is used {terms}".strip(),
        f"{topic_title} {ctx} case".strip(),
    ]
    if topic == "data":
        qs = [
            "DIKW pyramid data information knowledge concepts and examples",
            "data vs information in information systems beginners",
            "what is data in MIS concepts and examples",
            "data information knowledge wisdom pyramid",
        ]
    elif topic == "information":
        qs = [
            "data vs information information systems concepts and examples",
            "DIKW pyramid information concepts and examples",
            "what is information in MIS beginners",
        ]
    elif topic == "boundaries":
        qs = [
            "system boundary in information systems concepts and examples",
            "systems boundary and environment concepts and cases",
            "system context and system boundary requirements",
        ]
    elif topic == "spatial computing":
        qs = [
            "spatial computing AR VR concepts and examples",
            "what is spatial computing vs AR VR",
            "spatial computing information systems",
        ]
    elif topic == "hardware":
        qs = [
            "computer hardware vs software concepts and examples",
            "what is computer hardware CPU RAM concepts and examples",
            "hardware components of information systems",
        ]
    elif topic == "software":
        qs = [
            "what is software component of information systems",
            "hardware vs software concepts and examples",
            "software in computer information systems",
        ]
    elif topic == "knowledge":
        qs = [
            "DIKW pyramid knowledge concepts and examples",
            "data information knowledge wisdom pyramid",
            "knowledge in information systems DIKW",
        ]
    elif topic == "systems":
        qs = [
            "types of information systems TPS MIS DSS concepts and examples",
            "what is a system in information systems",
            "systems thinking information systems beginners",
        ]
    elif topic == "processes":
        qs = [
            "business process in information systems concepts and examples",
            "what is a process in MIS beginners",
            "business processes information systems concepts and cases",
        ]
    elif topic == "feedback":
        qs = [
            "understanding feedback loops systems thinking concepts and examples",
            "feedback loop systems thinking beginners",
            "closed loop feedback in information systems",
        ]
    elif topic == "people":
        qs = [
            "people component of information systems concepts and examples",
            "components of information systems people data hardware",
            "role of people in information systems",
        ]
    elif topic == "networks":
        qs = [
            "networks component of information systems concepts and examples",
            "components of ICT hardware software data networks people",
            "computer networks in information systems beginners",
        ]
    elif topic == "procedures":
        qs = [
            "procedures component of information systems",
            "standard operating procedures in information systems",
            "people procedures data hardware software IS",
        ]
    elif topic == "governance":
        qs = [
            "IT governance concepts and examples",
            "information systems governance overview",
            "IT governance COBIT basics short",
        ]
    elif topic == "maintenance":
        qs = [
            "software maintenance in SDLC concepts and examples",
            "types of software maintenance corrective adaptive perfective",
            "application maintenance development lifecycle",
        ]
    elif topic == "prioritization":
        qs = [
            "requirements prioritization MoSCoW technique concepts and examples",
            "prioritize product backlog agile requirements",
            "MoSCoW prioritization requirements engineering",
        ]
    elif topic == "analysis":
        qs = [
            "what is systems analysis in information systems",
            "systems analysis SDLC concepts and examples",
            "system analysis concepts importance steps",
        ]
    elif topic == "observation":
        qs = [
            "observation technique requirements elicitation",
            "observation and conversation gather requirements",
            "requirements elicitation observation technique",
        ]
    elif topic == "monitoring":
        qs = [
            "application monitoring vs observability concepts and examples",
            "IT operations monitoring beginners",
            "observability monitoring APM difference",
        ]
    elif _is_grok_context(topic_title, context_id) or "grok" in (context_id or "").lower():
        if topic == "introduction":
            qs = [
                "what is an AI coding agent concepts and examples",
                "AI coding agents overview IBM",
                "coding agent vs chatbot concepts and examples",
            ]
        elif topic == "setting up":
            qs = [
                "getting started with Grok Build desktop workspace",
                "open a codebase and start a coding agent chat",
                "Grok Build agents window first chat",
            ]
        elif topic == "first task":
            qs = [
                "how to write better AI prompts for software developers",
                "first task with coding agent prompt engineering",
                "AI prompts for developers beginners",
            ]
        elif topic == "requirements prompt":
            qs = [
                "prompt engineering for developers Google",
                "structured prompts requirements acceptance criteria",
                "prompt engineering software requirements",
            ]
        else:
            qs = [
                "test driven development red green refactor beginners",
                "TDD feedback loop concepts and examples",
                "test feedback iterate with coding agent",
            ]
    elif short:
        qs.insert(
            0,
            f"{topic_title} in information systems {terms} concepts and examples".strip(),
        )
        qs.append(f"{topic_title} management information systems concepts and cases")
    return qs


def pick_best_video(
    topic_title: str,
    context_id: str,
    bank_by_id: dict[str, dict],
    used: set[str],
    *,
    extra_terms: list[str] | None = None,
    section_keywords: list[str] | None = None,
    allow_yt: bool = True,
    search_fn: Callable | None = None,
) -> list[dict]:
    """
    Escolhe 1 vídeo. Mutates bank_by_id com novos achados yt-dlp.
    Retorna lista de 0–1 dicts no formato da aula.
    """
    search = search_fn or search_with_cache
    candidates: list[tuple[float, dict, str]] = []
    for v in bank_by_id.values():
        vid = v.get("videoId") or ""
        if not vid or vid in used:
            continue
        if off_topic_reason(topic_title, v, context_id) or is_long_course(v):
            continue
        sc = score_candidate(v, topic_title, context_id, extra_terms, section_keywords)
        if sc < 1.0:
            continue
        candidates.append((sc, v, "bank"))
    candidates.sort(key=lambda x: -x[0])

    best_sc = candidates[0][0] if candidates else -99.0
    best = candidates[0][1] if candidates else None
    source = candidates[0][2] if candidates else ""
    best_hits = title_hits(topic_title, (best or {}).get("title") or "") if best else 0

    need_search = allow_yt and (
        best is None
        or best_sc < MIN_ACCEPT_SCORE
        or best_hits == 0
        or is_junk_video(best or {})
        or bool(off_topic_reason(topic_title, best or {}, context_id))
    )

    if need_search:
        for q in build_queries(topic_title, context_id, extra_terms):
            try:
                results = search(q, n=10)
            except Exception:
                results = []
            for r in results:
                vid = r.get("videoId")
                if not vid or vid in used:
                    continue
                yt_tags = r.get("tags") if isinstance(r.get("tags"), list) else []
                entry = {
                    "videoId": vid,
                    "title": r.get("title"),
                    "channel": r.get("channel"),
                    "duration": r.get("duration") or "~10m",
                    "durationSec": r.get("durationSec"),
                    "url": r.get("url") or f"https://www.youtube.com/watch?v={vid}",
                    "description": r.get("description") or "",
                    # Tags reais do YouTube; contexto da aula fica em why/section_keywords
                    "tags": [str(t) for t in yt_tags[:12]]
                    or ([context_id] + list((extra_terms or [])[:4])),
                }
                if (
                    off_topic_reason(topic_title, entry, context_id)
                    or is_junk_video(entry)
                    or is_long_course(entry)
                ):
                    continue
                if vid not in bank_by_id:
                    bank_by_id[vid] = entry
                hits = title_hits(topic_title, entry.get("title") or "")
                entry_blob = video_blob(entry)
                has_anchor = any(h in entry_blob for h in DOMAIN_HINTS) or (
                    _is_grok_context(topic_title, context_id) and bool(GROK_ANCHOR_RE.search(entry_blob))
                )
                # Para títulos genéricos, permite hit 0 se a query já amarra DIKW/SI/Grok
                if hits == 0 and not has_anchor:
                    continue
                sc = score_candidate(entry, topic_title, context_id, extra_terms, section_keywords)
                sc += 2.0 * max(hits, 1 if has_anchor else 0)
                if sc > best_sc or hits > best_hits:
                    best_sc, best, source, best_hits = sc, entry, "yt-dlp", max(hits, best_hits)
            time.sleep(0.06)
            if best and not off_topic_reason(topic_title, best, context_id) and best_sc >= MIN_ACCEPT_SCORE:
                best_blob = video_blob(best)
                if best_hits >= 1 or any(h in best_blob for h in DOMAIN_HINTS) or (
                    _is_grok_context(topic_title, context_id) and GROK_ANCHOR_RE.search(best_blob)
                ):
                    break

    if not best or best_sc < 1.0:
        return []
    if off_topic_reason(topic_title, best, context_id) or is_junk_video(best):
        return []
    if title_hits(topic_title, best.get("title") or "") == 0 and best_sc < 14:
        best_blob = video_blob(best)
        if not any(h in best_blob for h in DOMAIN_HINTS) and not (
            _is_grok_context(topic_title, context_id) and GROK_ANCHOR_RE.search(best_blob)
        ):
            return []

    vid = best["videoId"]
    used.add(vid)
    return [
        {
            "videoId": vid,
            "title": best.get("title"),
            "channel": best.get("channel"),
            "duration": best.get("duration"),
            "durationSec": best.get("durationSec"),
            "url": best.get("url") or f"https://www.youtube.com/watch?v={vid}",
            "why": f"{source} · “{topic_title}” (score {best_sc:.1f})",
        }
    ]
