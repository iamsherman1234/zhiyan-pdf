#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import sys
import threading
import time
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, quote, unquote, urlparse

from pdf_engine import PDFDocumentSession

BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
STATIC_DIR = os.path.join(BASE_DIR, "static")
MAX_UPLOAD_BYTES = 200 * 1024 * 1024  # 200 MB
SESSION_COOKIE_NAME = "zhiyan_sid"
AUTH_COOKIE_NAME = "zhiyan_auth"
DEFAULT_MAX_SESSIONS = int(os.environ.get("ZHIYAN_MAX_SESSIONS", "16"))
DEFAULT_SESSION_TTL = int(os.environ.get("ZHIYAN_SESSION_TTL", "21600"))

SESSION = PDFDocumentSession()

MIME_MAP = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".json": "application/json; charset=utf-8",
}


class SessionManager:
    """Thread-safe bounded pool of isolated PDFDocumentSession instances per browser/client."""

    def __init__(self, max_sessions: int = DEFAULT_MAX_SESSIONS, ttl_seconds: int = DEFAULT_SESSION_TTL) -> None:
        self.max_sessions = max(1, int(max_sessions))
        self.ttl_seconds = max(60, int(ttl_seconds))
        self._lock = threading.Lock()
        self._sessions: dict[str, tuple[PDFDocumentSession, float]] = {}

    def _evict_expired_or_overflow_locked(self, now: float) -> None:
        expired = [sid for sid, (_, last_seen) in self._sessions.items() if now - last_seen > self.ttl_seconds]
        for sid in expired:
            sess, _ = self._sessions.pop(sid)
            sess.close()
        while len(self._sessions) >= self.max_sessions:
            oldest_sid = min(self._sessions, key=lambda k: self._sessions[k][1])
            sess, _ = self._sessions.pop(oldest_sid)
            sess.close()

    def get_or_create(self, sid: str | None) -> tuple[str, PDFDocumentSession, bool]:
        now = time.monotonic()
        clean_sid = (sid or "").strip()
        if clean_sid and not re.fullmatch(r"[A-Za-z0-9_-]{8,128}", clean_sid):
            clean_sid = ""
        with self._lock:
            if clean_sid and clean_sid in self._sessions:
                sess, _ = self._sessions[clean_sid]
                self._sessions[clean_sid] = (sess, now)
                return clean_sid, sess, False
            self._evict_expired_or_overflow_locked(now)
            new_sid = clean_sid or secrets.token_hex(16)
            sess = PDFDocumentSession()
            self._sessions[new_sid] = (sess, now)
            return new_sid, sess, True

    def close_all(self) -> None:
        with self._lock:
            for sess, _ in self._sessions.values():
                sess.close()
            self._sessions.clear()


class WorkbenchServer(ThreadingHTTPServer):
    def __init__(
        self,
        server_address: tuple[str, int],
        handler_cls: type[BaseHTTPRequestHandler],
        *,
        multi_session: bool = False,
        auth_token: str = "",
        max_sessions: int = DEFAULT_MAX_SESSIONS,
        session_ttl: int = DEFAULT_SESSION_TTL,
    ) -> None:
        super().__init__(server_address, handler_cls)
        self.multi_session = multi_session
        self.auth_token = auth_token.strip()
        self.auth_cookie_sig = (
            hmac.new(self.auth_token.encode("utf-8"), b"zhiyan-pdf-auth", hashlib.sha256).hexdigest()
            if self.auth_token
            else ""
        )
        self.sessions = SessionManager(max_sessions=max_sessions, ttl_seconds=session_ttl) if multi_session else None

    def server_close(self) -> None:
        if self.sessions is not None:
            self.sessions.close_all()
        super().server_close()


class WorkbenchHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: Any) -> None:
        if sys.stderr:
            sys.stderr.write(f"[pdf-workbench] {self.address_string()} - {fmt % args}\n")

    def _is_https(self) -> bool:
        proto = self.headers.get("X-Forwarded-Proto", "")
        return proto.split(",")[0].strip().lower() == "https"

    def _parse_cookies(self) -> SimpleCookie:
        jar = SimpleCookie()
        raw = self.headers.get("Cookie", "")
        if raw:
            try:
                jar.load(raw)
            except Exception:
                pass
        return jar

    def _queue_cookie(self, name: str, value: str) -> None:
        pending = getattr(self, "_pending_cookies", None)
        if pending is None:
            pending = []
            self._pending_cookies = pending
        attrs = [f"{name}={value}", "Path=/", "HttpOnly", "SameSite=Lax"]
        if self._is_https():
            attrs.append("Secure")
        pending.append("; ".join(attrs))

    def _check_auth(self, qs: dict[str, list[str]]) -> bool:
        token = self.server.auth_token
        if not token:
            return True
        expected_sig = self.server.auth_cookie_sig

        auth_hdr = self.headers.get("Authorization", "").strip()
        if auth_hdr.lower().startswith("bearer "):
            cand = auth_hdr[7:].strip()
            if hmac.compare_digest(cand, token):
                return True
        elif auth_hdr.lower().startswith("basic "):
            try:
                decoded = base64.b64decode(auth_hdr[6:].strip()).decode("utf-8")
                _, _, password = decoded.partition(":")
                if hmac.compare_digest(password, token):
                    return True
            except Exception:
                pass

        q_tok = (qs.get("token") or [""])[0]
        if q_tok and hmac.compare_digest(q_tok, token):
            self._queue_cookie(AUTH_COOKIE_NAME, expected_sig)
            return True

        jar = self._parse_cookies()
        if AUTH_COOKIE_NAME in jar:
            if hmac.compare_digest(jar[AUTH_COOKIE_NAME].value, expected_sig):
                return True
        return False

    def _send_unauthorized(self) -> None:
        self._send_bytes(
            401,
            json.dumps({"ok": False, "error": "Authentication token required"}, ensure_ascii=False).encode("utf-8"),
            "application/json; charset=utf-8",
            extra_headers={"WWW-Authenticate": 'Basic realm="Zhiyan PDF"'},
        )

    def _get_session(self) -> PDFDocumentSession:
        cached = getattr(self, "_active_session", None)
        if cached is not None:
            return cached
        if not getattr(self.server, "multi_session", False) or self.server.sessions is None:
            self._active_session = SESSION
            return SESSION
        header_sid = self.headers.get("X-Session-Id", "").strip()
        jar = self._parse_cookies()
        cookie_sid = jar[SESSION_COOKIE_NAME].value if SESSION_COOKIE_NAME in jar else ""
        incoming_sid = header_sid or cookie_sid or None
        sid, sess, created = self.server.sessions.get_or_create(incoming_sid)
        if created or (not header_sid and cookie_sid != sid):
            self._queue_cookie(SESSION_COOKIE_NAME, sid)
        self._active_session = sess
        return sess

    def _send_bytes(
        self,
        status: int,
        data: bytes,
        content_type: str,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        for cookie_hdr in getattr(self, "_pending_cookies", ()):
            self.send_header("Set-Cookie", cookie_hdr)
        self._pending_cookies = []
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _send_json(self, status: int, payload: Any) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, raw, "application/json; charset=utf-8")

    def _send_error_json(self, status: int, message: str) -> None:
        self._send_json(status, {"ok": False, "error": message})

    def _read_body(self) -> bytes:
        length_hdr = self.headers.get("Content-Length")
        if not length_hdr:
            return b""
        try:
            length = int(length_hdr)
        except ValueError:
            raise ValueError("Invalid Content-Length")
        if length < 0 or length > MAX_UPLOAD_BYTES:
            raise ValueError(f"Request body too large (max {MAX_UPLOAD_BYTES // (1024 * 1024)} MB)")
        return self.rfile.read(length) if length > 0 else b""

    def _read_json(self) -> dict[str, Any]:
        raw = self._read_body()
        if not raw:
            return {}
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            raise ValueError("Invalid JSON request body")
        if not isinstance(data, dict):
            raise ValueError("JSON root must be an object")
        return data

    def _serve_static(self, rel_path: str) -> None:
        safe_rel = os.path.normpath(rel_path).lstrip("/")
        if safe_rel in ("", "."):
            safe_rel = "index.html"
        full_path = os.path.abspath(os.path.join(STATIC_DIR, safe_rel))
        if not full_path.startswith(os.path.abspath(STATIC_DIR) + os.sep) and full_path != os.path.abspath(os.path.join(STATIC_DIR, "index.html")):
            self._send_error_json(403, "Access to this path is forbidden")
            return
        if not os.path.isfile(full_path):
            self._send_error_json(404, "Static asset not found")
            return
        ext = os.path.splitext(full_path)[1].lower()
        ctype = MIME_MAP.get(ext) or mimetypes.guess_type(full_path)[0] or "application/octet-stream"
        with open(full_path, "rb") as fh:
            self._send_bytes(200, fh.read(), ctype)

    def do_GET(self) -> None:
        self._pending_cookies = []
        self._active_session = None
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        try:
            if path == "/health":
                self._send_json(200, {"ok": True, "status": "healthy"})
                return

            if not self._check_auth(qs):
                self._send_unauthorized()
                return

            if path == "/favicon.ico":
                self._send_bytes(204, b"", "image/x-icon")
                return
            if path == "/" or path == "/index.html":
                self._get_session()
                self._serve_static("index.html")
                return
            if path.startswith("/static/"):
                self._serve_static(path[len("/static/"):])
                return

            session = self._get_session()

            if path == "/api/doc/info":
                self._send_json(200, {"ok": True, "doc": session.get_info()})
                return

            if path == "/api/doc/fields/json":
                self._send_json(200, {"ok": True, "data": session.export_fields_json()})
                return

            m = re.match(r"^/api/doc/page/(\d+)/(render|thumb|blocks|fields)$", path)
            if m:
                idx = int(m.group(1))
                action = m.group(2)
                if action == "render":
                    zoom = float(qs.get("zoom", ["2.0"])[0])
                    png = session.render_page(idx, zoom=zoom)
                    self._send_bytes(200, png, "image/png")
                    return
                if action == "thumb":
                    max_w = int(qs.get("w", ["240"])[0])
                    png = session.render_thumb(idx, max_w=max_w)
                    self._send_bytes(200, png, "image/png")
                    return
                if action in ("blocks", "fields"):
                    fields = session.get_page_fields(idx)
                    self._send_json(200, {"ok": True, "blocks": fields, "fields": fields})
                    return

            self._send_error_json(404, "Endpoint not found")
        except ValueError as e:
            self._send_error_json(400, str(e))
        except Exception as e:
            self._send_error_json(500, f"Server processing failed: {e}")

    def do_POST(self) -> None:
        self._pending_cookies = []
        self._active_session = None
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        try:
            if not self._check_auth(qs):
                self._send_unauthorized()
                return

            session = self._get_session()

            if path == "/api/doc/new":
                body = self._read_json()
                info = session.new_blank(
                    width=float(body.get("width", 595.0)),
                    height=float(body.get("height", 842.0)),
                    filename=str(body.get("filename", "Untitled.pdf")),
                )
                self._send_json(200, {"ok": True, "doc": info})
                return

            if path == "/api/doc/import":
                raw = self._read_body()
                if not raw:
                    raise ValueError("Uploaded file is empty")
                filename = unquote(qs.get("filename", ["document.pdf"])[0])
                mode = qs.get("mode", ["open"])[0]
                page_size = qs.get("page_size", ["fit"])[0]
                insert_after_raw = qs.get("insert_after", [None])[0]
                insert_after = int(insert_after_raw) if insert_after_raw is not None and insert_after_raw != "" else None
                if mode == "insert":
                    info = session.insert_file(raw, filename, insert_after=insert_after, page_size=page_size)
                else:
                    info = session.open_file(raw, filename, page_size=page_size)
                self._send_json(200, {"ok": True, "doc": info})
                return

            if path == "/api/doc/page/blank":
                body = self._read_json()
                after_idx = body.get("after_index")
                after_int = int(after_idx) if after_idx is not None else None
                info = session.insert_blank_page(after_index=after_int)
                self._send_json(200, {"ok": True, "doc": info})
                return

            if path == "/api/doc/fields/json":
                body = self._read_json()
                res = session.import_fields_json(body)
                self._send_json(200, {"ok": True, **res})
                return

            m_field = re.match(r"^/api/doc/page/(\d+)/fields/(update|reset)$", path)
            if m_field:
                idx = int(m_field.group(1))
                action = m_field.group(2)
                body = self._read_json()
                if action == "update":
                    field_id = str(body.get("field_id", "")).strip()
                    if not field_id:
                        raise ValueError("Missing field_id")
                    updates = body.get("updates") if isinstance(body.get("updates"), dict) else body
                    res = session.update_page_field(idx, field_id, updates)
                    self._send_json(200, {"ok": True, **res})
                    return
                if action == "reset":
                    res = session.reset_page_fields(idx)
                    self._send_json(200, {"ok": True, **res})
                    return

            m = re.match(r"^/api/doc/page/(\d+)/(edit-text|rotate|duplicate)$", path)
            if m:
                idx = int(m.group(1))
                action = m.group(2)
                body = self._read_json()
                if action == "edit-text":
                    info = session.edit_text_in_place(
                        index=idx,
                        bbox=body.get("bbox", []),
                        new_text=str(body.get("new_text", "")),
                        font_size=float(body.get("font_size", 12.0)),
                        color=str(body.get("color", "#161922")),
                        font_family=str(body.get("font_family", "auto")),
                        bold=bool(body.get("bold", False)),
                        italic=bool(body.get("italic", False)),
                        align=str(body.get("align", "left")),
                        bg_color=str(body.get("bg_color", "#ffffff")),
                        origin=body.get("origin"),
                        orig_font_name=str(body.get("orig_font_name", "")),
                        field_id=body.get("field_id"),
                    )
                    self._send_json(200, {"ok": True, "doc": info})
                    return
                if action == "rotate":
                    delta = int(body.get("delta", 90))
                    info = session.rotate_page(idx, delta=delta)
                    self._send_json(200, {"ok": True, "doc": info})
                    return
                if action == "duplicate":
                    info = session.duplicate_page(idx)
                    self._send_json(200, {"ok": True, "doc": info})
                    return

            if path == "/api/doc/reorder":
                body = self._read_json()
                order = [int(x) for x in body.get("order", [])]
                info = session.reorder_pages(order)
                self._send_json(200, {"ok": True, "doc": info})
                return

            if path == "/api/doc/commit-overlays":
                body = self._read_json()
                overlays = body.get("overlays") or {}
                info = session.commit_overlays(overlays)
                self._send_json(200, {"ok": True, "doc": info})
                return

            if path == "/api/doc/watermark":
                body = self._read_json()
                info = session.apply_watermark(
                    text=str(body.get("text", "")),
                    font_size=float(body.get("font_size", 42.0)),
                    opacity=float(body.get("opacity", 0.22)),
                    angle=float(body.get("angle", 35.0)),
                    color=str(body.get("color", "#64748b")),
                    page_range=body.get("page_range"),
                )
                self._send_json(200, {"ok": True, "doc": info})
                return

            if path == "/api/doc/search":
                body = self._read_json()
                res = session.search_text(str(body.get("query", "")))
                self._send_json(200, {"ok": True, **res})
                return

            if path == "/api/doc/undo":
                self._read_body()
                info = session.undo()
                self._send_json(200, {"ok": True, "doc": info})
                return

            if path == "/api/doc/redo":
                self._read_body()
                info = session.redo()
                self._send_json(200, {"ok": True, "doc": info})
                return

            if path == "/api/doc/export":
                body = self._read_json()
                page_range = body.get("page_range")
                overlays = body.get("overlays")
                out_name = str(body.get("filename") or session.filename or "exported.pdf")
                if not out_name.lower().endswith(".pdf"):
                    out_name += ".pdf"
                pdf_bytes = session.export_pdf(page_range=page_range, overlays_by_page_id=overlays)
                encoded = quote(out_name)
                self._send_bytes(
                    200,
                    pdf_bytes,
                    "application/pdf",
                    extra_headers={
                        "Content-Disposition": f"attachment; filename=\"export.pdf\"; filename*=UTF-8''{encoded}"
                    },
                )
                return

            if path == "/api/doc/export-image":
                body = self._read_json()
                page_idx = int(body.get("page_index", 0))
                fmt = str(body.get("format", "png")).strip().lower()
                ext = "jpg" if fmt in ("jpg", "jpeg") else "png"
                mime = "image/jpeg" if ext == "jpg" else "image/png"
                overlays = body.get("overlays")
                base_stem = os.path.splitext(str(body.get("filename") or session.filename or "exported"))[0] or "exported"
                out_name = f"{base_stem}.{ext}"
                img_bytes = session.export_image(
                    page_index=page_idx,
                    fmt=ext,
                    overlays_by_page_id=overlays,
                )
                encoded = quote(out_name)
                self._send_bytes(
                    200,
                    img_bytes,
                    mime,
                    extra_headers={
                        "Content-Disposition": f"attachment; filename=\"export.{ext}\"; filename*=UTF-8''{encoded}"
                    },
                )
                return

            self._send_error_json(404, "Endpoint not found")
        except ValueError as e:
            self._send_error_json(400, str(e))
        except Exception as e:
            self._send_error_json(500, f"Server processing failed: {e}")

    def do_DELETE(self) -> None:
        self._pending_cookies = []
        self._active_session = None
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        try:
            if not self._check_auth(qs):
                self._send_unauthorized()
                return

            session = self._get_session()

            m = re.match(r"^/api/doc/page/(\d+)$", path)
            if m:
                idx = int(m.group(1))
                info = session.delete_page(idx)
                self._send_json(200, {"ok": True, "doc": info})
                return
            self._send_error_json(404, "Endpoint not found")
        except ValueError as e:
            self._send_error_json(400, str(e))
        except Exception as e:
            self._send_error_json(500, f"Server processing failed: {e}")


def create_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    *,
    multi_session: bool = True,
    auth_token: str = "",
    max_sessions: int = DEFAULT_MAX_SESSIONS,
    session_ttl: int = DEFAULT_SESSION_TTL,
) -> tuple[WorkbenchServer, int]:
    for candidate in range(port, port + 11):
        try:
            srv = WorkbenchServer(
                (host, candidate),
                WorkbenchHandler,
                multi_session=multi_session,
                auth_token=auth_token,
                max_sessions=max_sessions,
                session_ttl=session_ttl,
            )
            return srv, candidate
        except OSError:
            continue
    raise RuntimeError(f"Ports {port}-{port + 10} are all in use")


def create_ephemeral_server(host: str = "127.0.0.1") -> tuple[WorkbenchServer, int]:
    """Bind to port 0 so the OS assigns an unused ephemeral port for desktop mode."""
    srv = WorkbenchServer((host, 0), WorkbenchHandler, multi_session=False)
    actual_port = int(srv.server_address[1])
    return srv, actual_port


def main() -> None:
    parser = argparse.ArgumentParser(description="Zhiyan PDF Web Workbench")
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8765")))
    parser.add_argument("--single-session", action="store_true", help="Disable per-browser session isolation")
    parser.add_argument("--auth-token", default=os.environ.get("ZHIYAN_AUTH_TOKEN", ""))
    parser.add_argument("--max-sessions", type=int, default=DEFAULT_MAX_SESSIONS)
    parser.add_argument("--session-ttl", type=int, default=DEFAULT_SESSION_TTL)
    args = parser.parse_args()

    srv, actual_port = create_server(
        args.host,
        args.port,
        multi_session=not args.single_session,
        auth_token=args.auth_token,
        max_sessions=args.max_sessions,
        session_ttl=args.session_ttl,
    )
    url = f"http://{args.host}:{actual_port}"
    print(f"Zhiyan PDF Workbench started: {url}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...", flush=True)
        srv.shutdown()
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
