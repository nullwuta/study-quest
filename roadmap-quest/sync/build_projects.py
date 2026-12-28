#!/usr/bin/env python3
"""Gera data/projects.json — 1 mini-projeto I/O por seção (SI + Grok). Gabarito oculto."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "projects.json"


def reviewed_bank() -> bool:
    if not OUT.exists() or "--force" in __import__("sys").argv:
        return False
    try:
        pack = json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:
        return False
    return bool(pack.get("reviewed"))


FACTS = ROOT / "data" / "free-facts-cache.json"

# Narrativa contínua: trabalho + vida (Bom Sabor / peer / gerente)
CTX = "Bom Sabor / seu ciclo de trabalho (conversa → proposta → build → feedback)"

# Termos técnicos (EN) → aliases PT que o aluno pode digitar nos campos token
TERM_ALIASES = {
    "metadata": ["metadata", "metadado", "metadados"],
    "integrity": ["integrity", "integridade"],
    "availability": ["availability", "disponibilidade"],
    "confidentiality": ["confidentiality", "confidencialidade"],
    "normalization": ["normalization", "normalizacao", "normalização"],
    "transaction": ["transaction", "transacao", "transação", "acid"],
    "encryption": ["encryption", "criptografia", "cifra"],
    "authentication": ["authentication", "autenticacao", "autenticação", "auth"],
    "authorization": ["authorization", "autorizacao", "autorização"],
    "latency": ["latency", "latencia", "latência"],
    "throughput": ["throughput", "vazao", "vazão"],
    "scalability": ["scalability", "escalabilidade"],
    "observability": ["observability", "observabilidade"],
    "retrospective": ["retrospective", "retrospectiva", "retro"],
    "backlog": ["backlog", "fila de trabalho"],
    "stakeholder": ["stakeholder", "interessado", "parte interessada"],
    "requirement": ["requirement", "requisito", "requisitos"],
    "prototype": ["prototype", "prototipo", "protótipo"],
    "forecast": ["forecast", "forecasting", "previsao", "previsão"],
    "optimization": ["optimization", "otimizacao", "otimização"],
    "resilience": ["resilience", "resiliencia", "resiliência"],
    "governance": ["governance", "governanca", "governança"],
    "etl": ["etl", "extract", "transform", "load"],
    "schema": ["schema", "esquema"],
    "index": ["index", "indice", "índice"],
    "api": ["api", "interface", "contrato"],
    "cache": ["cache", "caching"],
    "backup": ["backup", "copia", "cópia", "restore"],
    "monitoring": ["monitoring", "monitoramento", "monitorar"],
    "logging": ["logging", "log", "logs", "trilha"],
    "privacy": ["privacy", "privacidade", "lgpd", "gdpr"],
    "risk": ["risk", "risco", "riscos"],
}


def load_section_packs() -> dict[str, dict]:
    """Agrega keyTerms / ptHooks / wiki URLs por sectionId a partir do cache free-facts."""
    if not FACTS.exists():
        return {}
    by_id = json.loads(FACTS.read_text(encoding="utf-8")).get("byId") or {}
    packs: dict[str, dict] = {}
    for _nid, fact in by_id.items():
        if not isinstance(fact, dict) or not fact.get("ok"):
            continue
        sid = fact.get("sectionId") or ""
        if not sid:
            continue
        pack = packs.setdefault(
            sid,
            {"terms": {}, "hooks": [], "reads": [], "titles": []},
        )
        for t in fact.get("keyTerms") or []:
            tl = str(t).strip().lower()
            if len(tl) < 3:
                continue
            pack["terms"][tl] = pack["terms"].get(tl, 0) + 1
        hook = (fact.get("ptHook") or "").strip()
        if hook and hook not in pack["hooks"]:
            pack["hooks"].append(hook)
        url = (fact.get("url") or "").strip()
        title = (fact.get("wikiTitle") or fact.get("title") or "").strip()
        if url and title and not any(r["url"] == url for r in pack["reads"]):
            pack["reads"].append({"title": title, "url": url})
        if fact.get("title"):
            pack["titles"].append(str(fact["title"]))
    return packs


TOPICS = ROOT / "data" / "si-topics.json"
GENERIC_CONSTRAINT = "Se couber, use 1–2 termos das âncoras da seção (vocabulário atual)."


def _section_lessons(section_id: str) -> list[dict]:
    if not TOPICS.exists() or not section_id:
        return []
    nodes = json.loads(TOPICS.read_text(encoding="utf-8")).get("nodes") or {}
    return [node for node in nodes.values() if node.get("sectionId") == section_id]


def _clean_challenge_text(project: dict) -> None:
    scenario = project.get("scenario") or ""
    marker = "\n\nÂncoras da seção"
    if marker in scenario:
        project["scenario"] = scenario.split(marker, 1)[0].rstrip()
    constraints = [
        c for c in (project.get("constraints") or []) if c != GENERIC_CONSTRAINT
    ]
    project["constraints"] = constraints
    hints = [
        h
        for h in (project.get("hintsOnFail") or [])
        if not str(h).startswith("Âncora da seção:")
    ]
    project["hintsOnFail"] = hints[:6]


def enrich_projects_with_facts(projects: list[dict]) -> None:
    for p in projects:
        _clean_challenge_text(p)
        sid = p.get("afterSectionId") or ""
        lessons = _section_lessons(sid)
        titles = []
        reads = []
        seen_urls = set()
        for lesson in lessons:
            title = (lesson.get("title") or "").strip()
            if title and title not in titles:
                titles.append(title)
            for read in lesson.get("reads") or []:
                url = (read.get("url") or "").strip()
                if not url or url in seen_urls:
                    continue
                if "roadmap.sh" in url:
                    continue
                seen_urls.add(url)
                reads.append({"title": read.get("title") or url, "url": url})
                if len(reads) >= 4:
                    break
            if len(reads) >= 4 and len(titles) >= 10:
                break
        p["factAnchors"] = titles[:10]
        p["relatedReads"] = reads[:4]
        p["factSource"] = "aulas da seção" if titles else None

        # Amplia gabarito: só sinônimos EN/PT dos tokens já previstos (não cria atalho novo)
        answer = p.get("answer") or {}
        for _fid, rule in answer.items():
            if not isinstance(rule, dict) or "anyOf" not in rule:
                continue
            expanded_groups = []
            for group in rule["anyOf"]:
                expanded = list(group)
                for item in group:
                    il = str(item).strip().lower()
                    for key, aliases in TERM_ALIASES.items():
                        related = il == key or il in [a.lower() for a in aliases]
                        if not related and len(il) >= 4:
                            related = any(
                                il in a.lower() or a.lower() in il
                                for a in aliases
                                if len(a) >= 4
                            )
                        if related:
                            for a in aliases:
                                if a not in expanded:
                                    expanded.append(a)
                expanded_groups.append(expanded)
            rule["anyOf"] = expanded_groups


def tokens(label, hint, placeholder, fid):
    return {
        "id": fid,
        "label": label,
        "hint": hint,
        "type": "tokens",
        "placeholder": placeholder,
    }


def choice(label, hint, fid, options):
    return {
        "id": fid,
        "label": label,
        "hint": hint,
        "type": "choice",
        "options": options,
    }


def pairs(label, hint, fid, placeholder):
    return {
        "id": fid,
        "label": label,
        "hint": hint,
        "type": "pairs",
        "placeholder": placeholder,
    }


def anyof(*groups, min_groups=1):
    return {"anyOf": [list(g) for g in groups], "minGroups": min_groups}


def eq(v):
    return {"equals": v}


PROJECTS = [
    {
        "id": "proj-foundations",
        "afterSectionId": "foundations",
        "title": "Mapa do sistema no balcão",
        "eyebrow": "Mini-projeto · Foundations",
        "scenario": f"A lanchonete Bom Sabor anota pedidos em caderno. Erros, estoque que acaba e o dono sem saber o que vende na sexta. Contexto: {CTX}.",
        "goal": "Entregue o mapa do sistema (não o app). Entrada já está no cenário; saída = campos abaixo.",
        "constraints": [
            "Só vocabulário de Foundations.",
            "Não descreva stack/tecnologia.",
            "Listas em palavras-chave separadas por vírgula.",
        ],
        "inputNote": "ENTRADA: cenário do caderno (pedidos, erros, estoque, dúvida do dono).",
        "outputNote": "SAÍDA: preencha os campos. Gabarito oculto — o site só valida.",
        "fields": [
            tokens("Entradas", "O que chega de fora", "pedido, estoque, …", "inputs"),
            tokens("Processos", "Transformações internas", "anotar, preparar, …", "processes"),
            tokens("Saídas", "O que o sistema entrega", "lanche, recibo, …", "outputs"),
            tokens("Feedback", "Sinais que corrigem o próximo ciclo", "reclamação, …", "feedback"),
            choice(
                "Limite do sistema",
                "O que fica dentro vs fora",
                "boundary",
                [
                    {"value": "loja-cliente", "label": "Dentro: balcão+cozinha+caderno · Fora: cliente e fornecedor"},
                    {"value": "tudo", "label": "Dentro: a cidade inteira"},
                    {"value": "so-app", "label": "Dentro: só um app · Fora: pessoas"},
                ],
            ),
            tokens("Exemplo de DADO", "Bruto, sem contexto", "12", "data_ex"),
            tokens("Exemplo de INFORMAÇÃO", "Dado com contexto", "12 x-burgers na sexta", "info_ex"),
            tokens("Exemplo de CONHECIMENTO", "Muda uma decisão", "reforçar estoque na sexta", "knowledge_ex"),
        ],
        "answer": {
            "inputs": anyof(["pedido", "pedidos", "encomenda"], ["estoque", "insumo"], ["cardapio", "cardápio", "menu"], min_groups=2),
            "processes": anyof(["anotar", "registrar"], ["preparar", "cozinhar", "montar"], ["cobrar", "caixa", "pagamento"], min_groups=2),
            "outputs": anyof(["lanche", "pedido pronto", "comida"], ["recibo", "nota", "comprovante"], ["estoque"], min_groups=2),
            "feedback": anyof(["reclamacao", "reclamação", "erro"], ["faltou", "acabou", "ruptura"], ["venda", "vendas", "relatorio", "relatório"], min_groups=2),
            "boundary": eq("loja-cliente"),
            "data_ex": anyof(["12", "numero", "número", "quantidade"], min_groups=1),
            "info_ex": anyof(["sexta", "vendas", "x-burger", "contexto"], min_groups=1),
            "knowledge_ex": anyof(["reforcar", "reforçar", "comprar", "decidir", "acao", "ação"], min_groups=1),
        },
        "hintsOnFail": ["Revise entrada → processo → saída → feedback.", "Dado bruto ≠ informação ≠ conhecimento."],
    },
    {
        "id": "proj-grok",
        "afterSectionId": "grok-bridge",
        "title": "Brief do agent (sem código)",
        "eyebrow": "Mini-projeto · Grok Build",
        "scenario": "Gerente: “Melhora a tela de pedidos — está confusa.” Você vai usar o Grok Build. Não gere código ainda.",
        "goal": "Monte o brief estruturado. Entrada = pedido vago; saída = campos do brief.",
        "constraints": ["Sem código.", "Critérios verificáveis.", "Fora de escopo explícito."],
        "inputNote": "ENTRADA: pedido vago do gerente sobre a tela de pedidos.",
        "outputNote": "SAÍDA: brief preenchido. Gabarito oculto.",
        "fields": [
            tokens("Objetivo", "1 ideia do que deve mudar", "reduzir erro ao registrar", "objetivo"),
            tokens("Contexto", "Quem, onde, dor", "atendente, caderno, …", "contexto"),
            tokens("Restrições", "Limites", "simples, rápido, …", "restricoes"),
            tokens("Critérios de aceite", "Como saber que ficou bom", "salva em 30s, …", "aceite"),
            tokens("Fora de escopo", "O que NÃO fazer agora", "delivery, app cliente, …", "fora"),
            choice(
                "Primeiro passo com o agent",
                "Menor incremento",
                "proximo_passo",
                [
                    {"value": "mini", "label": "Incremento mínimo testável (ex.: listar campos do pedido)"},
                    {"value": "rewrite", "label": "Reescrever o sistema inteiro de uma vez"},
                    {"value": "ignore", "label": "Gerar código sem aceite"},
                ],
            ),
        ],
        "answer": {
            "objetivo": anyof(["pedido", "tela", "erro", "registrar", "atendente", "melhor"], min_groups=1),
            "contexto": anyof(["atendente", "balcao", "balcão"], ["caderno", "confus", "erro"], min_groups=2),
            "restricoes": anyof(["simples", "rapido", "rápido", "sem", "local", "web"], min_groups=1),
            "aceite": anyof(["segundo", "salvar", "erro", "teste", "campo", "valid"], min_groups=1),
            "fora": anyof(["delivery", "cliente", "pagamento online", "estoque avancado", "estoque avançado", "chatbot"], min_groups=1),
            "proximo_passo": eq("mini"),
        },
        "hintsOnFail": ["Brief = objetivo + contexto + restrições + aceite + fora.", "Sempre o menor passo testável."],
    },
    {
        "id": "proj-org",
        "afterSectionId": "organizational-context",
        "title": "Quem mexe no quê",
        "eyebrow": "Mini-projeto · Organizational Context",
        "scenario": "Bom Sabor cresceu: atendente, cozinha, caixa, fornecedor e o dono. Há atrito de prioridade (velocidade vs controle).",
        "goal": "Entregue stakeholders, processo crítico e medida de valor — sem organograma decorativo.",
        "constraints": ["Foque no processo de pedido.", "Uma métrica de negócio, não vaidade."],
        "inputNote": "ENTRADA: papéis e atrito velocidade vs controle.",
        "outputNote": "SAÍDA: campos. Gabarito oculto.",
        "fields": [
            tokens("Stakeholders", "Quem importa no pedido", "dono, atendente, …", "stakeholders"),
            tokens("Processo crítico", "Nome do fluxo que dói", "pedido balcão → cozinha → caixa", "processo"),
            tokens("Dor de negócio", "O que quebra valor", "erro, fila, …", "dor"),
            tokens("Métrica", "Como medir melhora", "tempo de pedido, …", "metrica"),
            choice(
                "Prioridade correta",
                "O que o dono deve priorizar agora",
                "prioridade",
                [
                    {"value": "erro-fila", "label": "Reduzir erro de pedido e tempo de fila"},
                    {"value": "likes", "label": "Aumentar likes no Instagram"},
                    {"value": "rewrite", "label": "Trocar todo o stack sem mapear processo"},
                ],
            ),
        ],
        "answer": {
            "stakeholders": anyof(["dono"], ["atendente", "balcao", "balcão"], ["cozinha"], ["caixa", "cliente", "fornecedor"], min_groups=3),
            "processo": anyof(["pedido", "balcao", "balcão", "cozinha", "caixa", "fluxo"], min_groups=1),
            "dor": anyof(["erro", "fila", "tempo", "estoque", "confus"], min_groups=1),
            "metrica": anyof(["tempo", "erro", "pedido", "fila", "venda", "satisf"], min_groups=1),
            "prioridade": eq("erro-fila"),
        },
        "hintsOnFail": ["Stakeholder ≠ só o dono.", "Métrica deve ligar a dor de negócio."],
    },
    {
        "id": "proj-data",
        "afterSectionId": "data-management",
        "title": "Do caderno ao modelo",
        "eyebrow": "Mini-projeto · Data Management",
        "scenario": "Três linhas do caderno:\n1) João — X-Burger — 18:02 — mesa 3 — R$22\n2) Maria — X-Burger + Refri — 18:10 — mesa 3 — R$30\n3) João — Batata — 19:40 — mesa 1 — R$12",
        "goal": "Proponha modelo relacional mínimo (entidades, chaves, itens). Sem SQL completo.",
        "constraints": ["Separe cliente/produto/pedido/itens.", "Pedido não guarda nome solto como chave."],
        "inputNote": "ENTRADA: as 3 linhas brutas.",
        "outputNote": "SAÍDA: modelo nos campos. Gabarito oculto.",
        "fields": [
            tokens("Entidades", "Tabelas", "cliente, produto, pedido, …", "entities"),
            pairs("Chaves", "entidade=chave", "keys", "cliente=cliente_id"),
            choice(
                "Pedido → cliente",
                "Como liga",
                "pedido_fk",
                [
                    {"value": "cliente_id", "label": "cliente_id (FK)"},
                    {"value": "nome_texto", "label": "nome em texto livre no pedido"},
                    {"value": "mesa_so", "label": "só número da mesa"},
                ],
            ),
            choice(
                "Itens do pedido",
                "X-Burger + Refri",
                "itens",
                [
                    {"value": "item", "label": "item_pedido (pedido_id + produto_id + qtd)"},
                    {"value": "coluna", "label": "Uma coluna texto “itens”"},
                    {"value": "duas", "label": "Dois pedidos separados sempre"},
                ],
            ),
            tokens("Risco de qualidade", "Se continuar no caderno", "duplicidade, …", "qualidade"),
        ],
        "answer": {
            "entities": anyof(["cliente"], ["produto", "cardapio", "cardápio"], ["pedido", "venda"], ["item", "item_pedido", "itens"], min_groups=3),
            "keys": {
                "pairGroups": [
                    {"keyAny": ["cliente"], "valAny": ["id", "cliente_id", "id_cliente"]},
                    {"keyAny": ["produto"], "valAny": ["id", "produto_id", "sku"]},
                    {"keyAny": ["pedido"], "valAny": ["id", "pedido_id", "numero", "número"]},
                ],
                "minPairs": 2,
            },
            "pedido_fk": eq("cliente_id"),
            "itens": eq("item"),
            "qualidade": anyof(["duplic", "integridade", "texto livre", "inconsist", "anomalia"], min_groups=1),
        },
        "hintsOnFail": ["Cliente/produto/pedido/itens separados.", "FK por id, não por nome."],
    },
    {
        "id": "proj-analysis",
        "afterSectionId": "systems-analysis",
        "title": "Requisitos do pedido digital",
        "eyebrow": "Mini-projeto · Systems Analysis",
        "scenario": "Você entrevistou o atendente: “às vezes esqueço o ponto da carne; a cozinha não vê se já cobrei”.",
        "goal": "Transforme a entrevista em requisitos (funcional, não-funcional, fora de escopo, aceite).",
        "constraints": ["Sem solução técnica ainda.", "Aceite testável."],
        "inputNote": "ENTRADA: falas do atendente.",
        "outputNote": "SAÍDA: requisitos estruturados. Gabarito oculto.",
        "fields": [
            tokens("Requisitos funcionais", "O que o sistema deve fazer", "registrar ponto, status pagamento, …", "func"),
            tokens("Não-funcionais", "Qualidade", "rápido, simples, …", "nfr"),
            tokens("Fora de escopo", "Agora não", "delivery, …", "fora"),
            tokens("Aceite", "Como validar com o atendente", "cozinha vê status, …", "aceite"),
            choice(
                "Próximo artefato",
                "Depois dos requisitos",
                "proximo",
                [
                    {"value": "modelo", "label": "Validar requisitos com usuário e só então desenhar"},
                    {"value": "codigo", "label": "Começar a codar a tela inteira agora"},
                    {"value": "ignorar", "label": "Ignorar a entrevista e copiar outro app"},
                ],
            ),
        ],
        "answer": {
            "func": anyof(["ponto", "carne", "pedido"], ["status", "pagamento", "cobr", "caixa"], ["cozinha", "fila", "ver"], min_groups=2),
            "nfr": anyof(["rapido", "rápido", "simples", "claro", "facil", "fácil", "confiavel", "confiável"], min_groups=1),
            "fora": anyof(["delivery", "app cliente", "ia", "estoque avancado", "estoque avançado"], min_groups=1),
            "aceite": anyof(["status", "cozinha", "atendente", "teste", "confirmar", "ver"], min_groups=1),
            "proximo": eq("modelo"),
        },
        "hintsOnFail": ["Funcional = o que faz; NFR = qualidade.", "Aceite deve ser observável."],
    },
    {
        "id": "proj-design",
        "afterSectionId": "system-design",
        "title": "Desenho lógico do balcão",
        "eyebrow": "Mini-projeto · System Design",
        "scenario": "Escopo: atendente registra, cozinha vê fila, caixa confirma pagamento. Sem delivery/app cliente.",
        "goal": "Atores, componentes, fluxo e mitigação de falha — sem framework.",
        "constraints": ["Responsabilidades, não marcas.", "Uma falha crítica do escopo."],
        "inputNote": "ENTRADA: escopo balcão+cozinha+caixa.",
        "outputNote": "SAÍDA: desenho nos campos. Gabarito oculto.",
        "fields": [
            tokens("Atores", "Papéis", "atendente, …", "atores"),
            tokens("Componentes", "Partes lógicas", "fila, pagamento, …", "componentes"),
            tokens("Fluxo", "Passos com >", "registrar > cozinha > pagar", "fluxo"),
            choice(
                "Falha crítica",
                "A mais alinhada ao escopo",
                "falha",
                [
                    {"value": "pedido-sumir", "label": "Pedido some entre balcão e cozinha"},
                    {"value": "drone", "label": "Drone de delivery atrasar"},
                    {"value": "social", "label": "Post não viralizar"},
                ],
            ),
            tokens("Mitigação", "Como o design reduz a falha", "status, id, …", "mitigacao"),
        ],
        "answer": {
            "atores": anyof(["atendente", "balcao", "balcão"], ["cozinha"], ["caixa", "dono"], min_groups=2),
            "componentes": anyof(["pedido", "registro"], ["fila", "cozinha", "painel"], ["pagamento", "caixa"], ["status", "estado"], min_groups=3),
            "fluxo": anyof(["registrar", "pedido", "criar"], ["cozinha", "fila", "preparar"], ["pag", "caixa", "cobrar", "pagamento"], min_groups=3),
            "falha": eq("pedido-sumir"),
            "mitigacao": anyof(["status", "confirm", "id", "fila", "salvar", "persist", "painel"], min_groups=1),
        },
        "hintsOnFail": ["Atores ≠ componentes.", "Fluxo cobre registrar → produzir → pagar."],
    },
    {
        "id": "proj-software",
        "afterSectionId": "software-development",
        "title": "Incremento pronto pra testar",
        "eyebrow": "Mini-projeto · Software Development",
        "scenario": "Você e o peer vão entregar a primeira fatia: registrar pedido com status. O gerente quer “tudo”.",
        "goal": "Defina incremento, teste e definição de pronto — sem despejar escopo infinito.",
        "constraints": ["Menor fatia útil.", "Teste descrevível em 1 linha."],
        "inputNote": "ENTRADA: pressão por “tudo” vs fatia.",
        "outputNote": "SAÍDA: plano do incremento. Gabarito oculto.",
        "fields": [
            tokens("Incremento", "O que entra nesta fatia", "criar pedido + status", "incremento"),
            tokens("Fora desta fatia", "Adia", "pagamento online, …", "fora"),
            tokens("Teste", "Como validar", "criar pedido e ver na fila", "teste"),
            tokens("Definição de pronto", "Done =", "revisado, testado, …", "pronto"),
            choice(
                "Resposta ao gerente",
                "Como negociar escopo",
                "negociacao",
                [
                    {"value": "fatia", "label": "Entregar fatia útil agora e enfileirar o resto"},
                    {"value": "tudo", "label": "Prometer tudo nesta sprint"},
                    {"value": "sumir", "label": "Sumir até ter o sistema completo"},
                ],
            ),
        ],
        "answer": {
            "incremento": anyof(["pedido", "status", "criar", "registrar", "fila"], min_groups=1),
            "fora": anyof(["pagamento", "delivery", "app", "estoque", "online", "relatorio", "relatório"], min_groups=1),
            "teste": anyof(["criar", "pedido", "ver", "fila", "status", "test"], min_groups=1),
            "pronto": anyof(["teste", "revis", "aceite", "deploy", "ok", "valid"], min_groups=1),
            "negociacao": eq("fatia"),
        },
        "hintsOnFail": ["Incremento pequeno e testável.", "Negocie escopo com fatia útil."],
    },
    {
        "id": "proj-infra",
        "afterSectionId": "infrastructure",
        "title": "Onde roda o pedido",
        "eyebrow": "Mini-projeto · Infrastructure",
        "scenario": "Bom Sabor quer o sistema no celular do balcão e um painel na cozinha. Internet oscila no horário do rush.",
        "goal": "Esboce runtime, risco de disponibilidade e plano mínimo de continuidade.",
        "constraints": ["Sem overengineering.", "Rush = pico real."],
        "inputNote": "ENTRADA: mobile + painel + internet instável.",
        "outputNote": "SAÍDA: decisões de infra. Gabarito oculto.",
        "fields": [
            tokens("Onde roda", "Ambiente", "nuvem, local, …", "onde"),
            tokens("Risco no rush", "O que quebra", "queda de rede, …", "risco"),
            tokens("Mitigação", "Plano mínimo", "fila offline, retry, …", "mitigacao"),
            tokens("Monitorar", "O que olhar", "latência, erros, …", "monitor"),
            choice(
                "Prioridade de infra",
                "Agora",
                "prio",
                [
                    {"value": "disponibilidade", "label": "Disponibilidade do pedido no rush"},
                    {"value": "k8s", "label": "Kubernetes multi-região no dia 1"},
                    {"value": "ignore", "label": "Ignorar rede e torcer"},
                ],
            ),
        ],
        "answer": {
            "onde": anyof(["nuvem", "cloud", "local", "servidor", "host", "vps", "web"], min_groups=1),
            "risco": anyof(["rede", "internet", "queda", "offline", "latencia", "latência", "pico"], min_groups=1),
            "mitigacao": anyof(["offline", "retry", "fila", "cache", "backup", "fallback"], min_groups=1),
            "monitor": anyof(["erro", "latencia", "latência", "uptime", "pedido", "log", "alerta"], min_groups=1),
            "prio": eq("disponibilidade"),
        },
        "hintsOnFail": ["Rush exige disponibilidade.", "Mitigue rede instável de forma simples."],
    },
    {
        "id": "proj-security",
        "afterSectionId": "security-and-privacy",
        "title": "Acesso e dado do cliente",
        "eyebrow": "Mini-projeto · Security and Privacy",
        "scenario": "Agora há telefone/nome do cliente. O dono quer senha única compartilhada “pra ir mais rápido”.",
        "goal": "Defina acesso mínimo, dado sensível e risco — sem drama, com controle.",
        "constraints": ["Recuse senha única compartilhada.", "LGPD em linguagem simples."],
        "inputNote": "ENTRADA: pressão por senha compartilhada + dados pessoais.",
        "outputNote": "SAÍDA: controles. Gabarito oculto.",
        "fields": [
            tokens("Dados sensíveis", "O que proteger", "telefone, nome, …", "dados"),
            tokens("Controles", "Mínimo viável", "usuário por pessoa, …", "controles"),
            tokens("Riscos se compartilhar senha", "O que acontece", "vazamento, …", "riscos"),
            choice(
                "Resposta ao dono",
                "Sobre senha única",
                "resposta",
                [
                    {"value": "conta-individual", "label": "Conta por pessoa + perfil; mais lento no dia 1, mais seguro depois"},
                    {"value": "compartilhar", "label": "Ok compartilhar senha root"},
                    {"value": "desligar", "label": "Desligar login para sempre"},
                ],
            ),
        ],
        "answer": {
            "dados": anyof(["telefone", "nome", "cliente", "pessoal", "cpf", "endereco", "endereço"], min_groups=1),
            "controles": anyof(["usuario", "usuário", "perfil", "senha", "acesso", "permiss", "auth", "log"], min_groups=1),
            "riscos": anyof(["vazamento", "fraude", "rastre", "culpa", "auditoria", "abuso", "apagar"], min_groups=1),
            "resposta": eq("conta-individual"),
        },
        "hintsOnFail": ["Dado pessoal exige controle de acesso.", "Senha compartilhada = risco."],
    },
    {
        "id": "proj-enterprise",
        "afterSectionId": "enterprise-systems",
        "title": "Integrar ou não o estoque",
        "eyebrow": "Mini-projeto · Enterprise Systems",
        "scenario": "Fornecedor oferece “integrar estoque automático”. O dono quer ligar tudo agora.",
        "goal": "Decida integração: benefício, acoplamento, critério de go/no-go.",
        "constraints": ["Nem sempre integrar é melhor.", "Critério objetivo."],
        "inputNote": "ENTRADA: oferta de integração + pressão.",
        "outputNote": "SAÍDA: decisão estruturada. Gabarito oculto.",
        "fields": [
            tokens("Benefício", "Se integrar bem", "menos ruptura, …", "beneficio"),
            tokens("Risco/acoplamento", "Se der errado", "dependência, …", "risco"),
            tokens("Pré-requisito", "Antes de integrar", "dados limpos, …", "prereq"),
            choice(
                "Decisão agora",
                "Go / no-go",
                "decisao",
                [
                    {"value": "piloto", "label": "Piloto pequeno com critério de sucesso antes do full"},
                    {"value": "full", "label": "Integrar tudo amanhã sem piloto"},
                    {"value": "nunca", "label": "Nunca integrar, mesmo com dados prontos"},
                ],
            ),
        ],
        "answer": {
            "beneficio": anyof(["estoque", "ruptura", "tempo", "erro", "compra", "automatic"], min_groups=1),
            "risco": anyof(["depend", "acopl", "falha", "parado", "fornecedor", "lock"], min_groups=1),
            "prereq": anyof(["dado", "limpo", "qualidade", "processo", "mape", "piloto", "contrato"], min_groups=1),
            "decisao": eq("piloto"),
        },
        "hintsOnFail": ["Integração sem piloto é arriscado.", "Dados/processo primeiro."],
    },
    {
        "id": "proj-analytics",
        "afterSectionId": "analytics-and-decision-support",
        "title": "Pergunta que o dono precisa",
        "eyebrow": "Mini-projeto · Analytics",
        "scenario": "O dono pergunta: “o que eu mais vendo na sexta à noite?” Hoje só tem caderno bagunçado.",
        "goal": "Defina pergunta, dado necessário, indicador e decisão que isso habilita.",
        "constraints": ["Uma pergunta clara.", "Decisão acionável."],
        "inputNote": "ENTRADA: pergunta do dono + dados ruins.",
        "outputNote": "SAÍDA: desenho analítico mínimo. Gabarito oculto.",
        "fields": [
            tokens("Pergunta analítica", "Reformule bem", "top itens sexta 18-22h", "pergunta"),
            tokens("Dados necessários", "O que capturar", "item, hora, qtd, …", "dados"),
            tokens("Indicador", "Como resumir", "qtd por item, …", "indicador"),
            tokens("Decisão", "O que muda na prática", "comprar mais X, …", "decisao"),
            choice(
                "Armadilha",
                "O que evitar",
                "armadilha",
                [
                    {"value": "vaidade", "label": "Métricas de vaidade sem ação"},
                    {"value": "acao", "label": "Indicador ligado a compra/estoque"},
                    {"value": "tudo", "label": "Dashboard com 40 gráficos no dia 1"},
                ],
            ),
        ],
        "answer": {
            "pergunta": anyof(["sexta", "noite", "vende", "item", "lanche", "top", "mais"], min_groups=1),
            "dados": anyof(["item", "produto", "hora", "qtd", "quantidade", "pedido", "data"], min_groups=1),
            "indicador": anyof(["qtd", "quantidade", "ranking", "top", "soma", "por item"], min_groups=1),
            "decisao": anyof(["comprar", "estoque", "cardapio", "cardápio", "preco", "preço", "producao", "produção"], min_groups=1),
            "armadilha": eq("vaidade"),
        },
        "hintsOnFail": ["Pergunta → dado → indicador → decisão.", "Evite métrica de vaidade."],
    },
    {
        "id": "proj-project",
        "afterSectionId": "project-and-service-management",
        "title": "Plano da semana",
        "eyebrow": "Mini-projeto · Project and Service",
        "scenario": "Você tem 5 dias. Peer + você. Entrega: fila da cozinha estável. Há risco de o gerente mudar o escopo no meio.",
        "goal": "Monte plano curto: objetivo, tarefas, risco, comunicação.",
        "constraints": ["Cabe em uma semana.", "Risco de mudança de escopo explícito."],
        "inputNote": "ENTRADA: prazo 5 dias + meta fila estável.",
        "outputNote": "SAÍDA: plano. Gabarito oculto.",
        "fields": [
            tokens("Objetivo da semana", "Resultado", "fila estável", "objetivo"),
            tokens("Tarefas", "Lista curta", "status, painel, teste, …", "tarefas"),
            tokens("Risco", "O que pode descarrilar", "mudança de escopo, …", "risco"),
            tokens("Comunicação", "Como alinhar", "check diário, …", "comms"),
            choice(
                "Se o gerente mudar escopo",
                "O que fazer",
                "escopo",
                [
                    {"value": "negociar", "label": "Negociar: o que entra/sai e impacto no prazo"},
                    {"value": "aceitar", "label": "Aceitar tudo e estourar o prazo em silêncio"},
                    {"value": "parar", "label": "Parar o projeto na hora"},
                ],
            ),
        ],
        "answer": {
            "objetivo": anyof(["fila", "cozinha", "estavel", "estável", "status", "pedido"], min_groups=1),
            "tarefas": anyof(["status", "painel", "teste", "fila", "pedido", "ui"], min_groups=1),
            "risco": anyof(["escopo", "gerente", "prazo", "mudanc", "mudanç", "bloqueio"], min_groups=1),
            "comms": anyof(["diario", "diário", "check", "standup", "alinhar", "status", "mensagem"], min_groups=1),
            "escopo": eq("negociar"),
        },
        "hintsOnFail": ["Plano curto + risco explícito.", "Mudança de escopo se negocia."],
    },
    {
        "id": "proj-ops",
        "afterSectionId": "implementation-and-operations",
        "title": "Subir sem derrubar o rush",
        "eyebrow": "Mini-projeto · Implementation and Operations",
        "scenario": "Pronto pra colocar em uso no almoço de sábado. Não pode ficar 2h fora do ar.",
        "goal": "Plano de go-live: janela, rollback, suporte.",
        "constraints": ["Rollback simples.", "Quem atende incidente."],
        "inputNote": "ENTRADA: go-live no rush do sábado.",
        "outputNote": "SAÍDA: plano operacional. Gabarito oculto.",
        "fields": [
            tokens("Janela", "Quando subir", "após pico / manhã, …", "janela"),
            tokens("Checklist", "Antes de liberar", "backup, teste, …", "check"),
            tokens("Rollback", "Se der errado", "voltar versão, …", "rollback"),
            tokens("Suporte", "Quem chama", "você/peer, …", "suporte"),
            choice(
                "Horário",
                "Melhor momento",
                "horario",
                [
                    {"value": "fora-pico", "label": "Fora do pico (não no meio do rush)"},
                    {"value": "rush", "label": "No meio do rush pra “testar de verdade”"},
                    {"value": "sem-plano", "label": "Sem plano, sobe e torce"},
                ],
            ),
        ],
        "answer": {
            "janela": anyof(["manha", "manhã", "apos", "após", "pico", "noite", "fora"], min_groups=1),
            "check": anyof(["backup", "teste", "checklist", "valid", "treino", "comunic"], min_groups=1),
            "rollback": anyof(["voltar", "versao", "versão", "anterior", "desfazer", "restore"], min_groups=1),
            "suporte": anyof(["peer", "eu", "voce", "você", "plantao", "plantão", "dono", "equipe"], min_groups=1),
            "horario": eq("fora-pico"),
        },
        "hintsOnFail": ["Não subir no rush sem rede de segurança.", "Rollback + dono do incidente."],
    },
    {
        "id": "proj-governance",
        "afterSectionId": "governance-and-strategy",
        "title": "Governança mínima",
        "eyebrow": "Mini-projeto · Governance",
        "scenario": "Sistema cresceu. Dono quer “liberar tudo pra todo mundo” pra ir mais rápido.",
        "goal": "Papel do dono, controles, riscos e métrica de alinhamento TI↔negócio.",
        "constraints": ["Recuse acesso total sem controle.", "Métrica de negócio."],
        "inputNote": "ENTRADA: pressão velocidade vs risco.",
        "outputNote": "SAÍDA: governança mínima. Gabarito oculto.",
        "fields": [
            choice(
                "Papel do dono",
                "O que ele decide",
                "papel_dono",
                [
                    {"value": "objetivo", "label": "Define objetivos e aceita risco residual"},
                    {"value": "root", "label": "Senha root e altera produção direto"},
                    {"value": "nada", "label": "Não participa de TI"},
                ],
            ),
            tokens("Controles", "Mínimo", "perfil, backup, …", "controles"),
            tokens("Riscos se liberar tudo", "Lista", "vazamento, …", "riscos"),
            tokens("Métricas", "Alinhamento", "tempo de pedido, …", "metricas"),
            tokens("Objetivo de negócio", "Ligado à TI", "reduzir erro", "objetivo_negocio"),
        ],
        "answer": {
            "papel_dono": eq("objetivo"),
            "controles": anyof(["acesso", "perfil", "permiss", "senha", "auth"], ["backup", "log", "auditoria"], ["lgpd", "privacidade", "dado"], min_groups=2),
            "riscos": anyof(["vazamento", "leak"], ["fraude", "desvio", "preco", "preço"], ["queda", "perda", "apagar", "indisponib"], min_groups=2),
            "metricas": anyof(["tempo", "erro", "pedido", "venda", "fila", "satisf", "nps"], min_groups=1),
            "objetivo_negocio": anyof(["erro", "venda", "fila", "tempo", "cliente", "custo", "estoque", "margem"], min_groups=1),
        },
        "hintsOnFail": ["Governança = quem decide + controle + risco + métrica.", "Acesso total não é estratégia."],
    },
    {
        "id": "proj-advanced",
        "afterSectionId": "advanced-topics",
        "title": "Próximo passo com IA no ciclo",
        "eyebrow": "Mini-projeto · Advanced Topics",
        "scenario": "Você já tem SI + Grok no ciclo. Quer usar IA pra acelerar, sem virar “gera tudo e torce”.",
        "goal": "Escolha um caso de uso de IA no SEU ciclo, com limite ético/operacional e critério de sucesso.",
        "constraints": ["IA como acelerador, não substituto de entendimento.", "Critério mensurável."],
        "inputNote": "ENTRADA: vontade de usar IA no trabalho/estudo.",
        "outputNote": "SAÍDA: caso de uso delimitado. Gabarito oculto.",
        "fields": [
            tokens("Caso de uso", "Onde a IA ajuda", "rascunhar brief, resumir erro, …", "caso"),
            tokens("Humano decide", "O que NÃO delegar", "aceite, prioridade, …", "humano"),
            tokens("Risco", "Se a IA errar", "alucinação, …", "risco"),
            tokens("Sucesso", "Como saber que ajudou", "menos retrabalho, …", "sucesso"),
            choice(
                "Postura correta",
                "Com agent",
                "postura",
                [
                    {"value": "verificar", "label": "Gerar → verificar → só então aplicar"},
                    {"value": "cego", "label": "Colar no prod sem ler"},
                    {"value": "proibir", "label": "Nunca usar IA em nada"},
                ],
            ),
        ],
        "answer": {
            "caso": anyof(["brief", "resumo", "erro", "teste", "codigo", "código", "requisito", "prompt", "rascunho"], min_groups=1),
            "humano": anyof(["aceite", "prioridade", "decis", "revis", "aprovar", "negocio", "negócio"], min_groups=1),
            "risco": anyof(["alucin", "errado", "seguro", "vazamento", "contexto", "lixo"], min_groups=1),
            "sucesso": anyof(["retrabalho", "tempo", "erro", "qualidade", "mais rapido", "mais rápido", "menos"], min_groups=1),
            "postura": eq("verificar"),
        },
        "hintsOnFail": ["IA acelera; humano valida.", "Sempre verificar antes de aplicar."],
    },
]


def main() -> None:
    # Fix accidental space in risk aliases if any
    for p in PROJECTS:
        for fid, rule in (p.get("answer") or {}).items():
            if "anyOf" in rule:
                rule["anyOf"] = [[a.strip() for a in g] for g in rule["anyOf"]]

    # Desafios das seções de humanas já fundidas na trilha de SI.
    tree_path = ROOT / "data" / "roadmaps" / "information-systems-m21g9.json"
    topics_path = ROOT / "data" / "si-topics.json"
    if tree_path.exists() and topics_path.exists():
        tree = json.loads(tree_path.read_text(encoding="utf-8"))
        nodes = json.loads(topics_path.read_text(encoding="utf-8")).get("nodes") or {}
        have = {p.get("id") for p in PROJECTS}
        for section_id, title in (
            ("cidadania-responsabilidade", "Cidadania e Responsabilidade Social"),
            ("estudos-socioantropologicos", "Estudos Socioantropológicos"),
        ):
            pid = "proj-" + section_id
            if pid in have:
                continue
            lessons = []
            for sec in tree.get("sections") or []:
                if sec.get("id") != section_id:
                    continue
                for topic in sec.get("topics") or []:
                    for child in topic.get("children") or []:
                        node = nodes.get(child["id"])
                        if node:
                            lessons.append(node)
            if len(lessons) < 2:
                continue
            anchors = [lesson.get("title") or "" for lesson in lessons[:6]]
            example = lessons[0].get("example") or title
            PROJECTS.append(
                {
                    "id": pid,
                    "afterSectionId": section_id,
                    "title": "Caso · " + title,
                    "eyebrow": "Desafio · " + title,
                    "scenario": example + " Use os conceitos desta seção antes de qualquer atalho.",
                    "goal": "Monte a leitura do caso. A entrada está no cenário. A saída são os campos. Sem entregar código.",
                    "constraints": [
                        "Use o vocabulário da seção.",
                        "Liste conceitos separados por vírgula.",
                        "Não pule para uma solução antes de nomear o problema.",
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
                            "hint": "O que vem antes do atalho",
                            "type": "choice",
                            "options": [
                                {"value": "conceito", "label": "Conceito e critério, depois a solução"},
                                {"value": "atalho", "label": "Solução primeiro, conceito depois"},
                                {"value": "pular", "label": "Pular a seção"},
                            ],
                        },
                        {
                            "id": "checagem",
                            "label": "Como conferir",
                            "hint": "Sinal de que a leitura ficou correta",
                            "type": "tokens",
                            "placeholder": "caso, critério, efeito",
                        },
                    ],
                    "answer": {
                        "conceitos": {"anyOf": [[name, name.lower()] for name in anchors], "minGroups": 2},
                        "ordem": {"equals": "conceito"},
                        "checagem": {
                            "anyOf": [["caso"], ["criterio", "critério"], ["efeito", "resultado"]],
                            "minGroups": 1,
                        },
                    },
                    "hintsOnFail": [
                        "Releia os títulos das aulas desta seção.",
                        "O critério vem antes do atalho.",
                    ],
                }
            )

    enrich_projects_with_facts(PROJECTS)

    with_facts = sum(1 for p in PROJECTS if p.get("factAnchors"))
    payload = {
        "version": 5,
        "xpPass": 120,
        "passRatio": 1,
        "note": (
            "v5: mini-projetos I/O por seção. Vocabulário = títulos das aulas. "
            "Entrada dada; saída oculta validada. Sem entrega de código."
        ),
        "projects": PROJECTS,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} ({len(PROJECTS)} projects, {with_facts} com factAnchors)")
    print("sections:", [p["afterSectionId"] for p in PROJECTS])


if __name__ == "__main__":
    if reviewed_bank():
        print(f"skip {OUT}: desafios revisados. Use --force só para rascunho novo.")
    else:
        main()
