#!/usr/bin/env python3
"""Audita copy de aula: molde genérico, IDs faltando, exemplos repetidos."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOPICS = ROOT / "data" / "si-topics.json"
COPY_DIR = ROOT / "data" / "si-lesson-copy"
SKIP_SECTIONS = {
    "cidadania-responsabilidade",
    "estudos-socioantropologicos",
    "raciocinio-logico",
    "leitura-producao-textos",
    "lgpd-texto",
}

MOLDS = (
    "leve o caso",
    "antes da ferramenta",
    "só então escolhe a ferramenta",
    "fato do caso da aula",
    "termos-âncora",
    "você responde isso no caso",
    "muda o trabalho em",
    "não é só rótulo",
    "existe para separar fato",
    "existe para ligar o conceito",
    "no caso da aula, o que muda na decisão",
    "definir ",
)


def blob(node: dict) -> str:
    parts = [
        node.get("summary") or "",
        node.get("example") or "",
        node.get("jobBridge") or "",
        node.get("check") or "",
        " ".join(node.get("learn") or []),
    ]
    quiz = node.get("quiz") or {}
    parts.append(quiz.get("prompt") or "")
    parts.append(quiz.get("correct") or "")
    parts.append(quiz.get("explain") or "")
    parts.extend(quiz.get("wrong") or [])
    return " ".join(parts).lower()


def main() -> None:
    topics = json.loads(TOPICS.read_text(encoding="utf-8"))["nodes"]
    expected = {
        nid
        for nid, node in topics.items()
        if (node.get("sectionId") or "") not in SKIP_SECTIONS
    }
    found: dict[str, dict] = {}
    files = sorted(COPY_DIR.glob("*.json"))
    problems: list[str] = []
    examples: dict[str, list[str]] = defaultdict(list)
    summaries: dict[str, list[str]] = defaultdict(list)
    starts: Counter[str] = Counter()

    for path in files:
        pack = json.loads(path.read_text(encoding="utf-8"))
        nodes = pack.get("nodes") or {}
        for nid, node in nodes.items():
            if nid in found:
                problems.append(f"duplicate {nid} in {path.name}")
            found[nid] = node
            for field in ("summary", "example", "jobBridge", "check"):
                if not str(node.get(field) or "").strip():
                    problems.append(f"{nid}: missing {field}")
            learn = node.get("learn") or []
            if len(learn) != 3:
                problems.append(f"{nid}: learn has {len(learn)}")
            quiz = node.get("quiz") or {}
            wrong = quiz.get("wrong") or []
            if not quiz.get("prompt") or not quiz.get("correct") or len(wrong) != 3:
                problems.append(f"{nid}: quiz incomplete")
            if quiz.get("correct") and quiz.get("correct") == (node.get("summary") or ""):
                problems.append(f"{nid}: quiz copies summary")
            text = blob(node)
            for mold in MOLDS:
                if mold in text:
                    # "definir " is too broad if it appears inside a real sentence; flag only learn molds
                    if mold == "definir ":
                        generic = {
                            "definir o conceito",
                            "definir o tópico",
                            "definir o topico",
                            f"definir {(node.get('title') or '').strip().lower()}",
                        }
                        if not any(str(x).strip().lower().rstrip(".") in generic for x in learn):
                            continue
                    problems.append(f"{nid}: mold '{mold}'")
            if re.search(r"\b(the|and|is a|refers to)\b", (node.get("summary") or "").lower()):
                # English dump heuristic: many English function words
                eng = len(re.findall(r"\b(the|and|is|of|to|in|that|which)\b", node.get("summary") or "", flags=re.I))
                if eng >= 4:
                    problems.append(f"{nid}: summary looks English")
            ex = re.sub(r"\s+", " ", (node.get("example") or "").strip())
            examples[ex].append(nid)
            sm = re.sub(r"\s+", " ", (node.get("summary") or "").strip())
            summaries[sm].append(nid)
            start = " ".join(ex.split()[:8]).lower()
            starts[start] += 1
            if len(node.get("summary") or "") < 80:
                problems.append(f"{nid}: summary too short")
            if len(node.get("example") or "") < 40:
                problems.append(f"{nid}: example too short")

    missing = sorted(expected - set(found))
    extra = sorted(set(found) - expected)
    repeated_ex = {k: v for k, v in examples.items() if len(v) > 1}
    repeated_sm = {k: v for k, v in summaries.items() if len(v) > 1}
    repeated_starts = {k: n for k, n in starts.items() if n >= 3}

    report = {
        "files": [p.name for p in files],
        "expected": len(expected),
        "found": len(found),
        "missing": missing,
        "extra": extra,
        "problems": problems,
        "repeatedExamples": repeated_ex,
        "repeatedSummaries": repeated_sm,
        "repeatedExampleStarts": repeated_starts,
    }
    out = ROOT / "data" / "si-lesson-copy-audit.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "expected": len(expected),
                "found": len(found),
                "missing": len(missing),
                "extra": len(extra),
                "problems": len(problems),
                "repeatedExamples": len(repeated_ex),
                "repeatedSummaries": len(repeated_sm),
                "repeatedStarts": len(repeated_starts),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    if missing:
        print("MISSING", missing[:20])
    if problems:
        print("PROBLEMS sample:")
        for p in problems[:40]:
            print(" -", p)
    if repeated_starts:
        print("STARTS", list(repeated_starts.items())[:15])


if __name__ == "__main__":
    main()
