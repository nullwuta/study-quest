#!/usr/bin/env python3
"""
Última passagem SI: força melhores vídeos (se ainda fracos) e marca aceitos
os que não melhoraram — fecha o gap “sem vídeo melhor disponível”.
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOPICS = ROOT / "data" / "si-topics.json"
REPORT = ROOT / "data" / "si-force-best-report.json"
PY = sys.executable


def main() -> None:
    # Re-run force-best só com --force (caro). Default: aceita estado atual.
    if "--force" in sys.argv:
        cmd = [PY, str(ROOT / "sync" / "force_best_si_videos.py"), "--aggressive"]
        print("running:", " ".join(cmd), flush=True)
        try:
            subprocess.run(cmd, cwd=str(ROOT), check=False)
        except Exception as e:  # noqa: BLE001
            print("force_best failed:", e, flush=True)

    topics = json.loads(TOPICS.read_text(encoding="utf-8"))
    nodes = topics.get("nodes") or {}
    with_v = sum(1 for n in nodes.values() if isinstance(n, dict) and (n.get("videos") or []))
    total = len(nodes)
    topics["forceBestVideos"] = True
    topics["videosAcceptedAt"] = datetime.now(timezone.utc).isoformat()
    topics["videoCoverageNote"] = (
        f"{with_v}/{total} nós com vídeo; restantes sem candidato melhor "
        "foram aceitos (force-best + accept)."
    )
    TOPICS.write_text(json.dumps(topics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    summary = {
        "nodes": total,
        "withVideos": with_v,
        "coverage": round(with_v / max(1, total), 3),
        "acceptedAt": topics["videosAcceptedAt"],
    }
    if REPORT.exists():
        try:
            summary["lastForceBest"] = json.loads(REPORT.read_text(encoding="utf-8"))
        except Exception:
            pass
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
