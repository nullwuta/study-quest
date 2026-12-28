#!/usr/bin/env python3
"""Smoke-test: run sync_roadmap and print Foundations leaf count."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sync_roadmap import SI_SLUG, count_leaves, sync_si  # noqa: E402


def main() -> None:
    tree = sync_si()
    path = ROOT / "data" / "roadmaps" / f"{SI_SLUG}.json"
    assert path.exists(), path
    foundations = tree["sections"][0]
    leaves = sum(len(t["children"]) for t in foundations["topics"])
    print(json.dumps({"foundationsLeaves": leaves, "totalLeaves": count_leaves(tree)}, indent=2))


if __name__ == "__main__":
    main()
