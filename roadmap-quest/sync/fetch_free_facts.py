#!/usr/bin/env python3
"""
Busca fatos grátis (Wikipedia EN) por aula SI — sem roadmap.sh AI Tutor.

Cache: data/free-facts-cache.json
Uso:
  python sync/fetch_free_facts.py
  python sync/fetch_free_facts.py --force
  python sync/fetch_free_facts.py --limit 20
"""
from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "data" / "roadmaps" / "information-systems-m21g9.json"
CACHE = ROOT / "data" / "free-facts-cache.json"
UA = "StudyQuest/1.0 (local study app; free enrichment; contact: local)"

# Títulos curtos/ambíguos → página Wikipedia boa
ALIASES: dict[str, str] = {
    "Data": "DIKW pyramid",
    "Information": "Information",
    "Knowledge": "Knowledge",
    "Systems": "System",
    "Processes": "Business process",
    "Feedback": "Feedback",
    "Boundaries": "Systems theory",
    "Open Systems": "Open system (systems theory)",
    "Closed Systems": "Systems theory",
    "Sociotechnical Systems": "Sociotechnical system",
    "Transaction Processing Systems": "Transaction processing system",
    "Management Information Systems": "Management information system",
    "Decision Support Systems": "Decision support system",
    "Enterprise Systems": "Enterprise system",
    "Hardware": "Computer hardware",
    "Software": "Software",
    "Networks": "Computer network",
    "People": "Information system",
    "Procedures": "Procedure (business)",
    "Governance": "Corporate governance of information technology",
    "Organizational Structures": "Organizational structure",
    "Business Functions": "Functional organization",
    "Business Processes": "Business process",
    "Value Chains": "Value chain",
    "Stakeholders": "Stakeholder (corporate)",
    "Organizational Culture": "Organizational culture",
    "Competitive Strategy": "Competitive advantage",
    "Process Mapping": "Business process mapping",
    "Workflow Analysis": "Workflow",
    "Process Modeling": "Business process modeling",
    "Bottleneck Analysis": "Bottleneck (production)",
    "Performance Measures": "Performance indicator",
    "Process Improvement": "Business process improvement",
    "Business Process Management": "Business process management",
    "Stakeholder Interviews": "Requirements elicitation",
    "Workshops": "Requirements elicitation",
    "Surveys": "Survey (human research)",
    "Observation": "Requirements elicitation",
    "Document Analysis": "Document analysis",
    "User Stories": "User story",
    "Requirements Traceability": "Requirements traceability",
    "Data Types": "Data type",
    "Data Models": "Data model",
    "Metadata": "Metadata",
    "Data Quality": "Data quality",
    "Data Lifecycle": "Information lifecycle management",
    "Data Ownership": "Data steward",
    "Master Data": "Master data",
    "Relational Databases": "Relational database",
    "Tables and Relationships": "Relational model",
    "Keys and Constraints": "Primary key",
    "Normalization": "Database normalization",
    "Transactions": "Database transaction",
    "Indexes": "Database index",
    "Query Languages": "Query language",
    "Operational Databases": "Online transaction processing",
    "Data Warehouses": "Data warehouse",
    "Data Lakes": "Data lake",
    "Data Integration": "Data integration",
    "Data Pipelines": "Pipeline (computing)",
    "Data Governance": "Data governance",
    "Data Catalogs": "Metadata",
    "Scope Definition": "Scope (project management)",
    "Feasibility Analysis": "Feasibility study",
    "Root Cause Analysis": "Root cause analysis",
    "Context Diagrams": "System context diagram",
    "Data Flow Diagrams": "Data-flow diagram",
    "Use Case Modeling": "Use case",
    "Gap Analysis": "Gap analysis",
    "Functional Requirements": "Functional requirement",
    "Nonfunctional Requirements": "Non-functional requirement",
    "Constraints": "Requirement",
    "Acceptance Criteria": "Acceptance testing",
    "Prioritization": "Priority",
    "Validation": "Verification and validation",
    "Change Management": "Change management",
    "Entity Relationship Diagrams": "Entity–relationship model",
    "Process Models": "Process modeling",
    "State Diagrams": "State diagram",
    "Sequence Diagrams": "Sequence diagram",
    "System Context Models": "System context diagram",
    "Interface Models": "Interface (computing)",
    "Architecture Views": "4+1 architectural view model",
    "Modularity": "Modularity",
    "Abstraction": "Abstraction (computer science)",
    "Cohesion": "Cohesion (computer science)",
    "Coupling": "Coupling (computer programming)",
    "Scalability": "Scalability",
    "Reliability": "Reliability engineering",
    "Maintainability": "Maintainability",
    "Client Server": "Client–server model",
    "Layered Architecture": "Multitier architecture",
    "Service-Oriented Architecture": "Service-oriented architecture",
    "Microservices": "Microservices",
    "Event-Driven Architecture": "Event-driven architecture",
    "Cloud-Native Architecture": "Cloud-native computing",
    "Hybrid Architecture": "Hybrid cloud",
    "User Research": "User research",
    "Personas": "Persona (user experience)",
    "Information Architecture": "Information architecture",
    "Interaction Design": "Interaction design",
    "Accessibility": "Web accessibility",
    "Prototyping": "Software prototyping",
    "Usability Testing": "Usability testing",
    "Planning": "Project planning",
    "Analysis": "Systems analysis",
    "Design": "Software design",
    "Implementation": "Software construction",
    "Testing": "Software testing",
    "Deployment": "Software deployment",
    "Maintenance": "Software maintenance",
    "Version Control": "Version control",
    "Code Reviews": "Code review",
    "Continuous Integration": "Continuous integration",
    "Continuous Delivery": "Continuous delivery",
    "Agile Methods": "Agile software development",
    "DevOps Practices": "DevOps",
    "Documentation": "Software documentation",
    "Application Programming Interfaces": "API",
    "Message Queues": "Message queue",
    "Event Streams": "Stream processing",
    "Data Exchange Formats": "Data exchange",
    "Identity Integration": "Single sign-on",
    "Service Contracts": "OpenAPI Specification",
    "Integration Testing": "Integration testing",
    "Operating Systems": "Operating system",
    "Servers": "Server (computing)",
    "Virtual Machines": "Virtual machine",
    "Containers": "OS-level virtualization",
    "Storage Systems": "Computer data storage",
    "Cloud Platforms": "Cloud computing",
    "Edge Computing": "Edge computing",
    "Network Models": "OSI model",
    "Routing": "Routing",
    "Switching": "Network switch",
    "Wireless Networks": "Wireless network",
    "Network Services": "Network service",
    "Network Monitoring": "Network monitoring",
    "Connectivity Planning": "Network planning and design",
    "Infrastructure Services": "Infrastructure as a service",
    "Platform Services": "Platform as a service",
    "Software Services": "Software as a service",
    "Cloud Deployment Models": "Cloud computing",
    "Resource Provisioning": "Provisioning",
    "Cost Management": "Cloud computing",
    "Service-Level Agreements": "Service-level agreement",
    "Confidentiality": "Confidentiality",
    "Integrity": "Data integrity",
    "Availability": "Availability",
    "Identity Management": "Identity and access management",
    "Access Control": "Access control",
    "Encryption": "Encryption",
    "Security Awareness": "Security awareness",
    "Threat Identification": "Threat (computer security)",
    "Vulnerability Assessment": "Vulnerability assessment",
    "Risk Analysis": "Risk assessment",
    "Risk Treatment": "Risk management",
    "Security Controls": "Security controls",
    "Incident Response": "Computer security incident management",
    "Business Continuity": "Business continuity",
    "Privacy Principles": "Information privacy",
    "Data Protection": "Information privacy",
    "Consent Management": "Informed consent",
    "Records Retention": "Records management",
    "Regulatory Requirements": "General Data Protection Regulation",
    "Audit Readiness": "Information technology audit",
    "Ethical Data Use": "Big data ethics",
    "Enterprise Resource Planning": "Enterprise resource planning",
    "Customer Relationship Management": "Customer relationship management",
    "Supply Chain Management": "Supply chain management",
    "Human Resource Systems": "Human resource management system",
    "Content Management Systems": "Content management system",
    "Collaboration Platforms": "Collaborative software",
    "Service Management Systems": "IT service management",
    "Business Architecture": "Business architecture",
    "Data Architecture": "Data architecture",
    "Application Architecture": "Applications architecture",
    "Technology Architecture": "Enterprise architecture",
    "Architecture Principles": "Enterprise architecture",
    "Capability Mapping": "Capability management in business",
    "Architecture Governance": "Corporate governance of information technology",
    "System Interoperability": "Interoperability",
    "Shared Data Services": "Master data management",
    "Enterprise Service Bus": "Enterprise service bus",
    "API Management": "API management",
    "Identity Federation": "Federated identity",
    "Legacy Integration": "Legacy system",
    "Integration Governance": "Enterprise application integration",
    "Reporting": "Business reporting",
    "Dashboards": "Dashboard (computing)",
    "Key Performance Indicators": "Performance indicator",
    "Data Visualization": "Data and information visualization",
    "OLAP": "Online analytical processing",
    "Self-Service Analytics": "Business intelligence",
    "Performance Monitoring": "Business performance management",
    "Decision Models": "Decision model",
    "Scenario Analysis": "Scenario planning",
    "Forecasting": "Forecasting",
    "Optimization": "Mathematical optimization",
    "Decision Trees": "Decision tree",
    "Expert Systems": "Expert system",
    "Decision Governance": "Responsibility assignment matrix",
    "Machine Learning": "Machine learning",
    "Natural Language Processing": "Natural language processing",
    "Generative AI": "Generative AI",
    "Predictive Analytics": "Predictive analytics",
    "Model Evaluation": "Cross-validation (statistics)",
    "Responsible AI": "Ethics of artificial intelligence",
    "AI Governance": "Ethics of artificial intelligence",
    "Project Scope": "Scope (project management)",
    "Work Breakdown Structures": "Work breakdown structure",
    "Scheduling": "Schedule (project management)",
    "Budgeting": "Project cost management",
    "Risk Management": "Risk management",
    "Stakeholder Management": "Stakeholder management",
    "Project Evaluation": "Benefits realisation management",
    "Scrum": "Scrum (software development)",
    "Kanban": "Kanban (development)",
    "Iteration Planning": "Sprint (software development)",
    "Backlog Management": "Product backlog",
    "Retrospectives": "Scrum (project management)",
    "Product Ownership": "Scrum (project management)",
    "Delivery Metrics": "Software metric",
    "Service Strategy": "ITIL",
    "Service Design": "ITIL",
    "Service Transition": "ITIL",
    "Service Operation": "ITIL",
    "Incident Management": "Incident management",
    "Problem Management": "Root-cause analysis",
    "Change Enablement": "Change management (ITSM)",
    "Solution Configuration": "Commercial off-the-shelf",
    "Data Migration": "Data migration",
    "User Acceptance Testing": "Acceptance testing",
    "Deployment Planning": "Software deployment",
    "Cutover Strategies": "Big bang adoption",
    "User Training": "Training",
    "Adoption Support": "Technology adoption life cycle",
    "Monitoring": "System monitor",
    "Capacity Planning": "Capacity management",
    "Backup and Recovery": "Backup",
    "Patch Management": "Patch (computing)",
    "Configuration Management": "Configuration management",
    "Service Desk": "Help desk",
    "Operational Documentation": "Runbook",
    "Availability Objectives": "High availability",
    "Resilience": "Resilience engineering",
    "Fault Tolerance": "Fault tolerance",
    "Disaster Recovery": "IT disaster recovery",
    "Observability": "Observability (software)",
    "Service-Level Objectives": "Service-level objective",
    "Post-Incident Reviews": "Postmortem documentation",
    "Decision Rights": "Responsibility assignment matrix",
    "Policy Management": "Policy",
    "Control Frameworks": "Internal control",
    "Performance Oversight": "Corporate governance of information technology",
    "Portfolio Management": "Project portfolio management",
    "Vendor Management": "Supplier relationship management",
    "Assurance": "Information assurance",
    "Strategic Alignment": "Business–IT alignment",
    "Digital Transformation": "Digital transformation",
    "Technology Roadmaps": "Technology roadmap",
    "Innovation Management": "Innovation management",
    "Investment Planning": "Capital budgeting",
    "Benefits Realization": "Benefits realisation management",
    "Change Leadership": "Change management",
    "Responsible Technology": "Technology ethics",
    "Algorithmic Fairness": "Fairness (machine learning)",
    "Digital Accessibility": "Web accessibility",
    "Environmental Impact": "Green computing",
    "Sustainable Procurement": "Sustainable procurement",
    "Workforce Impacts": "Technological unemployment",
    "Professional Conduct": "Professional ethics",
    "Research Design": "Research design",
    "Case Studies": "Case study",
    "Surveys and Experiments": "Experiment",
    "System Evaluation": "Evaluation",
    "Technology Adoption": "Technology acceptance model",
    "Impact Assessment": "Impact assessment",
    "Evidence-Based Practice": "Evidence-based practice",
    "Internet of Things": "Internet of things",
    "Digital Twins": "Digital twin",
    "Blockchain Applications": "Blockchain",
    "Autonomous Systems": "Autonomous robot",
    "Spatial Computing": "Spatial computing",
    "Quantum Information Systems": "Quantum information science",
    "Human-Centered AI": "Human-centered computing",
    "Problem Framing": "Problem solving",
    "Stakeholder Analysis": "Stakeholder analysis",
    "Solution Proposal": "Proposal (business)",
    "Prototype Development": "Software prototyping",
    "Evaluation Plan": "Program evaluation",
    "Implementation Roadmap": "Technology roadmap",
    "Presentation and Reflection": "Reflective practice",
}

# Mesmo título, conceito diferente conforme o bloco da SI.
TOPIC_ALIASES: dict[tuple[str, str], str] = {
    ("Data", "Core Concepts"): "DIKW pyramid",
    ("Data", "Information System Components"): "Data management",
}

# Extra free reads by section (official / open)
SECTION_READS: dict[str, list[dict]] = {
    "security-and-privacy": [
        {"title": "NIST Cybersecurity Framework", "url": "https://www.nist.gov/cyberframework"},
        {"title": "OWASP Top Ten", "url": "https://owasp.org/www-project-top-ten/"},
    ],
    "data-management": [
        {"title": "Wikipedia — Database", "url": "https://en.wikipedia.org/wiki/Database"},
    ],
    "infrastructure": [
        {"title": "Wikipedia — Cloud computing", "url": "https://en.wikipedia.org/wiki/Cloud_computing"},
    ],
    "project-and-service-management": [
        {"title": "Wikipedia — ITIL", "url": "https://en.wikipedia.org/wiki/ITIL"},
    ],
    "analytics-and-decision-support": [
        {"title": "Wikipedia — Business intelligence", "url": "https://en.wikipedia.org/wiki/Business_intelligence"},
    ],
}


def http_get_json(url: str, timeout: int = 25, retries: int = 4) -> dict | list | None:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < retries - 1:
                time.sleep(8 * (attempt + 1))
                continue
            return None
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            if attempt < retries - 1:
                time.sleep(2 * (attempt + 1))
                continue
            return None
    return None


_EXTRACT_STOP = {
    "see also",
    "references",
    "notes",
    "external links",
    "further reading",
    "ver também",
    "referências",
    "notas",
    "ligações externas",
    "bibliografia",
}


def clean_extract(text: str, limit: int = 1200) -> str:
    """Texto da fonte, sem marcador de seção, e fechado numa frase completa."""
    lines: list[str] = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        head = re.match(r"^(={2,})\s*(.*?)\s*\1\s*$", line)
        if head:
            if head.group(2).strip().lower() in _EXTRACT_STOP:
                break
            continue
        lines.append(line)
    cleaned = re.sub(r"\s+", " ", " ".join(lines)).strip()
    cleaned = cleaned.replace("…", " ")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) <= limit and re.search(r'[.!?]"?$', cleaned):
        return cleaned
    window = cleaned[:limit]
    ends = []
    for match in re.finditer(r'[.!?]["”]?(?=\s|$)', window):
        before = window[: match.start()]
        if re.search(r"(?:\b[A-Z]|\b(?:Mr|Mrs|Ms|Dr|Sr|Jr|Prof|etc|vs|Fig|No|art))$", before):
            continue
        ends.append(match.end())
    if ends:
        return window[: ends[-1]].strip()
    if len(cleaned) <= limit:
        return cleaned
    return window.rsplit(" ", 1)[0].strip()


def page_is_disambiguation(title: str, extract: str) -> bool:
    page = (title or "").strip().lower()
    if page.endswith("(disambiguation)"):
        return True
    head = (extract or "").strip().lower()[:120]
    return "may refer to:" in head or head.startswith("this disambiguation")


def _wiki_api(params: dict) -> dict | None:
    q = urllib.parse.urlencode(params)
    data = http_get_json(f"https://en.wikipedia.org/w/api.php?{q}")
    return data if isinstance(data, dict) else None


def section_extract(page_extract: str, fragment: str) -> str:
    """Texto da seção, sem a linha do título."""
    lines = (page_extract or "").splitlines()
    heads: list[tuple[int, int, str]] = []
    for i, line in enumerate(lines):
        m = re.match(r"^(={2,})\s*(.*?)\s*\1\s*$", line.strip())
        if m:
            heads.append((i, len(m.group(1)), m.group(2)))
    want = (fragment or "").replace("_", " ").strip().lower()
    if not want:
        return ""
    for idx, (i, level, name) in enumerate(heads):
        if name.strip().lower() != want:
            continue
        end = len(lines)
        for j, lvl, _name in heads[idx + 1 :]:
            if lvl <= level:
                end = j
                break
        return "\n".join(lines[i + 1 : end]).strip()
    return ""


def wiki_summary(title: str) -> dict | None:
    """MediaWiki extracts (mais estável que REST summary sob volume)."""
    requested = (title or "").strip()
    fragment = ""
    if "#" in requested:
        requested, fragment = requested.split("#", 1)
        fragment = fragment.replace("_", " ").strip()
    data = _wiki_api(
        {
            "action": "query",
            "titles": requested,
            "prop": "extracts|info",
            "inprop": "url",
            "exintro": 1,
            "explaintext": 1,
            "redirects": 1,
            "format": "json",
        }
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
        extract = (page.get("extract") or "").strip()
        page_title = page.get("title") or requested
        if not extract or len(extract) < 40:
            continue
        if page_is_disambiguation(str(page_title), extract):
            continue
        url = page.get("fullurl") or (
            "https://en.wikipedia.org/wiki/"
            + urllib.parse.quote(str(page.get("title") or requested).replace(" ", "_"), safe="")
        )
        if fragment:
            full = _wiki_api(
                {
                    "action": "query",
                    "titles": page_title,
                    "prop": "extracts",
                    "explaintext": 1,
                    "redirects": 1,
                    "format": "json",
                }
            )
            full_extract = ""
            if full:
                for full_page in ((full.get("query") or {}).get("pages") or {}).values():
                    full_extract = (full_page.get("extract") or "").strip()
                    break
            body = section_extract(full_extract, fragment)
            if body and len(body) >= 40:
                extract = body
                url = url.split("#", 1)[0] + "#" + urllib.parse.quote(fragment.replace(" ", "_"), safe="")
        return {
            "wikiTitle": page_title,
            "extract": clean_extract(extract),
            "url": url,
            "description": "",
            "fragment": fragment,
        }
    return None


def wiki_search(query: str) -> str | None:
    q = urllib.parse.urlencode(
        {
            "action": "opensearch",
            "search": query,
            "limit": 8,
            "namespace": 0,
            "format": "json",
        }
    )
    data = http_get_json(f"https://en.wikipedia.org/w/api.php?{q}")
    if not isinstance(data, list) or len(data) < 2:
        return None
    titles = data[1] or []
    for t in titles:
        if str(t).lower().endswith("(disambiguation)"):
            continue
        if wiki_title_related(query, t):
            return t
    return None


def key_terms(extract: str, title: str, limit: int = 8) -> list[str]:
    stop = {
        "the", "and", "for", "with", "from", "that", "this", "are", "was", "were",
        "which", "into", "than", "then", "also", "such", "their", "they", "have",
        "been", "being", "over", "under", "about", "between", "through", "other",
        "more", "most", "some", "any", "can", "may", "used", "use", "using",
        "system", "systems", "information", "data", "process", "processes",
        "each", "one", "only", "take", "takes", "taken", "often", "usually",
        "typically", "including", "include", "includes", "called", "known",
        "within", "without", "among", "across", "where", "when", "while",
        "both", "either", "neither", "because", "however", "therefore",
        "its", "not", "set", "according", "represented", "values", "focuses",
        "there", "these", "those", "them", "has", "had", "does", "will",
    }
    words = re.findall(r"[A-Za-z][A-Za-z0-9\-]{2,}", extract)
    scored: dict[str, int] = {}
    for w in words:
        wl = w.lower()
        if wl in stop or wl == title.lower():
            continue
        scored[wl] = scored.get(wl, 0) + (2 if w[0].isupper() else 1)
    # prefer multi-word technical phrases from title words
    ranked = sorted(scored.items(), key=lambda x: (-x[1], x[0]))
    out = [w for w, _ in ranked[:limit]]
    for tw in re.findall(r"[A-Za-z]{3,}", title):
        tl = tw.lower()
        if tl not in out and tl not in stop:
            out.insert(0, tl)
    # unique preserve order
    seen = set()
    uniq = []
    for t in out:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    return uniq[:limit]


def pt_hook(title: str, extract: str, description: str) -> str:
    """Âncora PT + 1 frase técnica (EN) curta — sem despejar o artigo inteiro."""
    first = re.split(r"(?<=[.!?])\s+", extract.strip(), maxsplit=1)[0].strip()
    first = re.sub(r"\s+", " ", first)
    if len(first) > 160:
        first = first[:157].rsplit(" ", 1)[0] + "…"
    return f"“{title}”: {first}"


_WIKI_STOP = {
    "the", "and", "of", "a", "an", "in", "to", "for", "on", "or", "with",
}


def _wiki_tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", (text or "").lower()) if t not in _WIKI_STOP}


def wiki_title_related(query: str, wiki_title: str) -> bool:
    """Rejeita páginas Wikipedia cujo título não compartilha termo com a aula."""
    q = _wiki_tokens(query)
    w = _wiki_tokens(wiki_title)
    if not q or not w:
        return True
    if q & w:
        return True
    compact = re.sub(r"[^a-z0-9]+", "", (wiki_title or "").lower())
    return any(len(tok) >= 5 and tok in compact for tok in q)


def si_alias(title: str, topic_title: str) -> str | None:
    return TOPIC_ALIASES.get((title, topic_title)) or ALIASES.get(title)


def fact_accepted(title: str, hit: dict | None, alias: str | None = None) -> bool:
    if not hit:
        return False
    resolved = hit.get("wikiTitle") or ""
    if page_is_disambiguation(resolved, hit.get("extract") or ""):
        return False
    fragment = hit.get("fragment") or ""
    if alias and (
        resolved.lower() == alias.lower()
        or wiki_title_related(alias, resolved)
        or wiki_title_related(title, resolved)
        or (fragment and wiki_title_related(alias, fragment))
    ):
        return True
    if fragment and wiki_title_related(title, fragment):
        return True
    return wiki_title_related(title, resolved)


def resolve_fact(title: str, topic_title: str, use_aliases: bool = True) -> dict | None:
    alias = si_alias(title, topic_title) if use_aliases else None
    candidates = []
    if alias:
        candidates.append(alias)
    candidates.append(title)
    candidates.append(f"{title} {topic_title}")
    candidates.append(f"{title} information systems")
    candidates.append(f"{title} computer science")

    tried = set()
    for cand in candidates:
        if cand in tried:
            continue
        tried.add(cand)
        trusted = alias if alias and cand == alias else None
        hit = wiki_summary(cand)
        if fact_accepted(title, hit, trusted):
            return hit
        found = wiki_search(cand)
        if found and found not in tried:
            tried.add(found)
            hit = wiki_summary(found)
            search_alias = alias if alias and wiki_title_related(alias, found) else trusted
            if fact_accepted(title, hit, search_alias):
                return hit
        time.sleep(0.15)
    return None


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
                        "topicTitle": topic.get("title") or topic["id"],
                    }
                )
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--retry-miss", action="store_true", help="Só reprocessa ok=False")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    tree = json.loads(TREE.read_text(encoding="utf-8"))
    leaves = iter_leaves(tree)
    if args.limit:
        leaves = leaves[: args.limit]

    cache = {"version": 2, "source": "wikipedia-en-mediawiki", "byId": {}}
    if CACHE.exists() and not args.force:
        try:
            cache = json.loads(CACHE.read_text(encoding="utf-8"))
            cache.setdefault("byId", {})
            cache["source"] = "wikipedia-en-mediawiki"
            cache["version"] = 2
        except Exception:
            pass

    ok = miss = skip = 0
    for i, leaf in enumerate(leaves, 1):
        nid = leaf["id"]
        prev = (cache.get("byId") or {}).get(nid)
        if args.retry_miss:
            if prev and prev.get("ok") and prev.get("extract"):
                skip += 1
                continue
        elif prev and prev.get("extract") and not args.force:
            skip += 1
            continue
        print(f"[{i}/{len(leaves)}] {leaf['title']} …", flush=True)
        hit = resolve_fact(leaf["title"], leaf["topicTitle"])
        if not hit:
            cache["byId"][nid] = {
                "title": leaf["title"],
                "sectionId": leaf["sectionId"],
                "ok": False,
            }
            miss += 1
            print("  MISS")
            time.sleep(0.45)
            continue
        terms = key_terms(hit["extract"], leaf["title"])
        cache["byId"][nid] = {
            "title": leaf["title"],
            "sectionId": leaf["sectionId"],
            "topicTitle": leaf["topicTitle"],
            "ok": True,
            "wikiTitle": hit["wikiTitle"],
            "description": hit.get("description") or "",
            "extract": hit["extract"],
            "url": hit["url"],
            "keyTerms": terms,
            "ptHook": pt_hook(leaf["title"], hit["extract"], hit.get("description") or ""),
            "sectionReads": SECTION_READS.get(leaf["sectionId"]) or [],
        }
        ok += 1
        print(f"  OK → {hit['wikiTitle']}")
        time.sleep(0.45)
        if i % 25 == 0:
            CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    total_ok = sum(1 for v in cache["byId"].values() if v.get("ok"))
    print(
        f"Wrote {CACHE} | fetched_ok={ok} miss={miss} skip={skip} "
        f"cache_ok={total_ok}/{len(cache['byId'])}"
    )


if __name__ == "__main__":
    main()
