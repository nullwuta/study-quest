#!/usr/bin/env python3
"""Amplia data/video-bank.json com buscas yt-dlp por tema (sem OAuth)."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sync"))
from search_videos import BANK_PATH, load_json, save_json, search_with_cache  # noqa: E402

QUERIES = [
    ("data information knowledge DIKW explained", ["data", "information", "knowledge", "dikw", "foundations"]),
    ("information system components hardware software people", ["components", "hardware", "software", "people", "foundations"]),
    ("open vs closed systems explained", ["open", "closed", "systems", "foundations"]),
    ("transaction processing system TPS explained", ["tps", "transaction", "types"]),
    ("management information system MIS explained", ["mis", "types", "management"]),
    ("decision support system DSS explained", ["dss", "decision", "analytics"]),
    ("enterprise systems ERP CRM overview", ["erp", "crm", "enterprise"]),
    ("sociotechnical systems explained", ["sociotechnical", "people", "organization"]),
    ("business process mapping tutorial", ["process", "mapping", "organizational", "workflow"]),
    ("organizational structure types explained", ["organization", "structure", "stakeholders"]),
    ("porter value chain explained", ["value", "chain", "strategy", "competitive"]),
    ("database basics explained beginners", ["database", "data-management", "sql"]),
    ("data modeling ERD tutorial", ["modeling", "erd", "data-management"]),
    ("ETL pipeline explained", ["etl", "integration", "data-management"]),
    ("data quality dimensions explained", ["quality", "governance", "data-management"]),
    ("systems analysis and design overview", ["analysis", "requirements", "systems-analysis"]),
    ("requirements elicitation techniques", ["requirements", "elicitation", "systems-analysis"]),
    ("UML use case diagram tutorial", ["usecase", "uml", "systems-analysis"]),
    ("data flow diagram DFD explained", ["dfd", "flow", "systems-analysis"]),
    ("system design basics for beginners", ["design", "architecture", "system-design"]),
    ("software architecture patterns explained", ["architecture", "patterns", "system-design"]),
    ("REST API design best practices", ["api", "interface", "system-design", "software"]),
    ("git and github tutorial beginners", ["git", "version", "software-development"]),
    ("agile vs waterfall methodology", ["agile", "waterfall", "sdlc", "project"]),
    ("CI CD pipeline explained simply", ["cicd", "devops", "software-development"]),
    ("unit testing explained beginners", ["testing", "qa", "software-development"]),
    ("cloud computing explained iaas paas saas", ["cloud", "infrastructure", "iaas"]),
    ("docker containers explained", ["docker", "containers", "infrastructure"]),
    ("computer networking basics explained", ["networks", "infrastructure", "tcp"]),
    ("DNS explained simply", ["dns", "networks", "infrastructure"]),
    ("cybersecurity basics CIA triad", ["security", "cia", "privacy"]),
    ("encryption explained simply", ["encryption", "cryptography", "security"]),
    ("OWASP top 10 explained", ["owasp", "web", "security"]),
    ("GDPR privacy explained", ["gdpr", "privacy", "compliance"]),
    ("identity and access management IAM", ["iam", "access", "security"]),
    ("ERP system explained", ["erp", "enterprise"]),
    ("CRM system explained", ["crm", "enterprise"]),
    ("business intelligence BI explained", ["bi", "analytics", "reporting"]),
    ("data warehouse concepts explained", ["warehouse", "analytics", "etl"]),
    ("OLAP vs OLTP explained", ["olap", "oltp", "analytics"]),
    ("KPI vs metrics explained", ["kpi", "metrics", "analytics", "project"]),
    ("project management basics explained", ["project", "pmbok", "management"]),
    ("ITIL service management overview", ["itil", "service", "operations"]),
    ("change management ITIL explained", ["change", "service", "implementation"]),
    ("risk management project basics", ["risk", "project", "governance"]),
    ("scrum framework explained", ["scrum", "agile", "project"]),
    ("SLA service level agreement explained", ["sla", "service", "operations"]),
    ("devops culture explained", ["devops", "implementation", "operations"]),
    ("blue green deployment explained", ["deployment", "release", "implementation"]),
    ("monitoring observability explained", ["monitoring", "observability", "operations"]),
    ("incident management ITIL", ["incident", "operations", "service"]),
    ("disaster recovery backup explained", ["dr", "backup", "operations"]),
    ("IT governance COBIT overview", ["governance", "cobit", "strategy"]),
    ("IT business alignment strategy", ["strategy", "alignment", "governance"]),
    ("digital transformation explained", ["digital", "transformation", "strategy"]),
    ("AI in business information systems", ["ai", "advanced", "analytics"]),
    ("IoT internet of things business", ["iot", "advanced", "infrastructure"]),
    ("blockchain explained simply", ["blockchain", "advanced"]),
    ("ethics in information technology", ["ethics", "governance", "privacy"]),
    ("knowledge management systems explained", ["knowledge", "enterprise"]),
    ("prompt engineering for developers", ["prompt", "grok", "ai", "agents"]),
    ("how to use AI coding assistants", ["coding", "agents", "grok"]),
    ("feedback loops systems thinking", ["feedback", "systems", "foundations"]),
    ("system boundary scope explained", ["boundaries", "scope", "foundations"]),
    ("normalization database explained", ["normalization", "database", "data-management"]),
    ("master data management MDM", ["mdm", "master", "data-management"]),
    ("feasibility study SDLC", ["feasibility", "sdlc", "systems-analysis"]),
    ("UI UX design principles beginners", ["ui", "ux", "system-design"]),
    ("virtualization vs containerization", ["virtualization", "vm", "infrastructure"]),
    ("kubernetes explained simply", ["kubernetes", "orchestration", "infrastructure"]),
]


def main() -> None:
    bank = load_json(BANK_PATH, {"version": 1, "videos": []})
    by_id = {v["videoId"]: v for v in bank.get("videos") or [] if v.get("videoId")}
    added = 0
    for i, (query, tags) in enumerate(QUERIES, 1):
        print(f"[{i}/{len(QUERIES)}] {query}")
        results = search_with_cache(query, n=10)
        for r in results[:6]:
            vid = r["videoId"]
            if vid in by_id:
                # merge tags
                old = set(by_id[vid].get("tags") or [])
                by_id[vid]["tags"] = sorted(old | set(tags))
                continue
            by_id[vid] = {
                "videoId": vid,
                "title": r["title"],
                "channel": r["channel"],
                "duration": r.get("duration") or "~10m",
                "url": r["url"],
                "tags": tags,
                "why": f"Bank via yt-dlp: {query}",
            }
            added += 1
        time.sleep(0.4)
    bank["videos"] = list(by_id.values())
    bank["version"] = 2
    save_json(BANK_PATH, bank)
    print(f"Bank: {len(bank['videos'])} videos (+{added} new) → {BANK_PATH}")


if __name__ == "__main__":
    main()
