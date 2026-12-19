#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import shutil
import sys
import threading
import urllib.request
from typing import Any

import server


class DesktopBridge:
    """JS-Python bridge exposed as window.pywebview.api inside the native desktop window."""

    def __init__(self) -> None:
        self._window: Any = None

    def attach_window(self, win: Any) -> None:
        self._window = win

    def get_app_info(self) -> dict[str, Any]:
        return {"desktop": True, "platform": sys.platform}

    def _ask_save_path(self, default_name: str, file_types: tuple[str, ...]) -> str:
        import webview

        if self._window is None:
            raise RuntimeError("Window is not ready")

        dialog_const = getattr(getattr(webview, "FileDialog", None), "SAVE", None)
        if dialog_const is None:
            dialog_const = getattr(webview, "SAVE_DIALOG", 20)

        res = self._window.create_file_dialog(
            dialog_const,
            save_filename=default_name,
            file_types=file_types,
        )
        if not res:
            return ""
        if isinstance(res, (list, tuple)):
            return str(res[0]) if res else ""
        return str(res)

    def save_pdf(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            data = payload or {}
            page_range = data.get("page_range")
            overlays = data.get("overlays")
            raw_name = str(data.get("filename") or server.SESSION.filename or "exported.pdf")
            if not raw_name.lower().endswith(".pdf"):
                raw_name += ".pdf"

            pdf_bytes = server.SESSION.export_pdf(
                page_range=page_range,
                overlays_by_page_id=overlays,
            )
            save_path = self._ask_save_path(
                raw_name,
                ("PDF Document (*.pdf)", "All Files (*.*)"),
            )
            if not save_path:
                return {"ok": False, "cancelled": True}
            if not save_path.lower().endswith(".pdf"):
                save_path += ".pdf"

            with open(save_path, "wb") as fh:
                fh.write(pdf_bytes)
            return {"ok": True, "path": save_path}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def save_json(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            data = payload or {}
            raw_name = str(data.get("filename") or "fields.json")
            if not raw_name.lower().endswith(".json"):
                raw_name += ".json"

            fields_data = server.SESSION.export_fields_json()
            save_path = self._ask_save_path(
                raw_name,
                ("JSON Data (*.json)", "All Files (*.*)"),
            )
            if not save_path:
                return {"ok": False, "cancelled": True}
            if not save_path.lower().endswith(".json"):
                save_path += ".json"

            with open(save_path, "w", encoding="utf-8") as fh:
                json.dump(fields_data, fh, ensure_ascii=False, indent=2)
            return {"ok": True, "path": save_path}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def save_image(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            data = payload or {}
            page_index = int(data.get("page_index", 0))
            fmt = str(data.get("format", "png")).strip().lower()
            ext = "jpg" if fmt in ("jpg", "jpeg") else "png"
            overlays = data.get("overlays")
            base_stem = os.path.splitext(str(data.get("filename") or server.SESSION.filename or "exported"))[0] or "exported"
            default_name = f"{base_stem}.{ext}"

            img_bytes = server.SESSION.export_image(
                page_index=page_index,
                fmt=ext,
                overlays_by_page_id=overlays,
            )
            filter_tuple = (
                ("JPEG Image (*.jpg;*.jpeg)", "All Files (*.*)")
                if ext == "jpg"
                else ("PNG Image (*.png)", "All Files (*.*)")
            )
            save_path = self._ask_save_path(default_name, filter_tuple)
            if not save_path:
                return {"ok": False, "cancelled": True}
            if ext == "jpg" and not save_path.lower().endswith((".jpg", ".jpeg")):
                save_path += ".jpg"
            elif ext == "png" and not save_path.lower().endswith(".png"):
                save_path += ".png"

            with open(save_path, "wb") as fh:
                fh.write(img_bytes)
            return {"ok": True, "path": save_path}
        except Exception as e:
            return {"ok": False, "error": str(e)}


def run_smoke_test() -> int:
    """Headless self-check for frozen binaries: static serving, CJK import, reflow edit, and PDF export."""
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz

    srv, port = server.create_ephemeral_server("127.0.0.1")
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    base = f"http://127.0.0.1:{port}"

    def req(path: str, method: str = "GET", body: bytes | None = None, headers: dict[str, str] | None = None) -> tuple[int, bytes]:
        r = urllib.request.Request(base + path, data=body, method=method, headers=headers or {})
        with urllib.request.urlopen(r, timeout=45) as resp:
            return resp.status, resp.read()

    try:
        st, html_bytes = req("/")
        assert st == 200 and b"Zhiyan PDF" in html_bytes, "Failed to load index.html"
        st_js, js_bytes = req("/static/app.js")
        assert st_js == 200 and len(js_bytes) > 1000, "Failed to load app.js"

        md = "# Zhiyan PDF Self-Test\n\nTesting import and in-place auto-reflow editing.\n".encode("utf-8")
        st, imp_raw = req("/api/doc/import?filename=smoke.md&mode=open", "POST", md)
        assert st == 200 and json.loads(imp_raw)["ok"]

        _, f_raw = req("/api/doc/page/0/fields")
        fields = json.loads(f_raw)["fields"]
        assert len(fields) >= 2
        target = fields[-1]

        upd_payload = json.dumps({
            "field_id": target["id"],
            "updates": {"text": "Self-test reflow edit passed 2026"},
        }).encode("utf-8")
        st, u_raw = req("/api/doc/page/0/fields/update", "POST", upd_payload, {"Content-Type": "application/json"})
        assert st == 200 and json.loads(u_raw)["ok"]

        st, pdf_bytes = req("/api/doc/export", "POST", json.dumps({"filename": "smoke.pdf"}).encode("utf-8"), {"Content-Type": "application/json"})
        assert st == 200 and pdf_bytes[:5] == b"%PDF-"
        d = fitz.open(stream=pdf_bytes, filetype="pdf")
        txt = d[0].get_text()
        d.close()
        assert "Self-test reflow edit passed" in txt, f"Exported PDF missing updated text: {txt!r}"

        # Also self-check PNG import + local OCR + image export
        import io as _io
        from PIL import Image as _Image, ImageDraw as _Draw, ImageFont as _Font

        im = _Image.new("RGB", (680, 220), "white")
        dr = _Draw.Draw(im)
        font_obj = None
        for fp in (
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "C:\\Windows\\Fonts\\arial.ttf",
        ):
            if os.path.isfile(fp):
                try:
                    font_obj = _Font.truetype(fp, 34)
                    break
                except Exception:
                    pass
        if font_obj is None:
            font_obj = _Font.load_default()
        dr.text((36, 48), "Balance", fill="#111111", font=font_obj)
        dr.text((430, 48), "$2,786.70", fill="#111111", font=font_obj)
        png_buf = _io.BytesIO()
        im.save(png_buf, format="PNG")

        st, imp_img = req("/api/doc/import?filename=receipt.png&mode=open&page_size=fit", "POST", png_buf.getvalue())
        assert st == 200 and json.loads(imp_img)["ok"]
        _, img_f_raw = req("/api/doc/page/0/fields")
        img_fields = json.loads(img_f_raw)["fields"]
        if sys.platform == "darwin" or shutil.which("tesseract"):
            assert len(img_fields) >= 1 and any(f.get("is_ocr") for f in img_fields), f"OCR failed to detect test image text: {img_fields!r}"
        if img_fields:
            ocr_target = img_fields[-1]
            st, u_img = req(
                "/api/doc/page/0/fields/update",
                "POST",
                json.dumps({"field_id": ocr_target["id"], "updates": {"text": "$9,999.00"}}).encode("utf-8"),
                {"Content-Type": "application/json"},
            )
            assert st == 200 and json.loads(u_img)["ok"]
        st, out_png = req(
            "/api/doc/export-image",
            "POST",
            json.dumps({"page_index": 0, "format": "png", "filename": "receipt.png"}).encode("utf-8"),
            {"Content-Type": "application/json"},
        )
        assert st == 200 and out_png[:8] == b"\x89PNG\r\n\x1a\n"

        print(f"SMOKE_TEST_OK port={port} pdf_bytes={len(pdf_bytes)} ocr_fields={len(img_fields)} png_bytes={len(out_png)}")
        return 0
    finally:
        srv.shutdown()
        srv.server_close()


def main() -> int:
    if "--smoke-test" in sys.argv:
        return run_smoke_test()

    import webview

    srv, port = server.create_ephemeral_server("127.0.0.1")
    srv_thread = threading.Thread(target=srv.serve_forever, daemon=True)
    srv_thread.start()

    bridge = DesktopBridge()
    url = f"http://127.0.0.1:{port}/"
    win = webview.create_window(
        "Zhiyan PDF · Local Workbench",
        url=url,
        js_api=bridge,
        width=1380,
        height=880,
        min_size=(1024, 680),
        background_color="#181615",
    )
    bridge.attach_window(win)

    try:
        webview.start(debug=False)
    finally:
        srv.shutdown()
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
