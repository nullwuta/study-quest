#!/usr/bin/env python3
"""Coloca Cidadania e Socioantropologia dentro da trilha de SI, sem apagar as aulas atuais."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "data" / "roadmaps" / "information-systems-m21g9.json"
TOPICS = ROOT / "data" / "si-topics.json"
QUIZZES = ROOT / "data" / "si-quizzes.json"
PROJECTS = ROOT / "data" / "projects.json"
REGISTRY = ROOT / "data" / "studies.json"
GRADE = ROOT / "data" / "grade-map.json"

SUBJECTS = [
    {
        "studyId": "cidadania-responsabilidade",
        "sectionId": "cidadania-responsabilidade",
        "title": "Cidadania e Responsabilidade Social",
    },
    {
        "studyId": "estudos-socioantropologicos",
        "sectionId": "estudos-socioantropologicos",
        "title": "Estudos Socioantropológicos",
    },
]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def section_project(section_id: str, title: str, lessons: list[dict]) -> dict:
    anchors = [lesson["title"] for lesson in lessons[:6]]
    example = lessons[0].get("example") or title
    return {
        "id": "proj-" + section_id,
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


def main() -> None:
    tree = load(TREE)
    topics = load(TOPICS)
    quizzes = load(QUIZZES)
    projects = load(PROJECTS)
    existing_sections = {sec["id"] for sec in tree.get("sections") or []}
    existing_projects = {p["id"] for p in projects.get("projects") or []}

    for subject in SUBJECTS:
        folder = ROOT / "data" / "studies" / subject["studyId"]
        already = subject["sectionId"] in existing_sections and any(
            isinstance(node, dict) and node.get("sectionId") == subject["sectionId"]
            for node in (topics.get("nodes") or {}).values()
        )
        if already:
            # As aulas já vivem na trilha de SI. Pastas antigas, se ainda existirem, não sobrescrevem.
            continue
        if not (folder / "tree.json").exists():
            raise SystemExit(
                f"Faltam as seções de {subject['title']} na trilha de SI e a pasta {folder} não existe."
            )
        src_tree = load(folder / "tree.json")
        src_topics = load(folder / "topics.json")
        src_quizzes = load(folder / "quizzes.json")
        blocks = []
        lessons = []
        for sec in src_tree.get("sections") or []:
            for topic in sec.get("topics") or []:
                blocks.append(topic)
                for child in topic.get("children") or []:
                    lessons.append(src_topics["nodes"][child["id"]])
        if subject["sectionId"] not in existing_sections:
            tree["sections"].append(
                {
                    "id": subject["sectionId"],
                    "title": subject["title"],
                    "optional": True,
                    "unlockedByDefault": True,
                    "topics": blocks,
                }
            )
        for node_id, node in (src_topics.get("nodes") or {}).items():
            merged = dict(node)
            merged["sectionId"] = subject["sectionId"]
            topics["nodes"][node_id] = merged
        quizzes.setdefault("questions", {}).update(src_quizzes.get("questions") or {})
        quizzes.setdefault("topics", {}).update(src_quizzes.get("topics") or {})
        proj = section_project(subject["sectionId"], subject["title"], lessons)
        if proj["id"] not in existing_projects:
            projects["projects"].append(proj)

    save(TREE, tree)
    save(TOPICS, topics)
    save(QUIZZES, quizzes)
    save(PROJECTS, projects)

    registry = load(REGISTRY)
    registry["studies"] = [
        s for s in registry.get("studies") or [] if s.get("id") == "information-systems"
    ]
    save(REGISTRY, registry)

    grade = load(GRADE)
    grade["note"] = (
        "Grade da faculdade como cobertura opcional — não define a ordem de estudo. "
        "Cidadania e Estudos Socioantropológicos ficam em seções da trilha de SI."
    )
    for mod in grade.get("modules") or []:
        for disc in mod.get("disciplines") or []:
            if disc.get("id") == "cidadania-responsabilidade":
                disc["skip"] = False
                disc["siSections"] = ["Cidadania e Responsabilidade Social"]
                disc.pop("studyId", None)
                disc.pop("leafCount", None)
            if disc.get("id") == "estudos-socioantropologicos":
                disc["skip"] = False
                disc["siSections"] = ["Estudos Socioantropológicos"]
                disc.pop("studyId", None)
                disc.pop("leafCount", None)
    save(GRADE, grade)
    print("merged", len(topics["nodes"]), "nodes", len(quizzes["questions"]), "quizzes")


if __name__ == "__main__":
    main()
