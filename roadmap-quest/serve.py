#!/usr/bin/env python3
"""Static server + local roadmap.sh sync proxy for Study Quest."""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import re
import signal
import socket
import socketserver
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
DEFAULT_PORT = 8765
ASSET_V = "20261228b"
sys.path.insert(0, str(ROOT / "sync"))

_BLOCKED_NAMES = {
    ".roadmap-token",
    ".git",
    ".env",
    ".ds_store",
}
_BLOCKED_SUFFIXES = {".pyc", ".pyo", ".log"}
_BOOT_STATE: dict = {
    "ok": True,
    "phase": "idle",
    "message": "",
    "catalogFill": {"running": False, "slug": None, "done": 0, "total": 0},
}

try:
    import roadmap_bridge as rb
except ImportError:
    rb = None  # type: ignore

try:
    import curate_catalog_si as catalog_curate
except ImportError:
    catalog_curate = None  # type: ignore

try:
    import ingest_study
except ImportError:
    ingest_study = None  # type: ignore

try:
    import catalog_freshness
except ImportError:
    catalog_freshness = None  # type: ignore

_INGEST_LOCK = threading.Lock()
_INGEST_THREAD: threading.Thread | None = None


def _safe_slug(slug: str) -> str:
    s = (slug or "").strip().lower()
    if not s or not re.fullmatch(r"[a-z0-9][a-z0-9\-]{0,80}", s):
        return ""
    return s


def _start_catalog_curate(slug: str, force: bool = False) -> dict:
    """Catálogo oficial não gera aula sozinho: o estudo é montado no chat."""
    slug = _safe_slug(slug)
    if not slug:
        return {"ok": False, "message": "slug inválido"}
    prompt = (
        "Monta o estudo deste roadmap oficial e confere se está atualizado: "
        f"https://roadmap.sh/{slug}"
    )
    return {
        "ok": True,
        "status": "manual",
        "skipped": True,
        "manual": True,
        "progress": 100,
        "message": "Cole no chat: " + prompt,
        "chatPrompt": prompt,
    }


def _path_blocked(url_path: str) -> bool:
    raw = (url_path or "").split("?", 1)[0]
    parts = [p for p in raw.replace("\\", "/").split("/") if p and p != "."]
    if any(p == ".." for p in parts):
        return True
    for part in parts:
        low = part.lower()
        if low in _BLOCKED_NAMES or low.startswith("."):
            return True
        if Path(low).suffix in _BLOCKED_SUFFIXES:
            return True
        if low == "__pycache__":
            return True
    return False


def _host_ok(handler: http.server.SimpleHTTPRequestHandler) -> bool:
    host = (handler.headers.get("Host") or "").split(":")[0].strip().lower()
    return host in {"127.0.0.1", "localhost"}


def _origin_ok(handler: http.server.SimpleHTTPRequestHandler) -> bool:
    if not _host_ok(handler):
        return False
    origin = (handler.headers.get("Origin") or "").strip()
    if not origin:
        return True
    try:
        parsed = urlparse(origin)
    except Exception:
        return False
    return parsed.scheme in {"http", "https"} and (parsed.hostname or "").lower() in {
        "127.0.0.1",
        "localhost",
    }


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    # Windows às vezes registra .js como text/plain; com nosniff o browser não executa.
    extensions_map = {
        **getattr(http.server.SimpleHTTPRequestHandler, "extensions_map", {}),
        ".js": "application/javascript",
        ".mjs": "application/javascript",
        ".css": "text/css",
        ".json": "application/json",
        ".html": "text/html",
        ".svg": "image/svg+xml",
        ".wasm": "application/wasm",
    }

    def log_message(self, fmt: str, *args) -> None:
        # Never log Authorization / token bodies
        msg = fmt % args
        if "token" in msg.lower() or "authorization" in msg.lower():
            msg = "[redacted]"
        print("[%s] %s" % (self.log_date_time_string(), msg), flush=True)

    protocol_version = "HTTP/1.1"

    def end_headers(self) -> None:
        self.send_header("Connection", "close")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        super().end_headers()

    def list_directory(self, path):  # noqa: N802
        self.send_error(404, "Not found")
        return None

    def send_head(self):  # noqa: N802
        if _path_blocked(urlparse(self.path).path):
            self.send_error(404, "Not found")
            return None
        return super().send_head()

    def _json(self, code: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/api/boot/status":
            self._json(200, {"ok": True, **_BOOT_STATE})
            return
        if path == "/api/drive/status":
            self._json(200, {"ok": True, "configured": _drive_configured()})
            return
        if path.startswith("/api/studies"):
            self._api_studies_get(path)
            return
        if path.startswith("/api/catalog/"):
            self._api_catalog_get(path)
            return
        if path.startswith("/api/roadmap/"):
            self._api_get(path)
            return
        if _path_blocked(path):
            self.send_error(404, "Not found")
            return
        super().do_GET()

    def do_POST(self) -> None:  # noqa: N802
        if not _origin_ok(self):
            self._json(403, {"ok": False, "message": "origem local obrigatória"})
            return
        path = urlparse(self.path).path
        if path == "/api/drive/config":
            self._api_drive_config()
            return
        if path.startswith("/api/studies"):
            self._api_studies_post(path)
            return
        if path.startswith("/api/catalog/"):
            self._api_catalog_post(path)
            return
        if path.startswith("/api/roadmap/"):
            self._api_post(path)
            return
        self.send_error(404)

    def do_DELETE(self) -> None:  # noqa: N802
        if not _origin_ok(self):
            self._json(403, {"ok": False, "message": "origem local obrigatória"})
            return
        path = urlparse(self.path).path
        if path.startswith("/api/roadmap/"):
            self._api_delete(path)
            return
        self.send_error(404)

    def _need_bridge(self) -> bool:
        if rb is None:
            self._json(500, {"ok": False, "message": "roadmap_bridge unavailable"})
            return False
        return True

    def _api_drive_config(self) -> None:
        body = self._read_json()
        client_id = str(body.get("clientId") or "").strip()
        if not re.fullmatch(r"[0-9]+-[A-Za-z0-9_-]+\.apps\.googleusercontent\.com", client_id):
            self._json(400, {"ok": False, "message": "Client ID inválido"})
            return
        cfg = ROOT / "config.js"
        text = cfg.read_text(encoding="utf-8") if cfg.exists() else (ROOT / "config.example.js").read_text(encoding="utf-8")
        if "GOOGLE_CLIENT_ID" in text:
            text = re.sub(
                r'GOOGLE_CLIENT_ID:\s*"[^"]*"',
                f'GOOGLE_CLIENT_ID: "{client_id}"',
                text,
                count=1,
            )
        else:
            text = (
                "window.STUDY_QUEST_CONFIG = {\n"
                f'  GOOGLE_CLIENT_ID: "{client_id}",\n'
                '  DRIVE_FOLDER_NAME: "StudyQuest",\n'
                "  DEBOUNCE_MS: 1200\n"
                "};\n"
            )
        cfg.write_text(text, encoding="utf-8")
        self._json(200, {"ok": True, "configured": True})

    def _api_studies_get(self, path: str) -> None:
        if path == "/api/studies":
            reg_path = ROOT / "data" / "studies.json"
            try:
                reg = json.loads(reg_path.read_text(encoding="utf-8"))
            except Exception:
                reg = {"studies": []}
            self._json(200, {"ok": True, **reg})
            return
        if path == "/api/studies/status":
            qs = parse_qs(urlparse(self.path).query)
            study_id = _safe_slug((qs.get("id") or [""])[0])
            if not study_id:
                self._json(400, {"ok": False, "message": "id required"})
                return
            status_path = ROOT / "data" / "studies" / study_id / "status.json"
            if not status_path.exists():
                self._json(404, {"ok": False, "message": "status ausente", "status": "missing"})
                return
            try:
                payload = json.loads(status_path.read_text(encoding="utf-8"))
            except Exception:
                self._json(500, {"ok": False, "message": "status ilegível"})
                return
            self._json(200, {"ok": True, **payload})
            return
        self._json(404, {"ok": False, "message": "not found"})

    def _api_studies_post(self, path: str) -> None:
        global _INGEST_THREAD
        if path != "/api/studies/ingest":
            self._json(404, {"ok": False, "message": "not found"})
            return
        if ingest_study is None:
            self._json(500, {"ok": False, "message": "ingest_study indisponível"})
            return
        body = self._read_json()
        url = str(body.get("url") or "").strip()
        title = str(body.get("title") or "").strip()
        try:
            meta = ingest_study.parse_roadmap_url(url)
        except Exception as exc:  # noqa: BLE001
            self._json(400, {"ok": False, "message": str(exc)})
            return
        study_id = meta["slug"]
        if study_id in ("information-systems", "information-systems-m21g9"):
            self._json(400, {"ok": False, "message": "Sistemas de Informação já está no menu"})
            return
        with _INGEST_LOCK:
            if _INGEST_THREAD is not None and _INGEST_THREAD.is_alive():
                self._json(409, {"ok": False, "message": "Já existe um estudo sendo montado"})
                return

            def _run() -> None:
                try:
                    ingest_study.write_status(
                        study_id,
                        {
                            "id": study_id,
                            "status": "running",
                            "phase": "start",
                            "message": "Começando…",
                            "progress": 2,
                        },
                    )
                    ingest_study.ingest(url, title)
                except Exception as exc:  # noqa: BLE001
                    ingest_study.write_status(
                        study_id,
                        {
                            "id": study_id,
                            "status": "error",
                            "phase": "error",
                            "message": str(exc),
                            "progress": 100,
                        },
                    )

            _INGEST_THREAD = threading.Thread(target=_run, name="study-ingest", daemon=True)
            _INGEST_THREAD.start()
        self._json(200, {"ok": True, "id": study_id, "status": "running"})

    def _api_catalog_get(self, path: str) -> None:
        if path == "/api/catalog/curate-status":
            qs = parse_qs(urlparse(self.path).query)
            slug = _safe_slug((qs.get("slug") or [""])[0])
            if not slug:
                self._json(400, {"ok": False, "message": "slug required"})
                return
            if catalog_curate is None:
                self._json(500, {"ok": False, "message": "curate_catalog_si unavailable"})
                return
            st = catalog_curate.read_status(slug)
            pack_path = ROOT / "data" / "catalog-content" / f"{slug}.json"
            curated = False
            if pack_path.exists():
                try:
                    pack = json.loads(pack_path.read_text(encoding="utf-8"))
                    cov = (
                        catalog_curate.video_coverage(pack)
                        if catalog_curate is not None
                        else 0.0
                    )
                    curated = (
                        bool(pack.get("siLevelCurated"))
                        and int(pack.get("curateVersion") or 0) >= 6
                        and int(pack.get("videoCurateVersion") or 0) >= 3
                        and cov >= 0.85
                    )
                except Exception:
                    curated = False
            if curated and st.get("status") != "running":
                st = {
                    **st,
                    "ok": True,
                    "status": "done",
                    "progress": 100,
                    "siLevelCurated": True,
                }
            else:
                st = {"ok": True, "siLevelCurated": curated, **st}
            self._json(200, st)
            return
        if path == "/api/catalog/freshness":
            qs = parse_qs(urlparse(self.path).query)
            slug = _safe_slug((qs.get("slug") or [""])[0])
            if not slug:
                self._json(400, {"ok": False, "message": "slug required"})
                return
            if catalog_freshness is None:
                self._json(500, {"ok": False, "message": "catalog_freshness indisponível"})
                return
            live = None
            if rb is not None:
                try:
                    live = rb.fetch_official_tree(slug)
                except Exception as exc:  # noqa: BLE001
                    live = {"ok": False, "message": str(exc), "slug": slug}
            self._json(200, catalog_freshness.check_official(slug, live))
            return
        self._json(404, {"ok": False, "message": "not found"})

    def _api_catalog_post(self, path: str) -> None:
        body = self._read_json()
        if path == "/api/catalog/ensure-curated":
            slug = _safe_slug(body.get("slug") or "")
            force = bool(body.get("force"))
            result = _start_catalog_curate(slug, force=force)
            code = 200 if result.get("ok") else 400
            self._json(code, result)
            return
        self._json(404, {"ok": False, "message": "not found"})

    def _api_get(self, path: str) -> None:
        if not self._need_bridge():
            return
        if path == "/api/roadmap/status":
            self._json(200, rb.status_payload())
            return
        if path == "/api/roadmap/doctor":
            st = rb.status_payload()
            checks = [
                {"id": "bridge", "ok": rb is not None, "label": "roadmap_bridge carregado"},
                {
                    "id": "token",
                    "ok": bool(st.get("connected")),
                    "label": "JWT salvo / conectado (cole só no localhost — nunca no chat)",
                },
                {
                    "id": "localhost",
                    "ok": True,
                    "label": "Servidor só em 127.0.0.1 · token fora da pasta HTTP",
                },
                {
                    "id": "daily",
                    "ok": True,
                    "label": "Uso diário: pull ao abrir/voltar à aba · fila de retry no client",
                },
            ]
            try:
                id_map = rb.load_map()
                sample = next(iter((id_map.get("byQuestId") or {}).values()), {}) or {}
                ai_ok = sample.get("resourceType") == "ai-roadmap" and bool(
                    sample.get("resourceId")
                )
                checks.append(
                    {
                        "id": "ai-map",
                        "ok": ai_ok,
                        "label": (
                            "Mapa SI → ai-roadmap + mongoId (UI /ai/roadmap/...)"
                            if ai_ok
                            else "Mapa SI desatualizado — rode: py -3 sync/build_roadmap_id_map.py"
                        ),
                    }
                )
            except Exception as e:  # noqa: BLE001
                checks.append(
                    {"id": "ai-map", "ok": False, "label": f"Mapa SI: {e}"}
                )
            try:
                cat = rb.load_catalog()
                checks.append(
                    {
                        "id": "catalog",
                        "ok": bool(cat.get("roadmaps") or cat.get("count")),
                        "label": f"Catálogo local ({cat.get('count', 0)} roadmaps)",
                    }
                )
            except Exception as e:  # noqa: BLE001
                checks.append({"id": "catalog", "ok": False, "label": f"Catálogo: {e}"})
            self._json(
                200,
                {
                    "ok": all(c["ok"] for c in checks if c["id"] != "token")
                    or bool(st.get("connected")),
                    "checks": checks,
                    "status": st,
                },
            )
            return
        if path == "/api/roadmap/pull":
            self._json(200, rb.pull_mapped())
            return
        if path == "/api/roadmap/catalog":
            self._json(200, {"ok": True, **rb.load_catalog()})
            return
        if path == "/api/roadmap/tree":
            qs = parse_qs(urlparse(self.path).query)
            slug = _safe_slug((qs.get("slug") or [""])[0])
            if not slug:
                self._json(400, {"ok": False, "message": "slug required"})
                return
            self._json(200, rb.fetch_official_tree(slug))
            return
        self._json(404, {"ok": False, "message": "not found"})

    def _api_post(self, path: str) -> None:
        if not self._need_bridge():
            return
        body = self._read_json()
        if path == "/api/roadmap/token":
            token = (body.get("token") or "").strip()
            if not token or token.count(".") < 2:
                self._json(400, {"ok": False, "message": "token JWT inválido"})
                return
            rb.save_token(token)
            st = rb.status_payload()
            st["ok"] = True
            self._json(200, st)
            return
        if path == "/api/roadmap/mark":
            # Trilha 0 leaf id
            quest_id = (body.get("questId") or "").strip()
            status = (body.get("status") or "done").strip()
            # Catalog node: resourceId + topicId
            resource_id = (body.get("resourceId") or "").strip()
            topic_id = (body.get("topicId") or "").strip()
            resource_type = (body.get("resourceType") or "roadmap").strip()
            if resource_id and topic_id:
                result = rb.mark_remote(resource_type, resource_id, topic_id, status)
                self._json(200 if result.get("ok") else 502, result)
                return
            if not quest_id:
                self._json(400, {"ok": False, "message": "questId or resourceId+topicId required"})
                return
            result = rb.mark_quest(quest_id, status)
            self._json(200 if result.get("ok") or result.get("skipped") else 502, result)
            return
        if path == "/api/roadmap/pull-resource":
            resource_id = (body.get("resourceId") or "").strip()
            resource_type = (body.get("resourceType") or "roadmap").strip()
            if not resource_id:
                self._json(400, {"ok": False, "message": "resourceId required"})
                return
            result = rb.pull_resource(resource_type, resource_id)
            self._json(200, result)
            return
        self._json(404, {"ok": False, "message": "not found"})

    def _api_delete(self, path: str) -> None:
        if not self._need_bridge():
            return
        if path == "/api/roadmap/token":
            rb.clear_token()
            self._json(200, {"ok": True, "connected": False})
            return
        self._json(404, {"ok": False, "message": "not found"})


class ReusableTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 32

    def server_bind(self) -> None:
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        super().server_bind()


def port_free(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((host, port))
            return True
        except OSError:
            return False


def pick_port(host: str, preferred: int) -> int:
    if port_free(host, preferred):
        return preferred
    for p in range(preferred + 1, preferred + 30):
        if port_free(host, p):
            print(f"Porta {preferred} ocupada — usando {p}.", flush=True)
            return p
    raise OSError(f"Nenhuma porta livre perto de {preferred}")


def _mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def _run_boot_script(script: Path, label: str, *, timeout: int = 180) -> bool:
    """Roda um sync/*.py no boot. Retorna True se exit 0."""
    if not script.exists():
        print(f"  FAIL · script ausente: {script.name}", flush=True)
        return False
    print(f"  FIX  · {label}…", flush=True)
    try:
        proc = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print(f"  FAIL · {label} (timeout {timeout}s)", flush=True)
        return False
    except Exception as e:  # noqa: BLE001
        print(f"  FAIL · {label}: {e}", flush=True)
        return False
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout or "").strip().splitlines()
        tail = err[-1] if err else f"exit {proc.returncode}"
        print(f"  FAIL · {label}: {tail}", flush=True)
        return False
    print(f"  OK   · {label}", flush=True)
    return True


def _drive_configured() -> bool:
    cfg = ROOT / "config.js"
    if not cfg.exists():
        return False
    text = cfg.read_text(encoding="utf-8")
    m = re.search(r'GOOGLE_CLIENT_ID:\s*"([^"]+)"', text)
    if not m:
        return False
    client_id = m.group(1).strip()
    return bool(client_id) and not client_id.startswith("SEU_CLIENT_ID") and client_id.endswith(
        ".apps.googleusercontent.com"
    )


def _ensure_config() -> None:
    cfg = ROOT / "config.js"
    example = ROOT / "config.example.js"
    if cfg.exists() or not example.exists():
        return
    cfg.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
    print("  FIX  · config.js criado a partir do exemplo", flush=True)


def _ensure_ytdlp() -> bool:
    try:
        import yt_dlp  # noqa: F401

        print("  OK   · yt-dlp disponível", flush=True)
        return True
    except Exception:
        print("  WARN · yt-dlp ausente — instalando…", flush=True)
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "pip", "install", "yt-dlp"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
            )
        except Exception as e:  # noqa: BLE001
            print(f"  FAIL · pip yt-dlp: {e}", flush=True)
            return False
        if proc.returncode != 0:
            print("  FAIL · não instalou yt-dlp (vídeos do catálogo ficam sob demanda)", flush=True)
            return False
        print("  OK   · yt-dlp instalado", flush=True)
        return True


def _catalog_age_days() -> float | None:
    path = ROOT / "data" / "roadmap-catalog.json"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        stamp = data.get("syncedAt")
        if not stamp:
            return 999.0
        from datetime import datetime, timezone

        dt = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - dt).total_seconds() / 86400
    except Exception:
        return 999.0


def _repair_catalog_flags() -> int:
    """Rebaixa carimbo de vídeo quando a cobertura real ainda está baixa."""
    if catalog_curate is None:
        return 0
    fixed = 0
    folder = ROOT / "data" / "catalog-content"
    if not folder.exists():
        return 0
    for path in folder.glob("*.json"):
        try:
            pack = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        cov = catalog_curate.video_coverage(pack)
        vcv = int(pack.get("videoCurateVersion") or 0)
        changed = False
        if cov < 0.85 and vcv >= 3:
            pack["videoCurateVersion"] = 2
            changed = True
        if changed:
            path.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            fixed += 1
        st = catalog_curate.read_status(path.stem)
        if st.get("status") == "running":
            catalog_curate.write_status(
                path.stem,
                status="idle",
                message="Status running antigo liberado no boot",
                progress=st.get("progress") or 0,
            )
            fixed += 1
    return fixed


def _sanitize_career_order() -> int:
    order_path = ROOT / "data" / "career-order.json"
    cat_path = ROOT / "data" / "roadmap-catalog.json"
    if not order_path.exists() or not cat_path.exists():
        return 0
    try:
        order = json.loads(order_path.read_text(encoding="utf-8"))
        cat = json.loads(cat_path.read_text(encoding="utf-8"))
    except Exception:
        return 0
    slugs = {r.get("slug") for r in (cat.get("roadmaps") or []) if r.get("slug")}
    before = list(order.get("priority") or [])
    after = [s for s in before if s in slugs]
    if after == before:
        return 0
    order["priority"] = after
    order_path.write_text(json.dumps(order, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return len(before) - len(after)


def _start_background_catalog_fill() -> None:
    """Catálogo oficial fica parado até o fim de SI. Sem fill automático."""
    _BOOT_STATE["catalogFill"] = {
        "running": False,
        "slug": None,
        "done": 0,
        "total": 0,
        "idle": True,
    }
    print("  OK   · Catálogo oficial parado (sem fill automático)", flush=True)


def boot_checks() -> None:
    """Doctor no start: corrige o que for seguro e deixa o app plug-and-play."""
    print("  —— boot ——", flush=True)
    _BOOT_STATE["phase"] = "boot"
    _BOOT_STATE["message"] = "checando arquivos"

    sync_catalog_py = ROOT / "sync" / "sync_catalog.py"
    topics = ROOT / "data" / "si-topics.json"
    quizzes = ROOT / "data" / "si-quizzes.json"
    projects = ROOT / "data" / "projects.json"
    curate_py = ROOT / "sync" / "curate_lessons.py"
    quiz_py = ROOT / "sync" / "generate_quizzes.py"
    projects_py = ROOT / "sync" / "build_projects.py"
    id_map_py = ROOT / "sync" / "build_roadmap_id_map.py"
    audit_py = ROOT / "sync" / "audit_rules.py"

    studies_path = ROOT / "data" / "studies.json"
    if studies_path.exists():
        try:
            n = len(json.loads(studies_path.read_text(encoding="utf-8")).get("studies") or [])
            print(f"  OK   · estudos registrados · {n}", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"  WARN · studies.json: {e}", flush=True)
    else:
        print("  WARN · data/studies.json ausente", flush=True)

    _ensure_config()
    if rb is not None:
        try:
            rb.migrate_legacy_token()
        except Exception as e:  # noqa: BLE001
            print(f"  WARN · migrar token: {e}", flush=True)
    _ensure_ytdlp()

    # 1) Sync / JWT
    if rb is None:
        print("  FAIL · roadmap_bridge indisponível", flush=True)
    else:
        try:
            st = rb.status_payload()
            if st.get("connected"):
                print("  OK   · JWT conectado", flush=True)
            else:
                print(
                    "  INFO · JWT ausente — cole __roadmapsh_jt__ na Loja (localhost)",
                    flush=True,
                )
        except Exception as e:  # noqa: BLE001
            print(f"  FAIL · status sync: {e}", flush=True)

        # 2) Catálogo local — vazio ou velho → sync automático
        try:
            cat = rb.load_catalog()
            count = int(cat.get("count") or len(cat.get("roadmaps") or []) or 0)
            age = _catalog_age_days()
            if count <= 0 or age is None or age >= 7:
                why = "vazio" if count <= 0 else f"sync há {age:.0f} dia(s)"
                print(f"  WARN · Catálogo {why} — sincronizando…", flush=True)
                if _run_boot_script(sync_catalog_py, "sync_catalog.py", timeout=120):
                    try:
                        cat2 = rb.load_catalog()
                        c2 = int(cat2.get("count") or len(cat2.get("roadmaps") or []) or 0)
                        print(f"  OK   · Catálogo local · {c2} roadmaps", flush=True)
                    except Exception:
                        pass
            else:
                print(f"  OK   · Catálogo local · {count} roadmaps", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"  WARN · Catálogo: {e} — tentando sync…", flush=True)
            _run_boot_script(sync_catalog_py, "sync_catalog.py", timeout=120)

        id_map = ROOT / "data" / "roadmap-id-map.json"
        if (not id_map.exists()) or (
            topics.exists() and id_map_py.exists() and _mtime(topics) > _mtime(id_map) + 1
        ):
            print("  WARN · mapa de IDs ausente/velho — regenerando…", flush=True)
            _run_boot_script(id_map_py, "build_roadmap_id_map.py", timeout=120)

    dropped = _sanitize_career_order()
    if dropped:
        print(f"  FIX  · career-order: {dropped} slug(s) fora do catálogo removido(s)", flush=True)
        _run_boot_script(sync_catalog_py, "sync_catalog.py", timeout=120)

    # 3) Dados principais
    if not topics.exists():
        print("  WARN · si-topics.json ausente — curando aulas…", flush=True)
        _run_boot_script(curate_py, "curate_lessons.py", timeout=900)
    if topics.exists():
        print("  OK   · si-topics.json", flush=True)
    else:
        print("  FAIL · data/si-topics.json ainda ausente", flush=True)

    if not quizzes.exists():
        print("  WARN · si-quizzes.json ausente — gerando…", flush=True)
        _run_boot_script(quiz_py, "generate_quizzes.py", timeout=120)
    else:
        print("  OK   · si-quizzes.json", flush=True)

    # 4) Stale → auto-fix
    if topics.exists() and curate_py.exists() and _mtime(curate_py) > _mtime(topics) + 1:
        print("  WARN · si-topics mais velho que curate_lessons.py — recurando em segundo plano…", flush=True)

        def _recurate() -> None:
            _run_boot_script(curate_py, "curate_lessons.py", timeout=900)
            if topics.exists() and not quizzes.exists():
                _run_boot_script(quiz_py, "generate_quizzes.py", timeout=120)

        threading.Thread(target=_recurate, name="recurate-si", daemon=True).start()

    quiz_gap = False
    if topics.exists() and quizzes.exists():
        try:
            topic_ids = set((json.loads(topics.read_text(encoding="utf-8")).get("nodes") or {}))
            quiz_ids = set((json.loads(quizzes.read_text(encoding="utf-8")).get("questions") or {}))
            quiz_gap = bool(topic_ids - quiz_ids)
        except Exception:
            quiz_gap = True
    if topics.exists() and quizzes.exists() and quiz_gap:
        print("  WARN · quiz faltando para alguma aula — o banco revisado não é regenerado no boot", flush=True)
    elif quizzes.exists():
        print("  OK   · quizzes revisados preservados", flush=True)

    project_gap = False
    if projects.exists():
        try:
            tree_path = ROOT / "data" / "roadmaps" / "information-systems-m21g9.json"
            section_ids = {
                sec.get("id")
                for sec in (json.loads(tree_path.read_text(encoding="utf-8")).get("sections") or [])
                if sec.get("id")
            }
            have = {
                proj.get("afterSectionId")
                for proj in (json.loads(projects.read_text(encoding="utf-8")).get("projects") or [])
            }
            project_gap = bool(section_ids - have)
        except Exception:
            project_gap = True
    if projects_py.exists() and topics.exists():
        if not projects.exists():
            print("  WARN · projects ausentes — gerando…", flush=True)
            _run_boot_script(projects_py, "build_projects.py", timeout=90)
        elif project_gap:
            print("  WARN · desafio faltando para alguma seção — o banco revisado não é regenerado no boot", flush=True)
        else:
            print("  OK   · desafios revisados preservados", flush=True)

    repaired = _repair_catalog_flags()
    if repaired:
        print(f"  FIX  · catálogo: {repaired} status/carimbo(s) corrigido(s)", flush=True)

    if audit_py.exists():
        _run_boot_script(audit_py, "audit_rules.py", timeout=60)

    _start_background_catalog_fill()
    _BOOT_STATE["phase"] = "ready"
    _BOOT_STATE["message"] = "pronto"
    print("  ————", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Serve Study Quest locally")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument(
        "--skip-boot-checks",
        action="store_true",
        help="Pula doctor/avisos no start",
    )
    args = parser.parse_args()

    os.chdir(ROOT)
    host = "127.0.0.1"
    port = pick_port(host, args.port)

    handler = functools.partial(QuietHandler, directory=str(ROOT))
    httpd = ReusableTCPServer((host, port), handler)
    httpd.daemon_threads = True

    url = f"http://localhost:{port}/"
    print("", flush=True)
    print("  Study Quest", flush=True)
    print(f"  → {url}", flush=True)
    print("  Deixe esta janela ABERTA enquanto estudar.", flush=True)
    print("  Ctrl+C fecha o servidor e libera a porta.", flush=True)
    if not args.skip_boot_checks:
        boot_checks()
    else:
        print("", flush=True)

    if not args.no_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass

    def _stop(_signum=None, _frame=None) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, _stop)
    if hasattr(signal, "SIGTERM"):
        try:
            signal.signal(signal.SIGTERM, _stop)
        except Exception:
            pass

    try:
        httpd.serve_forever(poll_interval=0.3)
    except KeyboardInterrupt:
        print("\n  Fechando conexão…", flush=True)
    finally:
        try:
            httpd.server_close()
        except Exception:
            pass
        print(f"  Porta {port} liberada. Até logo.", flush=True)
        print("", flush=True)


if __name__ == "__main__":
    try:
        main()
        sys.exit(0)
    except Exception as exc:
        print("\nERRO ao iniciar o servidor:", flush=True)
        print(f"  {exc}", flush=True)
        print("\nDica: feche outra janela do Study Quest ou rode:", flush=True)
        print("  python serve.py --port 8770", flush=True)
        if os.name == "nt":
            input("\nPressione Enter para fechar...")
        sys.exit(1)
