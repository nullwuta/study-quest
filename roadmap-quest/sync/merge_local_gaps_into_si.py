#!/usr/bin/env python3
"""Coloca Lógica, Textos e LGPD dentro da trilha de SI, sem apagar as aulas atuais."""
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

# Ordem em Estudos e no pedido: Lógica, Textos, LGPD.
SUBJECTS = [
    {
        "studyId": "raciocinio-logico",
        "sectionId": "raciocinio-logico",
        "title": "Raciocínio Lógico",
        "gradeId": "raciocinio-logico",
        "link": "section",
    },
    {
        "studyId": "leitura-producao-textos",
        "sectionId": "leitura-producao-textos",
        "title": "Leitura e Produção de Textos",
        "gradeId": "leitura-producao-textos",
        "link": "section",
    },
    {
        "studyId": "lgpd-texto",
        "sectionId": "lgpd-texto",
        "title": "LGPD — texto da lei",
        "gradeId": "direito-etica",
        "link": "lessons",
    },
]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def lesson_ids(tree: dict) -> list[str]:
    ids = []
    for sec in tree.get("sections") or []:
        for topic in sec.get("topics") or []:
            for child in topic.get("children") or []:
                ids.append(child["id"])
    return ids


def main() -> None:
    tree = load(TREE)
    topics = load(TOPICS)
    quizzes = load(QUIZZES)
    projects = load(PROJECTS)
    existing_sections = {sec["id"] for sec in tree.get("sections") or []}
    existing_projects = {p["id"] for p in projects.get("projects") or []}
    merged_lessons: dict[str, list[str]] = {}

    for subject in SUBJECTS:
        folder = ROOT / "data" / "studies" / subject["studyId"]
        already = subject["sectionId"] in existing_sections and any(
            isinstance(node, dict) and node.get("sectionId") == subject["sectionId"]
            for node in (topics.get("nodes") or {}).values()
        )
        src_tree = None
        if (folder / "tree.json").exists():
            src_tree = load(folder / "tree.json")
            merged_lessons[subject["sectionId"]] = lesson_ids(src_tree)
        if already:
            continue
        if src_tree is None:
            raise SystemExit(f"Falta a pasta {folder} para montar a seção {subject['title']}.")
        src_topics = load(folder / "topics.json")
        src_quizzes = load(folder / "quizzes.json")
        src_projects = load(folder / "projects.json")
        blocks = []
        for sec in src_tree.get("sections") or []:
            for topic in sec.get("topics") or []:
                blocks.append(topic)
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
            existing_sections.add(subject["sectionId"])
        for node_id, node in (src_topics.get("nodes") or {}).items():
            if node_id in topics["nodes"] and topics["nodes"][node_id].get("sectionId") not in {
                None,
                subject["sectionId"],
                node.get("sectionId"),
            }:
                raise SystemExit(f"Aula {node_id} já existe na SI com outro bloco.")
            merged = dict(node)
            merged["sectionId"] = subject["sectionId"]
            topics["nodes"][node_id] = merged
        quizzes.setdefault("questions", {}).update(src_quizzes.get("questions") or {})
        quizzes.setdefault("topics", {}).update(src_quizzes.get("topics") or {})
        for proj in src_projects.get("projects") or []:
            item = dict(proj)
            item["afterSectionId"] = subject["sectionId"]
            if item["id"] in existing_projects:
                for i, old in enumerate(projects["projects"]):
                    if old["id"] == item["id"]:
                        projects["projects"][i] = item
                        break
            else:
                projects["projects"].append(item)
                existing_projects.add(item["id"])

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
    grade["version"] = 4
    grade["note"] = (
        "Grade da faculdade como cobertura opcional. A disciplina só lista aulas de SI "
        "que cobrem aquele conteúdo. Leitura e Produção de Textos, Raciocínio Lógico e o "
        "texto da LGPD entram como seções da trilha de SI."
    )
    by_grade = {s["gradeId"]: s for s in SUBJECTS}
    for mod in grade.get("modules") or []:
        for disc in mod.get("disciplines") or []:
            subject = by_grade.get(disc.get("id"))
            if not subject:
                continue
            disc["skip"] = False
            if subject["link"] == "section":
                disc["siSections"] = [subject["title"]]
                disc.pop("siTopics", None)
                disc.pop("siLessons", None)
                disc.pop("gap", None)
            else:
                lessons = merged_lessons.get(subject["sectionId"]) or []
                current = list(disc.get("siLessons") or [])
                for lid in lessons:
                    if lid not in current:
                        current.append(lid)
                disc["siLessons"] = current
                disc.pop("siSections", None)
                disc.pop("gap", None)
    save(GRADE, grade)
    print(
        "merged",
        len(topics["nodes"]),
        "nodes",
        len(quizzes["questions"]),
        "quizzes",
        len(projects["projects"]),
        "projects",
    )


if __name__ == "__main__":
    main()
