"""
Proxy helpers for roadmap.sh progress sync (unofficial API).
Token is never logged.
"""
from __future__ import annotations

import base64
import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
LEGACY_TOKEN_PATH = ROOT / "data" / ".roadmap-token"
TOKEN_PATH = Path.home() / ".studyquest" / "roadmap-token"
MAP_PATH = ROOT / "data" / "roadmap-id-map.json"
CATALOG_PATH = ROOT / "data" / "roadmap-catalog.json"
CATALOG_CACHE = ROOT / "data" / "roadmaps" / "catalog"
API_BASE = "https://roadmap.sh/api"
UA = "StudyQuest/1.0 (local sync bridge)"
_SLUG_RE = __import__("re").compile(r"^[a-z0-9][a-z0-9\-]{0,80}$")


def migrate_legacy_token() -> None:
    """Move o JWT para fora da pasta servida por HTTP."""
    if TOKEN_PATH.exists() or not LEGACY_TOKEN_PATH.exists():
        return
    raw = LEGACY_TOKEN_PATH.read_text(encoding="utf-8").strip()
    if raw:
        save_token(raw)
    try:
        LEGACY_TOKEN_PATH.unlink()
    except OSError:
        pass


def load_token() -> str | None:
    migrate_legacy_token()
    if not TOKEN_PATH.exists():
        return None
    raw = TOKEN_PATH.read_text(encoding="utf-8").strip()
    return raw or None


def save_token(token: str) -> None:
    TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_PATH.write_text(token.strip() + "\n", encoding="utf-8")
    try:
        TOKEN_PATH.chmod(0o600)
    except Exception:
        pass
    if LEGACY_TOKEN_PATH.exists():
        try:
            LEGACY_TOKEN_PATH.unlink()
        except OSError:
            pass


def clear_token() -> None:
    if TOKEN_PATH.exists():
        TOKEN_PATH.unlink()
    if LEGACY_TOKEN_PATH.exists():
        try:
            LEGACY_TOKEN_PATH.unlink()
        except OSError:
            pass


def safe_slug(slug: str) -> str:
    s = (slug or "").strip().lower()
    if not s or not _SLUG_RE.fullmatch(s):
        return ""
    return s


def decode_jwt_payload(token: str) -> dict[str, Any]:
    try:
        parts = token.split(".")
        if len(parts) < 2:
            return {}
        pad = "=" * (-len(parts[1]) % 4)
        data = base64.urlsafe_b64decode(parts[1] + pad)
        return json.loads(data.decode("utf-8"))
    except Exception:
        return {}


def load_map() -> dict[str, Any]:
    if not MAP_PATH.exists():
        return {"version": 1, "byQuestId": {}}
    return json.loads(MAP_PATH.read_text(encoding="utf-8"))


def status_payload() -> dict[str, Any]:
    token = load_token()
    if not token:
        return {"connected": False}
    claims = decode_jwt_payload(token)
    return {
        "connected": True,
        "email": claims.get("email"),
        "name": claims.get("name"),
        "userId": claims.get("id"),
    }


def api_request(
    method: str,
    path: str,
    token: str,
    query: dict[str, str] | None = None,
    body: dict[str, Any] | None = None,
) -> tuple[int, Any]:
    url = API_BASE + path
    if query:
        url += "?" + urllib.parse.urlencode(query)
    data = None
    headers = {
        "User-Agent": UA,
        "Accept": "application/json",
        "Authorization": f"Bearer {token}",
    }
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        try:
            err_body = e.read().decode("utf-8")
            parsed = json.loads(err_body) if err_body else {}
        except Exception:
            parsed = {"message": str(e.reason)}
        msg = parsed.get("message") or parsed.get("error") or e.reason
        return e.code, {"error": True, "status": e.code, "message": str(msg)}
    except Exception as e:
        return 0, {"error": True, "status": 0, "message": str(e)}


def fetch_resource_progress(token: str, resource_type: str, resource_id: str) -> dict[str, Any]:
    code, payload = api_request(
        "GET",
        "/v1-get-user-resource-progress",
        token,
        query={"resourceType": resource_type, "resourceId": resource_id},
    )
    if code != 200 or (isinstance(payload, dict) and payload.get("error")):
        return {
            "ok": False,
            "message": (payload or {}).get("message") or f"HTTP {code}",
            "done": [],
            "learning": [],
            "skipped": [],
        }
    return {
        "ok": True,
        "done": payload.get("done") or [],
        "learning": payload.get("learning") or [],
        "skipped": payload.get("skipped") or [],
    }


def update_progress(
    token: str,
    resource_type: str,
    resource_id: str,
    topic_id: str,
    progress: str,
) -> dict[str, Any]:
    code, payload = api_request(
        "POST",
        "/v1-update-resource-progress",
        token,
        body={
            "topicId": topic_id,
            "resourceType": resource_type,
            "resourceId": resource_id,
            "progress": progress,
        },
    )
    if code != 200 or (isinstance(payload, dict) and payload.get("error")):
        return {
            "ok": False,
            "message": (payload or {}).get("message") or f"HTTP {code}",
        }
    return {
        "ok": True,
        "done": payload.get("done") or [],
        "learning": payload.get("learning") or [],
        "skipped": payload.get("skipped") or [],
    }


def pull_mapped() -> dict[str, Any]:
    token = load_token()
    if not token:
        return {"ok": False, "message": "not connected", "questDone": [], "resources": {}}

    id_map = load_map()
    by_quest: dict[str, Any] = id_map.get("byQuestId") or {}
    resources_meta: dict[str, Any] = id_map.get("resources") or {}

    # Unique remote resources to fetch
    to_fetch: dict[str, tuple[str, str]] = {}
    for meta in by_quest.values():
        key = f"{meta['resourceType']}:{meta['resourceId']}"
        to_fetch[key] = (meta["resourceType"], meta["resourceId"])
    for rid, rmeta in resources_meta.items():
        key = f"{rmeta.get('resourceType', 'roadmap')}:{rid}"
        to_fetch[key] = (rmeta.get("resourceType", "roadmap"), rid)

    remote_by_resource: dict[str, Any] = {}
    errors: list[str] = []
    for key, (rtype, rid) in to_fetch.items():
        prog = fetch_resource_progress(token, rtype, rid)
        remote_by_resource[key] = prog
        if not prog.get("ok"):
            errors.append(f"{rid}: {prog.get('message')}")

    remote_done: set[str] = set()
    remote_learning: set[str] = set()
    for prog in remote_by_resource.values():
        for tid in prog.get("done") or []:
            remote_done.add(tid)
        for tid in prog.get("learning") or []:
            remote_learning.add(tid)

    quest_done: list[str] = []
    quest_learning: list[str] = []
    for quest_id, meta in by_quest.items():
        if meta.get("topicId") in remote_done:
            quest_done.append(quest_id)
        elif meta.get("topicId") in remote_learning:
            quest_learning.append(quest_id)

    return {
        "ok": len(errors) == 0,
        "message": "; ".join(errors) if errors else "ok",
        "questDone": quest_done,
        "questLearning": quest_learning,
        "resources": {
            k: {"ok": v.get("ok"), "doneCount": len(v.get("done") or [])}
            for k, v in remote_by_resource.items()
        },
    }


def load_catalog() -> dict[str, Any]:
    if not CATALOG_PATH.exists():
        return {"roadmaps": [], "count": 0}
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def fetch_official_tree(slug: str) -> dict[str, Any]:
    """Download official roadmap and flatten topics/subtopics for tracker UI."""
    slug = safe_slug(slug)
    if not slug:
        return {"ok": False, "message": "slug inválido"}
    CATALOG_CACHE.mkdir(parents=True, exist_ok=True)
    cache = CATALOG_CACHE / f"{slug}.json"
    try:
        req = urllib.request.Request(
            f"{API_BASE}/v1-official-roadmap/{slug}",
            headers={"User-Agent": UA},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload = json.load(resp)
    except Exception as e:
        return {"ok": False, "message": str(e), "slug": slug}

    nodes = payload.get("nodes") or []
    topics = []
    for n in nodes:
        if n.get("type") not in ("topic", "subtopic"):
            continue
        label = (n.get("data") or {}).get("label") or ""
        if not label.strip():
            continue
        topics.append(
            {
                "id": n["id"],
                "title": label,
                "kind": n.get("type"),
                "y": (n.get("position") or {}).get("y") or 0,
            }
        )
    topics.sort(key=lambda t: t["y"])
    title = payload.get("title") or {}
    tree = {
        "ok": True,
        "slug": slug,
        "title": title.get("page") or title.get("card") or slug,
        "type": payload.get("type"),
        "topics": topics,
        "resourceType": "roadmap",
        "resourceId": slug,
    }
    cache.write_text(json.dumps(tree, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return tree


def mark_remote(resource_type: str, resource_id: str, topic_id: str, status: str) -> dict[str, Any]:
    token = load_token()
    if not token:
        return {"ok": False, "message": "not connected"}
    progress = status if status in ("done", "learning", "pending", "skipped") else "done"
    return update_progress(token, resource_type, resource_id, topic_id, progress)


def pull_resource(resource_type: str, resource_id: str) -> dict[str, Any]:
    token = load_token()
    if not token:
        return {"ok": False, "message": "not connected", "done": []}
    return fetch_resource_progress(token, resource_type, resource_id)


def mark_quest(quest_id: str, status: str) -> dict[str, Any]:
    token = load_token()
    if not token:
        return {"ok": False, "message": "not connected"}

    id_map = load_map()
    meta = (id_map.get("byQuestId") or {}).get(quest_id)
    if not meta:
        return {"ok": False, "message": f"no map for {quest_id}", "skipped": True}

    progress = status if status in ("done", "learning", "pending", "skipped") else "done"
    result = update_progress(
        token,
        meta["resourceType"],
        meta["resourceId"],
        meta["topicId"],
        progress,
    )
    if result.get("ok"):
        result["questId"] = quest_id
        result["topicId"] = meta["topicId"]
    return result
