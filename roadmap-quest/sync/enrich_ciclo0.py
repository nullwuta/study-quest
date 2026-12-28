#!/usr/bin/env python3
"""
Enriquece Ciclo 0 (Foundations) com aulas PT + vídeos via YouTube API (youtube-cursor).

Uso:
  cd roadmap-quest
  py -3 sync/enrich_ciclo0.py
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
YT_ROOT = Path(__file__).resolve().parents[2] / "youtube-cursor"
OUT = ROOT / "data" / "ciclo0-topics.json"
REPORT = ROOT / "data" / "ciclo0-enrich-report.json"
TREE = ROOT / "data" / "roadmaps" / "information-systems-m21g9.json"

sys.path.insert(0, str(YT_ROOT))
from create_playlists import get_youtube  # noqa: E402


def parse_duration(iso: str) -> int:
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s


def fmt_dur(sec: int) -> str:
    m, s = divmod(sec, 60)
    h, m = divmod(m, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


LESSONS: dict[str, dict] = {
    "foundations-core-concepts-data": {
        "title": "Data",
        "summary": "Dados são fatos brutos registrados — números, textos, cliques, logs — ainda sem contexto de negócio. Em Sistemas de Informação, tudo começa pelo que você captura e armazena.",
        "learn": [
            "Distinguir dado bruto de interpretação",
            "Reconhecer dados quantitativos vs qualitativos",
            "Saber por que dado sem contexto não decide nada",
        ],
        "example": "Planilha com '42, 38, 51' é dado. Só vira útil quando você sabe que são tickets abertos por dia na semana.",
        "jobBridge": "No seu trabalho: ao receber print/planilha do colega, separe o que é fato (dado) do que é opinião antes de propor solução ao gerente.",
        "check": "Dado um número sozinho sem unidade nem origem — isso é dado, informação ou conhecimento?",
        "queries": [
            "data vs information explained information systems",
            "what is data in information systems introduction",
        ],
        "reads": [{"title": "DIKW pyramid", "url": "https://en.wikipedia.org/wiki/DIKW_pyramid"}],
    },
    "foundations-core-concepts-information": {
        "title": "Information",
        "summary": "Informação é dado processado com contexto, relevância e propósito — responde quem, o quê, quando, onde. É o que permite decisão.",
        "learn": [
            "Como contexto transforma dado em informação",
            "Qualidade: precisão, tempestividade, relevância",
            "Informação serve a uma pergunta de negócio",
        ],
        "example": "'51 tickets na sexta, +34% vs média' é informação: tem comparação e impacto.",
        "jobBridge": "No seu trabalho: o resumo que você manda ao gerente (problema, impacto, o que já tentou) é informação — não o dump bruto do chat.",
        "check": "Cite uma característica que a informação precisa ter para valer numa decisão.",
        "queries": [
            "data information knowledge DIKW explained",
            "what is information in MIS",
        ],
        "reads": [
            {
                "title": "Role of information systems (open textbook)",
                "url": "https://ecampusontario.pressbooks.pub/informationsystemscdn/chapter/1-4-the-role-of-information-systems/",
            }
        ],
    },
    "foundations-core-concepts-knowledge": {
        "title": "Knowledge",
        "summary": "Conhecimento é informação aplicada com experiência — relações e padrões que guiam ação (explícito em playbooks ou tácito na cabeça de quem resolve).",
        "learn": [
            "Conhecimento explícito vs tácito",
            "Como informação vira regra de ação",
            "Por que documentar padrões evita reinventar",
        ],
        "example": "'Quando o volume de tickets sobe >30% na sexta, priorizar fila X' é conhecimento operacional.",
        "jobBridge": "No seu trabalho: depois de vários tickets iguais, virar checklist ou prompt reutilizável no Grok Build é transformar informação em conhecimento.",
        "check": "Qual a diferença prática entre ter um relatório (informação) e saber o que fazer com ele (conhecimento)?",
        "queries": [
            "explicit vs tacit knowledge explained",
            "knowledge management basics information systems",
        ],
        "reads": [],
    },
    "foundations-core-concepts-systems": {
        "title": "Systems",
        "summary": "Sistema é um conjunto de partes interligadas com um objetivo. SI estuda sistemas que processam informação para apoiar a organização.",
        "learn": [
            "Entradas, processamento, saídas e feedback",
            "Partes isoladas vs comportamento do todo",
            "SI não é só o software",
        ],
        "example": "O sistema de pedidos inclui app, estoque, gente do caixa e regras de cancelamento — não só a tela.",
        "jobBridge": "No seu trabalho: um bug pequeno que quebra três fluxos pede mapa de entradas/processos/saídas antes de patch.",
        "check": "Por que olhar só o código às vezes falha ao consertar o sistema?",
        "queries": [
            "what is a system systems thinking introduction",
            "information system definition components",
        ],
        "reads": [],
    },
    "foundations-core-concepts-processes": {
        "title": "Processes",
        "summary": "Processos são sequências de atividades que transformam entradas em saídas. Automatizar sem mapear o processo só acelera o caos.",
        "learn": [
            "As-is vs to-be",
            "Atividades, responsáveis, exceções",
            "Processo estável antes de ferramenta",
        ],
        "example": "Pedido → aprovação → estoque → entrega. Se a aprovação é informal no WhatsApp, o sistema precisa refletir isso ou mudar a regra.",
        "jobBridge": "No seu trabalho: descreva o fluxo atual e o desejado antes de construir — conversa → proposta → teste → produção.",
        "check": "O que você perde se pular o as-is e já pedir tela pronta?",
        "queries": [
            "business process mapping tutorial beginners",
            "what is a business process explained",
        ],
        "reads": [],
    },
    "foundations-core-concepts-feedback": {
        "title": "Feedback",
        "summary": "Feedback é informação que volta ao sistema e ajusta o comportamento. Sem feedback, o sistema não corrige nem aprende.",
        "learn": [
            "Loop: ação → resultado → ajuste",
            "Métricas e reclamações como sensores",
            "Iteração pós-produção",
        ],
        "example": "Taxa de erro pós-deploy e tickets de suporte alimentam a próxima iteração do fluxo.",
        "jobBridge": "No seu trabalho: depois do deploy, usuário reclama → você mede → ajusta → documenta.",
        "check": "Dê um exemplo de feedback no ciclo que você vive no emprego.",
        "queries": [
            "feedback loop systems thinking explained",
            "feedback in information systems",
        ],
        "reads": [],
    },
    "foundations-core-concepts-boundaries": {
        "title": "Boundaries",
        "summary": "Fronteiras definem o que está dentro/fora do sistema: escopo, integrações e responsabilidades. Sem fronteira clara, o projeto não termina.",
        "learn": [
            "Escopo in/out",
            "Interfaces com outros sistemas",
            "Quem decide mudanças na fronteira",
        ],
        "example": "O app não calcula folha; só exporta horas para o RH — fronteira explícita.",
        "jobBridge": "No seu trabalho: ao pegar requisito com o gerente, escreva o que NÃO entra nesta entrega.",
        "check": "Por que faz tudo costuma ser cheiro de fronteira mal definida?",
        "queries": [
            "system boundary information systems explained",
            "project scope boundaries systems analysis",
        ],
        "reads": [],
    },
    "foundations-system-types-open-systems": {
        "title": "Open Systems",
        "summary": "Sistemas abertos trocam informação com o ambiente. Quase todo SI real é aberto: usuários, APIs, mercado e regulação entram na conta.",
        "learn": [
            "Troca com o ambiente",
            "Por que SI raramente é isolado",
            "Mudanças externas afetam o sistema",
        ],
        "example": "Um e-commerce reage a estoque de fornecedor, taxa de cartão e comportamento do cliente.",
        "jobBridge": "No seu trabalho: liste entradas externas (planilha do time X, API Y) ao desenhar a solução.",
        "check": "Cite uma entrada externa no sistema que você mais mexe hoje.",
        "queries": [
            "open systems vs closed systems explained",
            "open system information systems",
        ],
        "reads": [],
    },
    "foundations-system-types-closed-systems": {
        "title": "Closed Systems",
        "summary": "Sistemas fechados têm pouca troca com o ambiente — útil como modelo ou sandbox; raro em SI de produção.",
        "learn": [
            "Idealização vs realidade",
            "Quando usar modelo fechado (lab)",
            "Risco de assumir isolamento em produção",
        ],
        "example": "Exercício local sem rede é quase fechado; o ERP da empresa não é.",
        "jobBridge": "No seu trabalho: se só testa na sua máquina, lembre que produção é aberta — faltam dados e gente reais.",
        "check": "Por que tratar produção como fechado gera surpresa no go-live?",
        "queries": [
            "closed system definition systems theory",
            "open vs closed systems management",
        ],
        "reads": [],
    },
    "foundations-system-types-sociotechnical-systems": {
        "title": "Sociotechnical Systems",
        "summary": "Tecnologia e pessoas/organização mudam juntas. Ignorar o lado social derruba SI tecnicamente corretos.",
        "learn": [
            "Pessoas + processos + tech",
            "Resistência e adoção",
            "Design que considera o trabalho real",
        ],
        "example": "CRM perfeito que ninguém usa porque a comissão ainda premia planilha antiga.",
        "jobBridge": "No seu trabalho: descubra o que colegas ganham ou perdem com a mudança — isso é metade da entrega.",
        "check": "Dê um exemplo em que o problema não era o bug, e sim o jeito de trabalhar.",
        "queries": [
            "sociotechnical systems explained",
            "socio-technical systems information systems",
        ],
        "reads": [],
    },
    "foundations-system-types-transaction-processing-systems": {
        "title": "Transaction Processing Systems",
        "summary": "TPS registra transações do dia a dia (pedido, pagamento, ponto) com foco em volume, integridade e velocidade operacional.",
        "learn": [
            "O que é uma transação",
            "Integridade operacional",
            "TPS alimenta MIS/DSS",
        ],
        "example": "Cada venda no PDV é uma transação; o relatório mensal já é outra camada.",
        "jobBridge": "No seu trabalho: se o pedido some, você está no domínio TPS — rastrear registro, status e quem alterou.",
        "check": "TPS é mais sobre registrar o agora ou analisar o trimestre?",
        "queries": [
            "transaction processing system TPS explained",
            "TPS MIS DSS difference",
        ],
        "reads": [],
    },
    "foundations-system-types-management-information-systems": {
        "title": "Management Information Systems",
        "summary": "MIS consolida dados operacionais em relatórios e indicadores periódicos para gestores acompanharem desempenho.",
        "learn": [
            "Relatórios padrão e KPIs",
            "TPS captura vs MIS visão gerencial",
            "MIS descreve; não substitui decisão complexa",
        ],
        "example": "Dashboard semanal de tickets por fila e SLA é típico de MIS.",
        "jobBridge": "No seu trabalho: quando o gerente pede visão do mês, você monta informação gerencial a partir do operacional.",
        "check": "Por que um bom TPS não elimina a necessidade de MIS?",
        "queries": [
            "management information system MIS explained",
            "MIS vs DSS vs TPS",
        ],
        "reads": [],
    },
    "foundations-system-types-decision-support-systems": {
        "title": "Decision Support Systems",
        "summary": "DSS apoia decisões semi-estruturadas: cenários, what-if, modelos — não só relatório fixo.",
        "learn": [
            "Decisão estruturada vs semi-estruturada",
            "Cenários e simulação",
            "DSS apoia; humano decide",
        ],
        "example": "Simular e se dobrarmos a equipe na fila X com impacto em SLA.",
        "jobBridge": "No seu trabalho: propor opção A/B ao gerente com prós, contras e risco é espírito DSS.",
        "check": "Qual decisão sua exigiria cenário, não só um relatório estático?",
        "queries": [
            "decision support system DSS explained",
            "DSS vs MIS information systems",
        ],
        "reads": [],
    },
    "foundations-system-types-enterprise-systems": {
        "title": "Enterprise Systems",
        "summary": "Sistemas empresariais (ERP, CRM) integram processos de vários departamentos numa base compartilhada.",
        "learn": [
            "Integração cross-departamento",
            "Padronização vs flexibilidade local",
            "Custo de customização excessiva",
        ],
        "example": "ERP único para compras, estoque e financeiro; CRM para ciclo comercial.",
        "jobBridge": "No seu trabalho: integrar um sisteminha ao ERP exige respeitar dados mestres e processos oficiais.",
        "check": "Qual risco de cada time ter sua própria planilha oficial?",
        "queries": [
            "enterprise systems ERP explained beginners",
            "what are enterprise information systems",
        ],
        "reads": [],
    },
    "foundations-information-system-components-hardware": {
        "title": "Hardware",
        "summary": "Hardware é a camada física: servidores, PCs, celulares, sensores. Limita performance, custo e onde o sistema roda.",
        "learn": [
            "Papel do hardware no SI",
            "On-prem vs nuvem",
            "Hardware sem processo/gente não resolve sozinho",
        ],
        "example": "App lento pode ser consulta ruim — ou máquina insuficiente. Meça antes de culpar.",
        "jobBridge": "No seu trabalho: ao ir pra produção, confirme onde roda e restrições reais.",
        "check": "Cite um limite de hardware que já afetou uma entrega sua.",
        "queries": [
            "information system components hardware explained",
            "five components of information systems",
        ],
        "reads": [],
    },
    "foundations-information-system-components-software": {
        "title": "Software",
        "summary": "Software são programas e regras executáveis. É onde muita solução aparece — mas depende de dados e pessoas.",
        "learn": [
            "Software de sistema vs aplicativo",
            "Regras de negócio no código",
            "Software é um componente, não o SI inteiro",
        ],
        "example": "Automação no Grok Build gera software; ainda precisa dados certos e procedimento de uso.",
        "jobBridge": "No seu trabalho: você cria e testa software, mas a entrega só fecha com procedimento e aceite.",
        "check": "Por que o sistema não é só o repositório Git?",
        "queries": [
            "software component of information system",
            "information systems components explained",
        ],
        "reads": [],
    },
    "foundations-information-system-components-data": {
        "title": "Data (componente)",
        "summary": "Como componente do SI, dados são o recurso armazenado e compartilhado — qualidade e propriedade importam tanto quanto o código.",
        "learn": [
            "Dado como ativo do sistema",
            "Qualidade e dono do dado",
            "Lixo entra, lixo sai",
        ],
        "example": "Cadastro duplicado de cliente quebra relatório mesmo com app certo.",
        "jobBridge": "No seu trabalho: antes de feature nova, pergunte de onde vem o dado e quem garante atualização.",
        "check": "O que acontece se o software estiver certo e o cadastro estiver sujo?",
        "queries": [
            "data component information systems",
            "data quality information systems basics",
        ],
        "reads": [],
    },
    "foundations-information-system-components-networks": {
        "title": "Networks",
        "summary": "Redes conectam componentes e pessoas. Sem conectividade confiável, o SI some na prática.",
        "learn": [
            "Papel da rede no SI",
            "Integração via rede/API",
            "Falha de rede = falha de processo",
        ],
        "example": "App interno que só funciona no Wi-Fi do escritório define quem pode trabalhar de casa.",
        "jobBridge": "No seu trabalho: ao publicar, valide acesso (VPN, permissão, URL).",
        "check": "Qual integração sua depende de rede e quebra o fluxo se cair?",
        "queries": [
            "network component of information system",
            "telecommunications information systems components",
        ],
        "reads": [],
    },
    "foundations-information-system-components-people": {
        "title": "People",
        "summary": "Pessoas usam, operam, decidem e resistem. Usuários, analistas, gestores e suporte fazem o SI viver.",
        "learn": [
            "Papéis: usuário, sponsor, TI",
            "Adoção e treinamento",
            "Erro humano vs desenho ruim",
        ],
        "example": "Feature escondida que ninguém acha = falha de pessoas/UX, não só falta de clique.",
        "jobBridge": "No seu trabalho: conversar com colegas e gerente é parte do sistema — requisitos e feedback.",
        "check": "Quem são as 3 pessoas críticas no fluxo que você mais atende?",
        "queries": [
            "people component information systems",
            "users in information systems explained",
        ],
        "reads": [],
    },
    "foundations-information-system-components-procedures": {
        "title": "Procedures",
        "summary": "Procedimentos são regras e roteiros de uso: como operar, escalar, aprovar, fazer backup.",
        "learn": [
            "Procedimento operacional vs exceção",
            "Documentar o como usamos",
            "Procedimento alinha gente e software",
        ],
        "example": "Só deploy após aceite do gerente no ticket é procedimento.",
        "jobBridge": "No seu trabalho: do requisito à produção, o roteiro (teste, aprovação, rollback) deve estar escrito.",
        "check": "Qual passo do seu ciclo ainda existe só na cabeça?",
        "queries": [
            "procedures component information system",
            "standard operating procedures information systems",
        ],
        "reads": [],
    },
    "foundations-information-system-components-governance": {
        "title": "Governance",
        "summary": "Governança define quem decide, políticas, risco e conformidade sobre dados, acessos e mudanças.",
        "learn": [
            "Quem autoriza mudança",
            "Políticas de acesso e dado",
            "Governança evita shadow IT destrutiva",
        ],
        "example": "Só perfil X altera preço; auditoria registra quem mudou.",
        "jobBridge": "No seu trabalho: antes de soltar em produção, confirme permissão e dono.",
        "check": "Quem pode dizer não a um deploy no seu contexto?",
        "queries": [
            "IT governance basics explained",
            "information systems governance introduction",
        ],
        "reads": [],
    },
}


def pick_videos(youtube, queries: list[str], *, want: int = 2) -> list[dict]:
    seen: set[str] = set()
    candidates: list[str] = []
    for q in queries:
        resp = (
            youtube.search()
            .list(
                q=q,
                part="id",
                type="video",
                maxResults=5,
                order="relevance",
                videoDuration="medium",
            )
            .execute()
        )
        for item in resp.get("items") or []:
            vid = (item.get("id") or {}).get("videoId")
            if vid and vid not in seen:
                seen.add(vid)
                candidates.append(vid)
        if len(candidates) >= 8:
            break
    if not candidates:
        return []
    detail = (
        youtube.videos()
        .list(id=",".join(candidates[:12]), part="contentDetails,snippet,statistics")
        .execute()
    )
    scored: list[tuple[int, dict]] = []
    for it in detail.get("items") or []:
        vid = it["id"]
        sn = it.get("snippet") or {}
        cd = it.get("contentDetails") or {}
        st = it.get("statistics") or {}
        sec = parse_duration(cd.get("duration"))
        if sec < 120 or sec > 45 * 60:
            continue
        title = sn.get("title") or ""
        channel = sn.get("channelTitle") or ""
        views = int(st.get("viewCount") or 0)
        length_score = 100 if 240 <= sec <= 900 else 40
        score = length_score + min(views // 50000, 30)
        scored.append(
            (
                score,
                {
                    "videoId": vid,
                    "title": title,
                    "channel": channel,
                    "duration": fmt_dur(sec),
                    "url": f"https://www.youtube.com/watch?v={vid}",
                    "why": "Explicação alinhada ao tópico (relevância + duração).",
                },
            )
        )
    scored.sort(key=lambda x: -x[0])
    return [v for _, v in scored[:want]]


# Fallbacks curados (pesquisa web + validação de páginas YouTube)
V_DIKW = {
    "videoId": "FBeJNCETs3w",
    "title": "From Data to Wisdom: Climbing the DIKW Pyramid",
    "channel": "Edu / DIKW",
    "duration": "~6m",
    "url": "https://www.youtube.com/watch?v=FBeJNCETs3w",
    "why": "Sobe a pirâmide DIKW com exemplos.",
}
V_DIKW2 = {
    "videoId": "9i3_soqoC00",
    "title": "Data, Information, Knowledge, Wisdom",
    "channel": "Teaching / DIKW",
    "duration": "~8m",
    "url": "https://www.youtube.com/watch?v=9i3_soqoC00",
    "why": "Exemplo guiado do micro-ondas: dado → conhecimento.",
}
V_TYPES = {
    "videoId": "oJBHpd7N_Og",
    "title": "Types of Information Systems | TPS, MIS, DSS and ESS Explained",
    "channel": "The Learning Studio",
    "duration": "5:58",
    "url": "https://www.youtube.com/watch?v=oJBHpd7N_Og",
    "why": "Tipos de SI em uma aula curta e clara.",
}
V_TYPES2 = {
    "videoId": "Z6q5EOJE1QE",
    "title": "Breaking Down Types of Information Systems (TPS, MIS, DSS, EIS)",
    "channel": "IS overview",
    "duration": "~5m",
    "url": "https://www.youtube.com/watch?v=Z6q5EOJE1QE",
    "why": "Reforço rápido TPS/MIS/DSS.",
}
V_TPS = {
    "videoId": "zucSaFSXmss",
    "title": "Transaction Processing System in MIS with Example",
    "channel": "MIS Lecture",
    "duration": "~12m",
    "url": "https://www.youtube.com/watch?v=zucSaFSXmss",
    "why": "TPS com exemplos de negócio.",
}
V_DSS = {
    "videoId": "mHWudCh2YSs",
    "title": "Decision Support System (DSS) Explained",
    "channel": "DSS lecture",
    "duration": "~10m",
    "url": "https://www.youtube.com/watch?v=mHWudCh2YSs",
    "why": "DSS como co-piloto de decisão.",
}
V_COMP = {
    "videoId": "Z6q5EOJE1QE",
    "title": "Breaking Down Types of Information Systems (TPS, MIS, DSS, EIS)",
    "channel": "IS overview",
    "duration": "~5m",
    "url": "https://www.youtube.com/watch?v=Z6q5EOJE1QE",
    "why": "Papéis dos sistemas na organização (contexto dos componentes).",
}
V_DIKW3 = {
    "videoId": "sIjSY05JE9Q",
    "title": "Data-Information-Knowledge in 3 minutes or less",
    "channel": "Short DIKW",
    "duration": "~3m",
    "url": "https://www.youtube.com/watch?v=sIjSY05JE9Q",
    "why": "Reforço rápido dado → conhecimento.",
}

FALLBACK_VIDEOS: dict[str, list[dict]] = {
    "foundations-core-concepts-data": [V_DIKW, V_DIKW2],
    "foundations-core-concepts-information": [V_DIKW2, V_DIKW],
    "foundations-core-concepts-knowledge": [V_DIKW, V_DIKW2],
    "foundations-core-concepts-systems": [V_TYPES, V_TYPES2],
    "foundations-core-concepts-processes": [V_TYPES, V_TPS],
    "foundations-core-concepts-feedback": [V_DIKW, V_TYPES],
    "foundations-core-concepts-boundaries": [V_TYPES, V_TYPES2],
    "foundations-system-types-open-systems": [V_TYPES, V_TYPES2],
    "foundations-system-types-closed-systems": [V_TYPES2, V_TYPES],
    "foundations-system-types-sociotechnical-systems": [V_TYPES, V_TYPES2],
    "foundations-system-types-transaction-processing-systems": [V_TPS, V_TYPES],
    "foundations-system-types-management-information-systems": [V_TYPES, V_TYPES2],
    "foundations-system-types-decision-support-systems": [V_DSS, V_TYPES],
    "foundations-system-types-enterprise-systems": [V_TYPES, V_TYPES2],
    "foundations-information-system-components-hardware": [V_TYPES, V_COMP],
    "foundations-information-system-components-software": [V_TYPES, V_COMP],
    "foundations-information-system-components-data": [V_DIKW, V_DIKW3],
    "foundations-information-system-components-networks": [V_TYPES, V_COMP],
    "foundations-information-system-components-people": [V_TYPES, V_COMP],
    "foundations-information-system-components-procedures": [V_TPS, V_TYPES],
    "foundations-information-system-components-governance": [V_TYPES, V_COMP],
}


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true", help="Não chama YouTube API")
    args = parser.parse_args()

    youtube = None
    if not args.offline:
        try:
            youtube = get_youtube()
        except Exception as exc:  # noqa: BLE001
            print(f"YouTube API indisponível ({exc}); usando fallbacks + queries offline.")
            youtube = None

    report: dict = {
        "syncedAt": datetime.now(timezone.utc).isoformat(),
        "mode": "api" if youtube else "offline-fallback",
        "nodes": {},
    }
    nodes: dict[str, dict] = {}

    tree = json.loads(TREE.read_text(encoding="utf-8"))
    foundations = next(s for s in tree["sections"] if s["id"] == "foundations")
    leaf_ids = [ch["id"] for topic in foundations["topics"] for ch in topic["children"]]

    for nid in leaf_ids:
        base = LESSONS.get(nid)
        if not base:
            report["nodes"][nid] = {"error": "missing lesson text"}
            continue
        videos: list[dict] = []
        if youtube:
            try:
                videos = pick_videos(youtube, base["queries"], want=2)
            except Exception as exc:  # noqa: BLE001
                print(f"search fail {nid}: {exc}")
        if len(videos) < 2:
            for fb in FALLBACK_VIDEOS.get(nid, []):
                if all(v.get("videoId") != fb["videoId"] for v in videos):
                    videos.append(fb)
                if len(videos) >= 2:
                    break
        # generic component/overview fallback
        if not videos and "components" in nid:
            videos = list(FALLBACK_VIDEOS.get("foundations-information-system-components-hardware", []))
        if not videos:
            videos = list(FALLBACK_VIDEOS.get("foundations-core-concepts-data", []))[:1]

        nodes[nid] = {
            "title": base["title"],
            "summary": base["summary"],
            "learn": base["learn"],
            "example": base["example"],
            "jobBridge": base["jobBridge"],
            "check": base["check"],
            "videos": videos[:2],
            "reads": base.get("reads") or [],
        }
        report["nodes"][nid] = {
            "queries": base["queries"],
            "videos": [
                {"id": v["videoId"], "title": v["title"], "channel": v["channel"]}
                for v in videos[:2]
            ],
        }
        print(f"OK {nid} → {len(videos[:2])} videos")

    payload = {
        "version": 2,
        "ciclo": 0,
        "sectionId": "foundations",
        "schema": ["summary", "learn", "example", "jobBridge", "check", "videos", "reads"],
        "nodes": nodes,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT} ({len(nodes)} nodes)")
    print(f"Wrote {REPORT}")


if __name__ == "__main__":
    main()
