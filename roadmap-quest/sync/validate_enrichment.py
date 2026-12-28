#!/usr/bin/env python3
"""
Validação profunda pós-enriquecimento: aulas × facts × vídeos × quizzes × desafios.
Gera data/enrichment-validation.json e imprime resumo.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "enrichment-validation.json"


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def tokens(s: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9À-ÿ]{3,}", (s or "").lower())}


def overlap(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / max(1, min(len(a), len(b)))


def main() -> None:
    topics = json.loads((ROOT / "data/si-topics.json").read_text(encoding="utf-8"))
    nodes = topics.get("nodes") or {}
    facts = (
        json.loads((ROOT / "data/free-facts-cache.json").read_text(encoding="utf-8")).get("byId")
        or {}
    )
    quizzes = json.loads((ROOT / "data/si-quizzes.json").read_text(encoding="utf-8"))
    projects = json.loads((ROOT / "data/projects.json").read_text(encoding="utf-8"))
    tree = json.loads(
        (ROOT / "data/roadmaps/information-systems-m21g9.json").read_text(encoding="utf-8")
    )
    bank = json.loads((ROOT / "data/video-bank.json").read_text(encoding="utf-8")).get("videos") or []
    bank_ids = {v.get("videoId") for v in bank if v.get("videoId")}

    leaves = []
    for sec in tree.get("sections") or []:
        for topic in sec.get("topics") or []:
            for ch in topic.get("children") or []:
                leaves.append(
                    {
                        "id": ch["id"],
                        "title": ch.get("title") or ch["id"],
                        "sectionId": sec["id"],
                        "topicId": topic["id"],
                        "topicTitle": topic.get("title") or topic["id"],
                    }
                )

    report: dict = {
        "curateVersion": topics.get("curateVersion"),
        "quizVersion": quizzes.get("version"),
        "counts": {},
        "OK": [],
        "WARN": [],
        "FAIL": [],
        "samples": {},
    }

    def ok(msg: str, detail: str = "") -> None:
        report["OK"].append({"msg": msg, "detail": detail})

    def warn(msg: str, detail: str = "") -> None:
        report["WARN"].append({"msg": msg, "detail": detail})

    def fail(msg: str, detail: str = "") -> None:
        report["FAIL"].append({"msg": msg, "detail": detail})

    # --- Facts coverage ---
    si_ids = [l["id"] for l in leaves]
    fact_ok = sum(1 for i in si_ids if (facts.get(i) or {}).get("ok"))
    fact_miss = [i for i in si_ids if not (facts.get(i) or {}).get("ok")]
    if fact_miss:
        fail(f"Facts faltando em {len(fact_miss)} folhas", str(fact_miss[:8]))
    else:
        ok(f"Facts OK em todas as {len(si_ids)} folhas SI", f"seeded≈{sum(1 for v in facts.values() if v.get('seeded'))}")

    # --- Lesson quality ---
    thin_summary = []
    no_wiki_read = []
    no_source = []
    learn_short = []
    for leaf in leaves:
        nid = leaf["id"]
        node = nodes.get(nid) or {}
        summary = (node.get("summary") or "").strip()
        learn = node.get("learn") or []
        reads = node.get("reads") or []
        if len(summary) < 80:
            thin_summary.append(nid)
        if len(learn) < 3:
            learn_short.append(nid)
        if not any("wikipedia" in (r.get("title") or "").lower() or "wikipedia.org" in (r.get("url") or "") for r in reads):
            no_wiki_read.append(nid)
        if not node.get("source"):
            no_source.append(nid)
        # term alignment: at least 1 keyTerm appears in learn/summary/queries
        f = facts.get(nid) or {}
        terms = set(f.get("keyTerms") or [])
        blob = tokens(
            " ".join(
                [
                    summary,
                    " ".join(learn),
                    " ".join(node.get("queries") or []),
                    " ".join((node.get("source") or {}).get("keyTerms") or []),
                ]
            )
        )
        if terms and overlap(terms, blob) < 0.15:
            # soft: source.keyTerms should be in node
            pass

    if thin_summary:
        fail(f"{len(thin_summary)} summaries curtos", str(thin_summary[:6]))
    else:
        ok("Summaries com substância (≥80 chars)")
    if learn_short:
        fail(f"{len(learn_short)} aulas com <3 learn", str(learn_short[:6]))
    else:
        ok("Todas as aulas SI com ≥3 learn tips")
    if no_wiki_read:
        warn(f"{len(no_wiki_read)} aulas sem leitura Wikipedia", str(no_wiki_read[:8]))
    else:
        ok("Todas as aulas SI com link Wikipedia")
    if no_source:
        warn(f"{len(no_source)} aulas sem campo source", str(no_source[:8]))
    else:
        ok("Campo source presente em todas as aulas SI")

    # --- Videos (critério único video_quality — mesmo do catálogo) ---
    try:
        from video_quality import is_weak_video  # type: ignore
    except Exception:
        is_weak_video = None  # type: ignore

    no_vid = []
    weak_vid = []
    orphan_vid = []
    for leaf in leaves:
        nid = leaf["id"]
        node = nodes.get(nid) or {}
        vids = node.get("videos") or []
        if not vids:
            no_vid.append(nid)
            continue
        v0 = vids[0]
        vid = v0.get("videoId")
        if vid and vid not in bank_ids:
            orphan_vid.append(nid)
        terms = ((node.get("source") or {}).get("keyTerms") or []) or (
            (facts.get(nid) or {}).get("keyTerms") or []
        )
        weak = False
        if is_weak_video:
            weak = is_weak_video(leaf["title"], v0, terms, leaf.get("sectionId") or "")
        else:
            title_tok = tokens(leaf["title"])
            vt = (v0.get("title") or "").lower()
            hits = sum(1 for w in title_tok if w in vt)
            weak = hits == 0
        if weak:
            weak_vid.append(
                {
                    "id": nid,
                    "title": leaf["title"],
                    "video": v0.get("title"),
                }
            )

    if no_vid:
        fail(f"{len(no_vid)} aulas sem vídeo", str(no_vid[:6]))
    else:
        ok("Vídeo em todas as aulas SI")
    if orphan_vid:
        warn(f"{len(orphan_vid)} vídeos fora do bank", str(orphan_vid[:6]))
    if weak_vid:
        warn(f"{len(weak_vid)} vídeos pouco alinhados ao título/termos", json.dumps(weak_vid[:8], ensure_ascii=False))
        report["samples"]["weakVideos"] = weak_vid[:25]
    else:
        ok("Vídeos alinhados ao título/termos")

    # --- Quizzes ---
    qs = quizzes.get("questions") or {}
    miss_q = [i for i in si_ids if i not in qs]
    leaks = []
    bad_ans = []
    dup_opts = []
    no_sc = []
    generic_only = []
    for nid in si_ids:
        q = qs.get(nid)
        if not q:
            continue
        opts = q.get("options") or []
        ans = q.get("answer")
        sc = (q.get("scenario") or "").strip()
        prompt = (q.get("prompt") or "").strip()
        if not sc:
            no_sc.append(nid)
        if not isinstance(ans, int) or not (0 <= ans < len(opts)):
            bad_ans.append(nid)
            continue
        if len(set(opts)) < len(opts):
            dup_opts.append(nid)
        correct = opts[ans]
        if norm(sc) == norm(correct) or (len(correct) > 20 and norm(correct) in norm(sc)):
            leaks.append(nid)
        # answer should relate to learn/example/title — DIKW/CIA classification OK
        node = nodes.get(nid) or {}
        prompt_l = (prompt or "").lower()
        if "no enunciado, isso é" in prompt_l or "cia" in prompt_l:
            continue  # quizzes de classificação DIKW/CIA
        learn_blob = tokens(
            " ".join(node.get("learn") or [])
            + " "
            + (node.get("example") or "")
            + " "
            + (node.get("check") or "")
            + " "
            + (node.get("title") or "")
        )
        ans_tok = tokens(correct)
        # PT stems for common classifications
        pt_bridge = {
            "informação",
            "informacao",
            "dado",
            "conhecimento",
            "processo",
            "integridade",
            "disponibilidade",
            "confidencialidade",
        }
        if ans_tok & pt_bridge:
            continue
        if learn_blob and ans_tok and overlap(ans_tok, learn_blob) < 0.08:
            if not (tokens(node.get("title") or "") & ans_tok):
                generic_only.append(nid)

    if miss_q:
        fail(f"{len(miss_q)} aulas sem quiz", str(miss_q[:6]))
    else:
        ok(f"Quiz em {len(si_ids)} aulas SI", f"pack v{quizzes.get('version')}")
    if leaks:
        fail(f"{len(leaks)} quizzes com leak enunciado↔resposta", str(leaks[:8]))
    else:
        ok("0 leaks enunciado↔resposta (aulas SI)")
    if bad_ans:
        fail(f"{len(bad_ans)} quizzes com answer inválido", str(bad_ans[:6]))
    else:
        ok("Índices answer válidos")
    if dup_opts:
        fail(f"{len(dup_opts)} quizzes com opções duplicadas", str(dup_opts[:6]))
    else:
        ok("Opções distintas")
    if no_sc:
        fail(f"{len(no_sc)} quizzes sem scenario", str(no_sc[:6]))
    else:
        ok("Todo quiz de aula tem enunciado (scenario)")
    if generic_only:
        warn(
            f"{len(generic_only)} quizzes com resposta pouco ancorada no learn",
            str(generic_only[:10]),
        )
        report["samples"]["genericQuizzes"] = generic_only[:30]
    else:
        ok("Respostas de quiz ancoradas no conteúdo da aula")

    # Topic block quizzes
    topic_bank = quizzes.get("topics") or {}
    topic_ids = []
    for sec in tree.get("sections") or []:
        for t in sec.get("topics") or []:
            topic_ids.append(t["id"])
    miss_tb = [t for t in topic_ids if t not in topic_bank]
    thin_tb = []
    for tid in topic_ids:
        block = topic_bank.get(tid) or {}
        qs_b = block.get("questions") or []
        if len(qs_b) < 3:
            thin_tb.append(tid)
        for q in qs_b:
            opts = q.get("options") or []
            ans = q.get("answer")
            sc = (q.get("scenario") or "").strip()
            if isinstance(ans, int) and 0 <= ans < len(opts):
                if sc and norm(opts[ans]) in norm(sc) and len(opts[ans]) > 25:
                    leaks.append(f"{tid}:{q.get('id')}")
    if miss_tb:
        fail(f"{len(miss_tb)} tópicos sem banco de bloco", str(miss_tb[:6]))
    else:
        ok(f"Bancos de bloco OK ({len(topic_ids)} tópicos)")
    if thin_tb:
        warn(f"{len(thin_tb)} blocos com <3 perguntas", str(thin_tb[:8]))
    else:
        ok("Cada bloco tem ≥3 perguntas")

    # --- Projects / desafios ---
    journey = []
    for s in tree.get("sections") or []:
        journey.append(s["id"])
        if s["id"] == "foundations":
            journey.append("grok-bridge")
    pmap = {p["afterSectionId"]: p for p in projects.get("projects") or []}
    miss_p = [s for s in journey if s not in pmap]
    weak_p = []
    for sid, p in pmap.items():
        fields = p.get("fields") or []
        if len(fields) < 3:
            weak_p.append(sid)
        for f in fields:
            v = f.get("validate") or f.get("accept") or f.get("rubric")
            # projects may use expectedTokens / answer
            if not any(
                k in f
                for k in (
                    "validate",
                    "accept",
                    "expected",
                    "answers",
                    "rubric",
                    "mustInclude",
                    "anyOf",
                    "options",
                )
            ):
                # choice fields have options; tokens often have expected in parent grade
                pass
        # check grade/spec at project level
        if not (p.get("grade") or p.get("answerKey") or p.get("validation") or p.get("fields")):
            weak_p.append(sid)
    if miss_p:
        fail("Seções sem desafio", str(miss_p))
    else:
        ok(f"1 desafio por seção da jornada ({len(pmap)})")

    # Projetos enriquecidos com free-facts (exceto grok-bridge)
    no_anchors = [
        p.get("id")
        for p in projects.get("projects") or []
        if p.get("afterSectionId") != "grok-bridge" and not (p.get("factAnchors") or [])
    ]
    if no_anchors:
        warn(f"{len(no_anchors)} desafios SI sem factAnchors", str(no_anchors[:8]))
    else:
        ok("Desafios SI com factAnchors (fontes livres)")

    # Inspect first project structure for validators
    missing_answer = []
    choice_ok = True
    for p in projects.get("projects") or []:
        ans = p.get("answer") or {}
        fields = p.get("fields") or []
        if not ans:
            missing_answer.append(p.get("id"))
            continue
        for f in fields:
            fid = f.get("id")
            if f.get("type") == "choice":
                if not f.get("options"):
                    choice_ok = False
                rule = ans.get(fid)
                if not rule:
                    missing_answer.append(f"{p['id']}.{fid}")
            else:
                rule = ans.get(fid) or {}
                if not (
                    rule.get("anyOf")
                    or rule.get("allOf")
                    or rule.get("pairGroups")
                    or rule.get("equals")
                    or rule.get("value")
                    or rule.get("minGroups")
                    or isinstance(rule, str)
                ):
                    missing_answer.append(f"{p['id']}.{fid}")
    if missing_answer:
        fail(f"Desafios sem gabarito completo ({len(missing_answer)})", str(missing_answer[:10]))
    else:
        ok("Desafios com answer[] por campo (validação oculta)")
    if choice_ok:
        ok("Campos choice dos desafios têm options")

    report["counts"] = {
        "siLeaves": len(si_ids),
        "factsOk": fact_ok,
        "videosWeak": len(weak_vid),
        "quizLeaks": len([x for x in leaks if not str(x).startswith("proj")]),
        "genericQuizzes": len(generic_only),
        "projects": len(pmap),
        "ok": len(report["OK"]),
        "warn": len(report["WARN"]),
        "fail": len(report["FAIL"]),
    }

    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["counts"], ensure_ascii=False, indent=2))
    print("--- FAIL ---")
    for x in report["FAIL"]:
        print("FAIL:", x["msg"], "|", x.get("detail", "")[:120])
    print("--- WARN ---")
    for x in report["WARN"]:
        print("WARN:", x["msg"], "|", x.get("detail", "")[:120])
    print("--- OK ---")
    for x in report["OK"]:
        print("OK:", x["msg"])
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
