#!/usr/bin/env python3
"""Regenera GRADE-SI.md a partir da árvore de SI, da Grade e da ponte Grok."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUEST = ROOT.parent
TREE = json.loads((ROOT / "data" / "roadmaps" / "information-systems-m21g9.json").read_text(encoding="utf-8"))
GRADE = json.loads((ROOT / "data" / "grade-map.json").read_text(encoding="utf-8"))
GROK = json.loads((ROOT / "data" / "grok-bridge.json").read_text(encoding="utf-8"))

TRACKS = [
    ("python", "Python", "https://roadmap.sh/python"),
    ("sql", "SQL", "https://roadmap.sh/sql"),
    ("javascript", "JavaScript", "https://roadmap.sh/javascript"),
    ("git-github", "Git e GitHub", "https://roadmap.sh/git-github"),
    ("datastructures-and-algorithms", "Estruturas de dados e algoritmos", "https://roadmap.sh/datastructures-and-algorithms"),
    ("java", "Java", "https://roadmap.sh/java"),
    ("docker", "Docker", "https://roadmap.sh/docker"),
    ("kubernetes", "Kubernetes", "https://roadmap.sh/kubernetes"),
    ("mongodb", "MongoDB", "https://roadmap.sh/mongodb"),
    ("ai-engineer", "AI Engineer", "https://roadmap.sh/ai-engineer"),
    ("computer-science", "Computer Science", "https://roadmap.sh/computer-science"),
    ("linux", "Linux", "https://roadmap.sh/linux"),
    ("qa", "QA", "https://roadmap.sh/qa"),
    ("cyber-security", "Cyber Security", "https://roadmap.sh/cyber-security"),
    ("terraform", "Terraform", "https://roadmap.sh/terraform"),
    ("data-analyst", "Data Analyst", "https://roadmap.sh/data-analyst"),
    ("bi-analyst", "BI Analyst", "https://roadmap.sh/bi-analyst"),
    ("ai-data-scientist", "AI and Data Scientist", "https://roadmap.sh/ai-data-scientist"),
    ("machine-learning", "Machine Learning", "https://roadmap.sh/machine-learning"),
    ("technical-writer", "Technical Writer", "https://roadmap.sh/technical-writer"),
]


def journey_sections():
    secs = list(TREE.get("sections") or [])
    grok = {
        "id": "grok-bridge",
        "title": "Grok Build",
        "topics": [
            {
                "id": "grok-bridge-core",
                "title": "Ponte Ciclo 0",
                "children": [{"id": s["id"], "title": s["title"]} for s in GROK.get("steps") or []],
            }
        ],
    }
    out = []
    inserted = False
    for sec in secs:
        out.append(sec)
        if sec.get("id") == "foundations":
            out.append(grok)
            inserted = True
    if not inserted:
        out.insert(0, grok)
    return out


def index_tree(sections):
    by_topic = {}
    by_lesson = {}
    by_section_title = {}
    for sec in sections:
        by_section_title[sec["title"]] = sec
        for topic in sec.get("topics") or []:
            by_topic[topic["id"]] = (sec, topic)
            for child in topic.get("children") or []:
                by_lesson[child["id"]] = (sec, topic, child)
    return by_topic, by_lesson, by_section_title


def lessons_for(disc, by_topic, by_lesson, by_section_title):
    rows = []
    seen = set()

    def push(sec, topic, child):
        if child["id"] in seen:
            return
        seen.add(child["id"])
        rows.append((sec, topic, child))

    topic_ids = disc.get("siTopics") or []
    lesson_ids = disc.get("siLessons") or []
    section_titles = disc.get("siSections") or []
    if topic_ids or lesson_ids:
        for tid in topic_ids:
            hit = by_topic.get(tid)
            if not hit:
                continue
            sec, topic = hit
            for child in topic.get("children") or []:
                push(sec, topic, child)
        for lid in lesson_ids:
            hit = by_lesson.get(lid)
            if hit:
                push(*hit)
        return rows
    for title in section_titles:
        sec = by_section_title.get(title)
        if not sec:
            continue
        for topic in sec.get("topics") or []:
            for child in topic.get("children") or []:
                push(sec, topic, child)
    return rows


def main() -> None:
    sections = journey_sections()
    by_topic, by_lesson, by_section_title = index_tree(sections)
    si_sections = [s for s in TREE.get("sections") or []]
    si_topics = sum(len(s.get("topics") or []) for s in si_sections)
    si_lessons = sum(len(t.get("children") or []) for s in si_sections for t in s.get("topics") or [])
    grok_n = len(GROK.get("steps") or [])
    modules = GRADE.get("modules") or []
    disciplines = [d for m in modules for d in m.get("disciplines") or []]

    lines = [
        "# Grade de Sistemas de Informação e organização do estudo",
        "",
        "Este arquivo serve para comparar a grade da faculdade com o que o Study Quest cobre.",
        "",
        "A ordem de estudo **não** segue a grade. A trilha segue o roadmap de Information Systems e, depois de Foundations, a ponte Grok Build. A aba **Grade** é só um checklist: mostra quais aulas de SI entram em cada disciplina.",
        "",
        "Uma aula conta como feita na Grade quando foi concluída e o quiz da aula foi acertado. Quando a trilha de SI não cobre a disciplina, a linha fica como lacuna. A média usa só as disciplinas que têm aulas ligadas.",
        "",
        "## Como o estudo está organizado",
        "",
        "| Nível | O que é |",
        "|-------|---------|",
        "| Trilha | Sistemas de Informação + ponte Grok Build |",
        "| Seção | Bloco grande da trilha, por exemplo Foundations |",
        "| Módulo | Grupo de aulas dentro da seção, por exemplo Core Concepts |",
        "| Aula | Um conceito, com resumo, vídeo, leitura e quiz |",
        "| Quiz do módulo | 3 perguntas; precisa acertar as 3 |",
        "| Desafio | Depois das aulas e quizzes da seção |",
        "| Grade | Módulos da faculdade → disciplinas → aulas de SI ligadas a cada disciplina |",
        "",
        "Cidadania e Responsabilidade Social, Estudos Socioantropológicos, Raciocínio Lógico, Leitura e Produção de Textos e LGPD — texto da lei são seções opcionais da trilha e cobrem disciplinas da grade. Elas ficam depois de Advanced Topics, nesta ordem, e abrem quando a seção anterior já tem aulas, quizzes e desafio validados. Elas não entram na conta da Trilha 0 nem no anel de progresso.",
        "",
        "## Trilha de estudo",
        "",
        "Ordem das seções:",
        "",
    ]
    for i, sec in enumerate(sections, 1):
        lines.append(f"{i}. {sec['title']}")
    lines.append("")

    for sec in sections:
        topics = sec.get("topics") or []
        n = sum(len(t.get("children") or []) for t in topics)
        mark = " · opcional" if sec.get("optional") else ""
        lines.append(f"### {sec['title']}{mark}")
        lines.append("")
        lines.append(f"{len(topics)} módulos · {n} aulas")
        lines.append("")
        for i, topic in enumerate(topics, 1):
            lines.append(f"#### {i}. {topic['title']}")
            lines.append("")
            for child in topic.get("children") or []:
                lines.append(f"- {child['title']}")
            lines.append("")

    lines.extend(
        [
            "## Grade da faculdade",
            "",
            "Cada disciplina lista as aulas de SI usadas para medir a cobertura. O nome da disciplina é o da grade. As aulas são as da trilha. Se a SI não cobre o conteúdo, a disciplina aparece como lacuna, com o que falta. Trilha futura do roadmap.sh fica registrada, sem aula emprestada.",
            "",
            "Data mining e Data Mining são disciplinas distintas, em módulos diferentes. As duas Inteligência Artificial também são disciplinas distintas. O nome se repete; a linha da grade não se une.",
            "",
        ]
    )

    lesson_to_discs: dict[str, list[str]] = {}
    for mod in modules:
        lines.append(f"### {mod['name']}")
        lines.append("")
        for disc in mod.get("disciplines") or []:
            lines.append(f"#### {disc['name']}")
            lines.append("")
            rows = lessons_for(disc, by_topic, by_lesson, by_section_title)
            gap = disc.get("gap") or ""
            if not rows:
                lines.append("Lacuna. Nenhuma aula da trilha de SI cobre esta disciplina.")
                lines.append("")
                if gap:
                    lines.append(f"Lacuna: {gap}")
                    lines.append("")
                if disc.get("futureTrack"):
                    lines.append(f"Trilha futura no roadmap.sh: `{disc['futureTrack']}`.")
                    lines.append("")
                continue
            lines.append(f"{len(rows)} aulas ligadas.")
            lines.append("")
            if gap:
                lines.append(f"Lacuna: {gap}")
                lines.append("")
            if disc.get("futureTrack"):
                lines.append(f"Trilha futura no roadmap.sh: `{disc['futureTrack']}`.")
                lines.append("")
            current = None
            for sec, topic, child in rows:
                key = (sec["title"], topic["title"])
                if key != current:
                    if current is not None:
                        lines.append("")
                    lines.append(f"**{sec['title']} · {topic['title']}**")
                    lines.append("")
                    current = key
                lines.append(f"- {child['title']}")
                lesson_to_discs.setdefault(child["id"], []).append(disc["name"])
            lines.append("")

    shared = [(lid, names) for lid, names in lesson_to_discs.items() if len(set(names)) > 1]
    if shared:
        lines.append("## Aulas que entram em mais de uma disciplina")
        lines.append("")
        for lid, names in shared:
            sec, topic, child = by_lesson[lid]
            uniq = []
            for name in names:
                if name not in uniq:
                    uniq.append(name)
            lines.append(f"- {child['title']} ({sec['title']} · {topic['title']}): {', '.join(uniq)}")
        lines.append("")

    lines.extend(
        [
            "## Trilhas futuras do roadmap.sh",
            "",
            "O que a grade pede e a SI não ensina não entra como aula emprestada. Depois da Trilha 0, essas trilhas podem ser montadas a partir do roadmap.sh, com a barra de `roadmap-quest/AGENTS.md` e `roadmap-quest/LESSON-QUALITY.md`. A SI não é sobrescrita.",
            "",
        ]
    )
    for _slug, title, url in TRACKS:
        lines.append(f"- {title}: `{url}`")
    lines.extend(
        [
            "",
            "A lista oficial foi conferida na API `https://roadmap.sh/api/v1-list-official-roadmaps`. Technical Writer cobre escrita técnica, não a disciplina inteira de Leitura e Produção de Textos. Raciocínio Lógico formal e o texto da LGPD entram como seções da própria trilha de SI, porque a API oficial não tem esses mapas.",
            "",
            "Essas trilhas ainda não fazem parte do estudo atual.",
            "",
            "## Para conferir com a grade da faculdade",
            "",
            "- O nome do módulo da faculdade está igual ao da ementa?",
            "- O nome da disciplina está igual?",
            "- As aulas ligadas cobrem o conteúdo da disciplina, ou falta algum tema da ementa?",
            "- Alguma aula ligada não pertence àquela disciplina?",
            "- Cidadania, Estudos Socioantropológicos, Leitura e Produção de Textos, Raciocínio Lógico e LGPD batem com as disciplinas do curso?",
            "- Grok Build fica fora da grade, como ferramenta de estudo.",
            "",
            f"Totais: {len(si_sections)} seções de SI, {si_topics} módulos de SI, {si_lessons} aulas de SI, {grok_n} aulas Grok, {len(modules)} módulos da faculdade, {len(disciplines)} disciplinas.",
            "",
        ]
    )
    out = QUEST / "GRADE-SI.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("wrote", out, "si", si_lessons, "sections", len(si_sections))


if __name__ == "__main__":
    main()
