from __future__ import annotations

import base64
import copy
import html
import io
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import uuid
from typing import Any

try:
    import pymupdf as fitz
except ImportError:
    import fitz
from PIL import Image, ImageDraw, ImageFont, ImageOps

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}


def _platform_font_config() -> tuple[list[str], list[str], list[str], list[str], dict[str, Any]]:
    """Build cross-platform font search directories and font candidates for macOS, Windows, and Linux."""
    if sys.platform == "win32":
        win_fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        font_dirs = [win_fonts]
        sans_candidates = ["msyh.ttc", "msyhbd.ttc", "simhei.ttf", "arial.ttf"]
        serif_candidates = ["simsun.ttc", "times.ttf", "msyh.ttc"]
        pil_paths = [
            os.path.join(win_fonts, "msyh.ttc"),
            os.path.join(win_fonts, "simhei.ttf"),
            os.path.join(win_fonts, "simsun.ttc"),
            os.path.join(win_fonts, "arial.ttf"),
        ]
        edit_files = {
            "sans": {
                (False, False): [os.path.join(win_fonts, "arial.ttf"), os.path.join(win_fonts, "msyh.ttc")],
                (True, False): [os.path.join(win_fonts, "arialbd.ttf"), os.path.join(win_fonts, "msyhbd.ttc")],
                (False, True): [os.path.join(win_fonts, "ariali.ttf"), os.path.join(win_fonts, "arial.ttf")],
                (True, True): [os.path.join(win_fonts, "arialbi.ttf"), os.path.join(win_fonts, "arialbd.ttf")],
            },
            "serif": {
                (False, False): [os.path.join(win_fonts, "times.ttf"), os.path.join(win_fonts, "simsun.ttc")],
                (True, False): [os.path.join(win_fonts, "timesbd.ttf"), os.path.join(win_fonts, "times.ttf")],
                (False, True): [os.path.join(win_fonts, "timesi.ttf"), os.path.join(win_fonts, "times.ttf")],
                (True, True): [os.path.join(win_fonts, "timesbi.ttf"), os.path.join(win_fonts, "timesbd.ttf")],
            },
            "mono": {
                (False, False): [os.path.join(win_fonts, "cour.ttf"), os.path.join(win_fonts, "consola.ttf")],
                (True, False): [os.path.join(win_fonts, "courbd.ttf"), os.path.join(win_fonts, "consolab.ttf")],
                (False, True): [os.path.join(win_fonts, "couri.ttf"), os.path.join(win_fonts, "cour.ttf")],
                (True, True): [os.path.join(win_fonts, "courbi.ttf"), os.path.join(win_fonts, "courbd.ttf")],
            },
            "cjk_sans": [os.path.join(win_fonts, "msyh.ttc"), os.path.join(win_fonts, "simhei.ttf")],
            "cjk_serif": [os.path.join(win_fonts, "simsun.ttc"), os.path.join(win_fonts, "msyh.ttc")],
        }
        return font_dirs, sans_candidates, serif_candidates, pil_paths, edit_files

    if sys.platform == "darwin":
        font_dirs = [
            "/System/Library/Fonts",
            "/System/Library/Fonts/Supplemental",
            "/Library/Fonts",
        ]
        sans_candidates = [
            "STHeiti Medium.ttc",
            "STHeiti Light.ttc",
            "Arial Unicode.ttf",
            "Hiragino Sans GB.ttc",
        ]
        serif_candidates = [
            "Arial Unicode.ttf",
            "STHeiti Medium.ttc",
        ]
        pil_paths = [
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
            "/Library/Fonts/Arial Unicode.ttf",
        ]
        edit_files = {
            "sans": {
                (False, False): ["/System/Library/Fonts/Supplemental/Arial.ttf"],
                (True, False): ["/System/Library/Fonts/Supplemental/Arial Bold.ttf"],
                (False, True): ["/System/Library/Fonts/Supplemental/Arial Italic.ttf"],
                (True, True): ["/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf"],
            },
            "serif": {
                (False, False): ["/System/Library/Fonts/Supplemental/Times New Roman.ttf"],
                (True, False): ["/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf"],
                (False, True): ["/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf"],
                (True, True): ["/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf"],
            },
            "mono": {
                (False, False): ["/System/Library/Fonts/Supplemental/Courier New.ttf"],
                (True, False): ["/System/Library/Fonts/Supplemental/Courier New Bold.ttf"],
                (False, True): ["/System/Library/Fonts/Supplemental/Courier New.ttf"],
                (True, True): ["/System/Library/Fonts/Supplemental/Courier New Bold.ttf"],
            },
            "cjk_sans": ["/System/Library/Fonts/STHeiti Medium.ttc"],
            "cjk_serif": ["/System/Library/Fonts/Supplemental/Arial Unicode.ttf"],
        }
        return font_dirs, sans_candidates, serif_candidates, pil_paths, edit_files

    # Linux / other POSIX
    font_dirs = [
        "/usr/share/fonts/truetype/wqy",
        "/usr/share/fonts/opentype/noto",
        "/usr/share/fonts/truetype/noto",
        "/usr/share/fonts/truetype/liberation",
        "/usr/share/fonts/truetype/dejavu",
        "/usr/share/fonts",
    ]
    sans_candidates = ["wqy-zenhei.ttc", "NotoSansCJK-Regular.ttc", "LiberationSans-Regular.ttf", "DejaVuSans.ttf"]
    serif_candidates = ["wqy-zenhei.ttc", "NotoSerifCJK-Regular.ttc", "LiberationSerif-Regular.ttf", "DejaVuSerif.ttf"]
    pil_paths = [
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    edit_files = {
        "sans": {
            (False, False): ["/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
            (True, False): ["/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
            (False, True): ["/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf"],
            (True, True): ["/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf"],
        },
        "serif": {
            (False, False): ["/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"],
            (True, False): ["/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"],
            (False, True): ["/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"],
            (True, True): ["/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"],
        },
        "mono": {
            (False, False): ["/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"],
            (True, False): ["/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"],
            (False, True): ["/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"],
            (True, True): ["/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"],
        },
        "cjk_sans": ["/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"],
        "cjk_serif": ["/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"],
    }
    return font_dirs, sans_candidates, serif_candidates, pil_paths, edit_files


FONT_DIRS, SANS_FONT_CANDIDATES, SERIF_FONT_CANDIDATES, PIL_FONT_PATHS, EDIT_FONT_FILES = _platform_font_config()

_FONT_CACHE: dict[str, fitz.Font] = {}
_EMBEDDED_FONT_CACHE: dict[tuple[str, int], fitz.Font] = {}

_BOLD_TOKEN_RE = re.compile(
    r"(bold|semibold|semi[-_ ]?bold|demi[-_ ]?bold|demi|extrabold|ultrabold|heavy|black|blk|medium|med|w[6-9]|[-_](?:bd|b|sb|md)$|(?:600|700|800|900))",
    re.IGNORECASE,
)

# Named font matchers so PDFs using Helvetica Neue / Verdana / Georgia / etc. keep matching typeface
_NAMED_FONT_MATCHERS: list[tuple[tuple[str, ...], dict[tuple[bool, bool], list[str]]]] = [
    (
        ("arial rounded",),
        {
            (False, False): ["/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"],
            (True, False): ["/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"],
            (False, True): ["/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"],
            (True, True): ["/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"],
        },
    ),
    (
        ("verdana",),
        {
            (False, False): ["/System/Library/Fonts/Supplemental/Verdana.ttf", r"C:\Windows\Fonts\verdana.ttf"],
            (True, False): ["/System/Library/Fonts/Supplemental/Verdana Bold.ttf", r"C:\Windows\Fonts\verdanab.ttf"],
            (False, True): ["/System/Library/Fonts/Supplemental/Verdana Italic.ttf", r"C:\Windows\Fonts\verdanai.ttf"],
            (True, True): ["/System/Library/Fonts/Supplemental/Verdana Bold Italic.ttf", r"C:\Windows\Fonts\verdanaz.ttf"],
        },
    ),
    (
        ("tahoma",),
        {
            (False, False): ["/System/Library/Fonts/Supplemental/Tahoma.ttf", r"C:\Windows\Fonts\tahoma.ttf"],
            (True, False): ["/System/Library/Fonts/Supplemental/Tahoma Bold.ttf", r"C:\Windows\Fonts\tahomabd.ttf"],
            (False, True): ["/System/Library/Fonts/Supplemental/Tahoma.ttf", r"C:\Windows\Fonts\tahoma.ttf"],
            (True, True): ["/System/Library/Fonts/Supplemental/Tahoma Bold.ttf", r"C:\Windows\Fonts\tahomabd.ttf"],
        },
    ),
    (
        ("trebuchet",),
        {
            (False, False): ["/System/Library/Fonts/Supplemental/Trebuchet MS.ttf", r"C:\Windows\Fonts\trebuc.ttf"],
            (True, False): ["/System/Library/Fonts/Supplemental/Trebuchet MS Bold.ttf", r"C:\Windows\Fonts\trebucbd.ttf"],
            (False, True): ["/System/Library/Fonts/Supplemental/Trebuchet MS Italic.ttf", r"C:\Windows\Fonts\trebucit.ttf"],
            (True, True): ["/System/Library/Fonts/Supplemental/Trebuchet MS Bold Italic.ttf", r"C:\Windows\Fonts\trebucbi.ttf"],
        },
    ),
    (
        ("georgia",),
        {
            (False, False): ["/System/Library/Fonts/Supplemental/Georgia.ttf", r"C:\Windows\Fonts\georgia.ttf"],
            (True, False): ["/System/Library/Fonts/Supplemental/Georgia Bold.ttf", r"C:\Windows\Fonts\georgiab.ttf"],
            (False, True): ["/System/Library/Fonts/Supplemental/Georgia Italic.ttf", r"C:\Windows\Fonts\georgiai.ttf"],
            (True, True): ["/System/Library/Fonts/Supplemental/Georgia Bold Italic.ttf", r"C:\Windows\Fonts\georgiaz.ttf"],
        },
    ),
    (
        ("calibri",),
        {
            (False, False): [r"C:\Windows\Fonts\calibri.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"],
            (True, False): [r"C:\Windows\Fonts\calibrib.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"],
            (False, True): [r"C:\Windows\Fonts\calibrii.ttf", "/System/Library/Fonts/Supplemental/Arial Italic.ttf"],
            (True, True): [r"C:\Windows\Fonts\calibriz.ttf", "/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf"],
        },
    ),
]


def _is_bold_font_name(font_name: str, flags: int = 0) -> bool:
    if int(flags) & 16:
        return True
    low = (font_name or "").lower()
    if "+" in low:
        low = low.split("+", 1)[1]
    return bool(_BOLD_TOKEN_RE.search(low))


def _strip_subset_prefix(font_name: str) -> str:
    if "+" in font_name and len(font_name.split("+", 1)[0]) == 6:
        return font_name.split("+", 1)[1]
    return font_name


def _extract_page_font_buffers(doc: fitz.Document, page: fitz.Page) -> dict[str, bytes]:
    """Extract usable TTF/OTF embedded font buffers from a PDF page for exact typeface matching."""
    out: dict[str, bytes] = {}
    try:
        fonts = page.get_fonts(full=True)
    except Exception:
        return out
    for entry in fonts:
        try:
            xref = int(entry[0])
            basefont = str(entry[3] or "")
            if xref <= 0 or not basefont:
                continue
            _, ext, _, content = doc.extract_font(xref)
            if not content or len(content) < 256:
                continue
            if ext not in ("ttf", "otf", "cff") and content[:4] not in (b"\x00\x01\x00\x00", b"OTTO", b"ttcf", b"true"):
                continue
            out[basefont] = content
            stripped = _strip_subset_prefix(basefont)
            if stripped not in out:
                out[stripped] = content
        except Exception:
            continue
    return out


def _get_cached_font(path_or_name: str) -> fitz.Font:
    if path_or_name in _FONT_CACHE:
        return _FONT_CACHE[path_or_name]
    if os.path.isfile(path_or_name):
        font = fitz.Font(fontfile=path_or_name)
    else:
        font = fitz.Font(path_or_name)
    _FONT_CACHE[path_or_name] = font
    return font


def _get_embedded_font(font_name: str, buf: bytes) -> fitz.Font | None:
    key = (font_name, len(buf))
    if key in _EMBEDDED_FONT_CACHE:
        return _EMBEDDED_FONT_CACHE[key]
    try:
        emb = fitz.Font(fontbuffer=buf)
        if getattr(emb, "glyph_count", 0) > 0:
            _EMBEDDED_FONT_CACHE[key] = emb
            return emb
    except Exception:
        return None
    return None


def _infer_font_style(font_name: str) -> str:
    low = (font_name or "").lower()
    if any(k in low for k in ("times", "serif", "georgia", "garamond", "cambria", "minion", "palatino", "baskerville", "song", "ming")):
        return "serif"
    if any(k in low for k in ("cour", "mono", "consol", "menlo", "fira", "jetbrains")):
        return "mono"
    return "sans"


def _font_covers_text(font: fitz.Font, text: str) -> bool:
    for ch in text:
        if ch.isspace():
            continue
        if font.has_glyph(ord(ch)) == 0:
            return False
    return True


def _resolve_edit_font(
    text: str,
    font_family: str = "auto",
    orig_font_name: str = "",
    bold: bool = False,
    italic: bool = False,
    embedded_fonts: dict[str, bytes] | None = None,
    weight_changed: bool = False,
) -> fitz.Font:
    style = font_family if font_family in ("sans", "serif", "mono", "cjk_sans", "cjk_serif") else "auto"

    # 1. Exact embedded PDF font preservation (100% same typeface/weight/x-height when glyphs exist)
    if style == "auto" and not weight_changed and orig_font_name and embedded_fonts:
        for cand_name in (orig_font_name, _strip_subset_prefix(orig_font_name)):
            buf = embedded_fonts.get(cand_name)
            if buf:
                emb = _get_embedded_font(cand_name, buf)
                if emb is not None and _font_covers_text(emb, text):
                    return emb

    has_cjk = any(ord(ch) > 0x2E7F for ch in text)
    cjk_sans_list = list(EDIT_FONT_FILES.get("cjk_sans", []))
    cjk_serif_list = list(EDIT_FONT_FILES.get("cjk_serif", []))

    # 2. Named system font matching for PDFs whose subset font lacked new characters
    named_candidates: list[str] = []
    if style == "auto" and not has_cjk and orig_font_name:
        low_name = _strip_subset_prefix(orig_font_name).lower()
        for keywords, variant_map in _NAMED_FONT_MATCHERS:
            if any(kw in low_name for kw in keywords):
                named_candidates = list(variant_map.get((bold, italic)) or variant_map.get((False, False)) or [])
                break

    if style == "auto":
        style = _infer_font_style(orig_font_name)

    if style == "cjk_sans":
        candidates = cjk_sans_list + cjk_serif_list
    elif style == "cjk_serif":
        candidates = cjk_serif_list + cjk_sans_list
    elif has_cjk:
        candidates = cjk_sans_list + cjk_serif_list
    else:
        table = EDIT_FONT_FILES.get(style, EDIT_FONT_FILES["sans"])
        primary_list = list(table.get((bold, italic)) or table.get((False, False)) or [])
        candidates = named_candidates + primary_list + cjk_serif_list + cjk_sans_list

    for path in candidates:
        if not path or not os.path.isfile(path):
            continue
        try:
            f = _get_cached_font(path)
            if _font_covers_text(f, text):
                return f
        except Exception:
            continue

    for fallback_path in cjk_serif_list + cjk_sans_list:
        if fallback_path and os.path.isfile(fallback_path):
            try:
                return _get_cached_font(fallback_path)
            except Exception:
                pass
    try:
        return _get_cached_font("china-s" if has_cjk else "helv")
    except Exception:
        return _get_cached_font("helv")


def _build_font_archive() -> tuple[fitz.Archive, str, str]:
    """Create a fitz.Archive covering system font dirs and resolve CJK font names."""
    existing_dirs = [d for d in FONT_DIRS if os.path.isdir(d)]
    archive = fitz.Archive(existing_dirs[0]) if existing_dirs else fitz.Archive()
    for d in existing_dirs[1:]:
        try:
            archive.add(d)
        except Exception:
            pass

    def pick_font(candidates: list[str]) -> str:
        for name in candidates:
            for d in existing_dirs:
                if os.path.isfile(os.path.join(d, name)):
                    return name
        return ""

    sans_font = pick_font(SANS_FONT_CANDIDATES)
    serif_font = pick_font(SERIF_FONT_CANDIDATES)
    return archive, sans_font, serif_font


FONT_ARCHIVE, SANS_FONT_FILE, SERIF_FONT_FILE = _build_font_archive()


def build_cjk_css(
    font_family: str = "sans",
    font_size: float = 12.0,
    color: str = "#111111",
    bold: bool = False,
    align: str = "left",
    line_height: float = 1.35,
) -> str:
    """Build CSS with @font-face rules for PyMuPDF insert_htmlbox / Story."""
    rules: list[str] = []
    if SANS_FONT_FILE:
        rules.append(
            f'@font-face {{ font-family: "WorkbenchSans"; src: url("{SANS_FONT_FILE}"); }}'
        )
    if SERIF_FONT_FILE:
        rules.append(
            f'@font-face {{ font-family: "WorkbenchSerif"; src: url("{SERIF_FONT_FILE}"); }}'
        )

    if font_family == "serif":
        fam_stack = '"WorkbenchSerif", "WorkbenchSans", serif'
    elif font_family == "mono":
        fam_stack = '"WorkbenchSans", monospace'
    else:
        fam_stack = '"WorkbenchSans", "WorkbenchSerif", sans-serif'

    weight = "700" if bold else "400"
    safe_align = align if align in ("left", "center", "right", "justify") else "left"
    rules.append(
        f"""
        * {{ box-sizing: border-box; }}
        body, p, div {{
            margin: 0;
            padding: 0;
            font-family: {fam_stack};
            font-size: {font_size:.2f}pt;
            font-weight: {weight};
            color: {color};
            text-align: {safe_align};
            line-height: {line_height};
            word-break: break-word;
            overflow-wrap: break-word;
        }}
        """
    )
    return "\n".join(rules)


def hex_to_rgb_float(color_str: str | None, default: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> tuple[float, float, float]:
    if not color_str:
        return default
    s = color_str.strip().lstrip("#")
    if len(s) == 3:
        s = "".join(ch * 2 for ch in s)
    if len(s) != 6:
        return default
    try:
        r = int(s[0:2], 16) / 255.0
        g = int(s[2:4], 16) / 255.0
        b = int(s[4:6], 16) / 255.0
        return (r, g, b)
    except ValueError:
        return default


def int_color_to_hex(color_int: int | None) -> str:
    if color_int is None:
        return "#161922"
    r = (color_int >> 16) & 0xFF
    g = (color_int >> 8) & 0xFF
    b = color_int & 0xFF
    return f"#{r:02x}{g:02x}{b:02x}"


def parse_page_range(range_str: str | None, total_pages: int) -> list[int]:
    """Parse 1-based page range string like '1-3, 5, 8-10' into sorted unique or ordered 0-based indices."""
    if total_pages <= 0:
        raise ValueError("The current document has no pages")
    if not range_str or not range_str.strip():
        return list(range(total_pages))

    result: list[int] = []
    seen: set[int] = set()
    parts = [p.strip() for p in re.split(r"[,\uff0c\s]+", range_str.strip()) if p.strip()]
    if not parts:
        return list(range(total_pages))

    for part in parts:
        if "-" in part:
            bounds = part.split("-", 1)
            if len(bounds) != 2 or not bounds[0].isdigit() or not bounds[1].isdigit():
                raise ValueError(f"Invalid page range format: {part}")
            start = int(bounds[0])
            end = int(bounds[1])
            if start < 1 or end < 1 or start > total_pages or end > total_pages:
                raise ValueError(f"Page range {part} is out of bounds (total {total_pages} pages)")
            step = 1 if end >= start else -1
            for p in range(start, end + step, step):
                idx = p - 1
                if idx not in seen:
                    seen.add(idx)
                    result.append(idx)
        else:
            if not part.isdigit():
                raise ValueError(f"Invalid page number format: {part}")
            p = int(part)
            if p < 1 or p > total_pages:
                raise ValueError(f"Page {p} is out of bounds (total {total_pages} pages)")
            idx = p - 1
            if idx not in seen:
                seen.add(idx)
                result.append(idx)
    return result


def _format_inline_markdown(text: str) -> str:
    """Convert inline markdown (code, links, bold, italic, strike) with safe HTML escaping."""
    code_tokens: list[str] = []

    def _stash_code(match: re.Match[str]) -> str:
        code_tokens.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"\x00CODE{len(code_tokens) - 1}\x00"

    text = re.sub(r"`([^`]+)`", _stash_code, text)

    link_tokens: list[str] = []

    def _stash_link(match: re.Match[str]) -> str:
        label = html.escape(match.group(1))
        url = html.escape(match.group(2), quote=True)
        link_tokens.append(f'<a href="{url}">{label}</a>')
        return f"\x00LINK{len(link_tokens) - 1}\x00"

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _stash_link, text)
    escaped = html.escape(text)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"__([^_]+)__", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"~~([^~]+)~~", r"<del>\1</del>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", escaped)
    escaped = re.sub(r"(?<!_)_([^_]+)_(?!_)", r"<em>\1</em>", escaped)

    for i, tok in enumerate(link_tokens):
        escaped = escaped.replace(f"\x00LINK{i}\x00", tok)
    for i, tok in enumerate(code_tokens):
        escaped = escaped.replace(f"\x00CODE{i}\x00", tok)
    return escaped


def _is_table_sep(line: str) -> bool:
    stripped = line.strip()
    if "|" not in stripped:
        return False
    cells = [c.strip() for c in stripped.strip("|").split("|")]
    return bool(cells) and all(re.match(r"^:?-{2,}:?$", c) for c in cells)


def _split_table_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def markdown_to_html(md_text: str) -> str:
    """Convert Markdown text to clean semantic HTML for fitz.Story rendering."""
    lines = md_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: list[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if i < n:
                i += 1
            code_html = html.escape("\n".join(code_lines))
            out.append(f"<pre><code>{code_html}</code></pre>")
            continue

        # Horizontal rule
        if re.match(r"^([-*_])(\s*\1){2,}$", stripped):
            out.append("<hr/>")
            i += 1
            continue

        # Heading
        hm = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            content = _format_inline_markdown(hm.group(2).strip())
            out.append(f"<h{lvl}>{content}</h{lvl}>")
            i += 1
            continue

        # Table
        if "|" in stripped and i + 1 < n and _is_table_sep(lines[i + 1]):
            headers = _split_table_row(line)
            i += 2
            rows: list[list[str]] = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                rows.append(_split_table_row(lines[i]))
                i += 1
            th_html = "".join(f"<th>{_format_inline_markdown(h)}</th>" for h in headers)
            tr_html = []
            for r in rows:
                padded = r + [""] * max(0, len(headers) - len(r))
                tds = "".join(
                    f"<td>{_format_inline_markdown(cell)}</td>"
                    for cell in padded[: len(headers)]
                )
                tr_html.append(f"<tr>{tds}</tr>")
            out.append(
                f"<table><thead><tr>{th_html}</tr></thead><tbody>{''.join(tr_html)}</tbody></table>"
            )
            continue

        # Blockquote
        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                quote_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            inner = "<br/>".join(_format_inline_markdown(q) for q in quote_lines)
            out.append(f"<blockquote><p>{inner}</p></blockquote>")
            continue

        # Unordered list
        if re.match(r"^[-*+]\s+", stripped):
            items: list[str] = []
            while i < n and re.match(r"^\s*[-*+]\s+", lines[i]):
                item_text = re.sub(r"^\s*[-*+]\s+", "", lines[i])
                items.append(f"<li>{_format_inline_markdown(item_text)}</li>")
                i += 1
            out.append(f"<ul>{''.join(items)}</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+[.)]\s+", stripped):
            items = []
            while i < n and re.match(r"^\s*\d+[.)]\s+", lines[i]):
                item_text = re.sub(r"^\s*\d+[.)]\s+", "", lines[i])
                items.append(f"<li>{_format_inline_markdown(item_text)}</li>")
                i += 1
            out.append(f"<ol>{''.join(items)}</ol>")
            continue

        # Paragraph
        para_lines: list[str] = []
        while i < n:
            cur = lines[i]
            cs = cur.strip()
            if (
                not cs
                or cs.startswith("```")
                or re.match(r"^(#{1,6})\s+", cs)
                or cs.startswith(">")
                or re.match(r"^[-*+]\s+", cs)
                or re.match(r"^\d+[.)]\s+", cs)
                or re.match(r"^([-*_])(\s*\1){2,}$", cs)
                or ("|" in cs and i + 1 < n and _is_table_sep(lines[i + 1]))
            ):
                break
            para_lines.append(_format_inline_markdown(cs))
            i += 1
        out.append(f"<p>{'<br/>'.join(para_lines)}</p>")

    return "\n".join(out)


def _document_css() -> str:
    rules: list[str] = []
    if SANS_FONT_FILE:
        rules.append(
            f'@font-face {{ font-family: "WorkbenchSans"; src: url("{SANS_FONT_FILE}"); }}'
        )
    if SERIF_FONT_FILE:
        rules.append(
            f'@font-face {{ font-family: "WorkbenchSerif"; src: url("{SERIF_FONT_FILE}"); }}'
        )
    rules.append(
        """
        body {
            font-family: "WorkbenchSans", "WorkbenchSerif", sans-serif;
            font-size: 10.5pt;
            line-height: 1.65;
            color: #161922;
        }
        h1, h2, h3, h4, h5, h6 {
            font-family: "WorkbenchSans", "WorkbenchSerif", sans-serif;
            color: #111318;
            margin: 14pt 0 6pt 0;
            line-height: 1.3;
        }
        h1 { font-size: 20pt; border-bottom: 1pt solid #d8dce3; padding-bottom: 4pt; }
        h2 { font-size: 15.5pt; }
        h3 { font-size: 13pt; }
        p { margin: 0 0 8pt 0; }
        ul, ol { margin: 0 0 8pt 0; padding-left: 18pt; }
        li { margin: 2pt 0; }
        blockquote {
            margin: 8pt 0;
            padding: 6pt 10pt;
            border-left: 3pt solid #1e5eff;
            background-color: #f4f6fa;
            color: #3a4150;
        }
        pre {
            background-color: #f4f5f7;
            border: 0.6pt solid #d8dce3;
            padding: 8pt 10pt;
            margin: 8pt 0;
            font-size: 9pt;
            line-height: 1.45;
            white-space: pre-wrap;
            word-break: break-word;
        }
        code {
            background-color: #f1f3f6;
            padding: 1pt 3pt;
            font-size: 9.2pt;
        }
        pre code {
            background-color: transparent;
            padding: 0;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 10pt 0;
            font-size: 9.5pt;
        }
        th, td {
            border: 0.6pt solid #cfd5df;
            padding: 5pt 7pt;
            text-align: left;
            vertical-align: top;
        }
        th {
            background-color: #f2f4f8;
            font-weight: 700;
        }
        hr {
            border: none;
            border-top: 0.8pt solid #d8dce3;
            margin: 12pt 0;
        }
        a { color: #1e5eff; text-decoration: underline; }
        """
    )
    return "\n".join(rules)


def _story_to_pdf_bytes(html_body: str) -> bytes:
    full_html = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'></head>"
        f"<body>{html_body}</body></html>"
    )
    story = fitz.Story(html=full_html, user_css=_document_css(), archive=FONT_ARCHIVE)
    mediabox = fitz.paper_rect("a4")
    where = mediabox + (52, 52, -52, -52)
    buf = io.BytesIO()
    writer = fitz.DocumentWriter(buf)
    more = 1
    pages_written = 0
    while more:
        dev = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(dev)
        writer.end_page()
        pages_written += 1
        if pages_written > 500:
            break
    writer.close()
    if pages_written == 0:
        empty = fitz.open()
        empty.new_page(width=595, height=842)
        return empty.tobytes()
    raw = buf.getvalue()
    doc = fitz.open(stream=raw, filetype="pdf")
    try:
        try:
            doc.subset_fonts()
        except Exception:
            pass
        return doc.tobytes(deflate=True, garbage=4)
    finally:
        doc.close()


def _decode_text_bytes(data: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "gb18030", "gbk", "utf-16"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def convert_to_pdf_bytes(data: bytes, filename: str, page_size: str = "fit") -> bytes:
    """Convert uploaded PDF, Image, Markdown, TXT, or HTML bytes into standard PDF bytes."""
    ext = os.path.splitext(filename.lower())[1]

    if ext == ".pdf":
        doc = fitz.open(stream=data, filetype="pdf")
        if len(doc) == 0:
            doc.new_page(width=595, height=842)
        out = doc.tobytes(garbage=1)
        doc.close()
        return out

    if ext in IMAGE_EXTS:
        img = Image.open(io.BytesIO(data))
        img = ImageOps.exif_transpose(img)
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")
        png_buf = io.BytesIO()
        img.save(png_buf, format="PNG")
        png_bytes = png_buf.getvalue()
        iw, ih = img.size
        if iw <= 0 or ih <= 0:
            raise ValueError("Invalid image dimensions")

        doc = fitz.open()
        if page_size == "fit":
            # Scale large photos reasonably while keeping aspect ratio (72pt per inch baseline)
            max_side = 1200.0
            scale = min(1.0, max_side / max(iw, ih))
            pw = max(72.0, iw * scale)
            ph = max(72.0, ih * scale)
            page = doc.new_page(width=pw, height=ph)
            page.insert_image(fitz.Rect(0, 0, pw, ph), stream=png_bytes)
        else:
            # A4 portrait or landscape depending on image orientation
            a4_w, a4_h = (842.0, 595.0) if iw > ih * 1.15 else (595.0, 842.0)
            margin = 32.0
            page = doc.new_page(width=a4_w, height=a4_h)
            avail_w = a4_w - margin * 2
            avail_h = a4_h - margin * 2
            ratio = min(avail_w / iw, avail_h / ih)
            dw, dh = iw * ratio, ih * ratio
            x0 = (a4_w - dw) / 2.0
            y0 = (a4_h - dh) / 2.0
            page.insert_image(fitz.Rect(x0, y0, x0 + dw, y0 + dh), stream=png_bytes)
        out = doc.tobytes(garbage=1)
        doc.close()
        return out

    if ext in (".md", ".markdown"):
        text = _decode_text_bytes(data)
        body_html = markdown_to_html(text)
        return _story_to_pdf_bytes(body_html)

    if ext in (".txt", ".text", ".log", ".csv"):
        text = _decode_text_bytes(data)
        paras = [
            f"<p>{html.escape(line) if line.strip() else '&nbsp;'}</p>"
            for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        ]
        return _story_to_pdf_bytes("\n".join(paras))

    if ext in (".html", ".htm"):
        raw_html = _decode_text_bytes(data)
        body_match = re.search(r"<body[^>]*>([\s\S]*?)</body>", raw_html, re.IGNORECASE)
        body_content = body_match.group(1) if body_match else raw_html
        return _story_to_pdf_bytes(body_content)

    raise ValueError(
        f"Unsupported file format '{ext or 'unknown'}'. Supported: PDF, PNG/JPG/WebP, Markdown (.md), TXT, HTML"
    )


def _sample_bg_color_from_pix(
    pix: fitz.Pixmap,
    bbox: tuple[float, float, float, float],
    text_hex: str | None = None,
) -> str:
    """Sample median background color around a text bbox from a 1x pixmap, ignoring foreground ink pixels."""
    try:
        w, h = pix.width, pix.height
        x0, y0, x1, y1 = bbox
        sample_coords: list[tuple[int, int]] = []
        top_y = max(0, min(h - 1, int(math.floor(y0 - 2.0))))
        bot_y = max(0, min(h - 1, int(math.ceil(y1 + 2.0))))
        left_x = max(0, min(w - 1, int(math.floor(x0 - 2.5))))
        right_x = max(0, min(w - 1, int(math.ceil(x1 + 2.5))))

        sx0 = max(0, int(x0))
        sx1 = min(w - 1, int(x1))
        step = max(1, (sx1 - sx0) // 12)
        for sx in range(sx0, sx1 + 1, step):
            sample_coords.append((sx, top_y))
            sample_coords.append((sx, bot_y))
        mid_y = max(0, min(h - 1, int((y0 + y1) / 2)))
        sample_coords.extend([(left_x, mid_y), (right_x, mid_y)])

        tr, tg, tb = hex_to_rgb_float(text_hex, (0.0, 0.0, 0.0))
        fg_r, fg_g, fg_b = int(tr * 255), int(tg * 255), int(tb * 255)

        rs, gs, bs = [], [], []
        all_rs, all_gs, all_bs = [], [], []
        n_comp = pix.n
        samples = pix.samples
        for px, py in sample_coords:
            offset = (py * w + px) * n_comp
            if offset + 2 < len(samples):
                r, g, b = samples[offset], samples[offset + 1], samples[offset + 2]
                all_rs.append(r)
                all_gs.append(g)
                all_bs.append(b)
                dist = math.hypot(r - fg_r, g - fg_g, b - fg_b)
                if dist > 45:
                    rs.append(r)
                    gs.append(g)
                    bs.append(b)
        use_r = rs or all_rs
        use_g = gs or all_gs
        use_b = bs or all_bs
        if not use_r:
            return "#ffffff"
        mr = int(statistics.median(use_r))
        mg = int(statistics.median(use_g))
        mb = int(statistics.median(use_b))
        return f"#{mr:02x}{mg:02x}{mb:02x}"
    except Exception:
        return "#ffffff"


def _decode_data_url(data_url: str) -> bytes:
    if "," in data_url and data_url.startswith("data:"):
        _, b64 = data_url.split(",", 1)
    else:
        b64 = data_url
    return base64.b64decode(b64)


def _pick_pil_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in PIL_FONT_PATHS:
        if os.path.isfile(p):
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _render_watermark_png(text: str, font_size: float, color_hex: str, opacity: float, angle: float) -> bytes:
    scale = 2
    px_size = max(16, int(font_size * scale))
    font = _pick_pil_font(px_size)
    dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    draw = ImageDraw.Draw(dummy)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = max(10, bbox[2] - bbox[0])
    th = max(10, bbox[3] - bbox[1])
    pad = 24
    canvas = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    cdraw = ImageDraw.Draw(canvas)
    rf, gf, bf = hex_to_rgb_float(color_hex, (0.5, 0.5, 0.5))
    alpha = max(10, min(255, int(opacity * 255)))
    cdraw.text(
        (pad - bbox[0], pad - bbox[1]),
        text,
        font=font,
        fill=(int(rf * 255), int(gf * 255), int(bf * 255), alpha),
    )
    rotated = canvas.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    out = io.BytesIO()
    rotated.save(out, format="PNG")
    return out.getvalue()


def _burn_overlays_on_doc(doc: fitz.Document, page_id_to_index: dict[str, int], overlays_by_page_id: dict[str, list[dict[str, Any]]]) -> int:
    """Apply overlay annotations permanently onto the given fitz.Document."""
    applied_count = 0
    for pid, items in (overlays_by_page_id or {}).items():
        if pid not in page_id_to_index or not items:
            continue
        pidx = page_id_to_index[pid]
        if pidx < 0 or pidx >= len(doc):
            continue
        page = doc[pidx]
        for item in items:
            otype = item.get("type")
            x = float(item.get("x", 0))
            y = float(item.get("y", 0))
            w = max(2.0, float(item.get("w", 20)))
            h = max(2.0, float(item.get("h", 20)))
            rect = fitz.Rect(x, y, x + w, y + h)

            if otype == "redact":
                fill_rgb = hex_to_rgb_float(item.get("fillColor", "#ffffff"), (1.0, 1.0, 1.0))
                shape = page.new_shape()
                shape.draw_rect(rect)
                shape.finish(color=None, fill=fill_rgb)
                shape.commit()
                applied_count += 1

            elif otype == "highlight":
                fill_rgb = hex_to_rgb_float(item.get("color", "#ffe600"), (1.0, 0.9, 0.0))
                opacity = max(0.05, min(0.95, float(item.get("opacity", 0.35))))
                shape = page.new_shape()
                shape.draw_rect(rect)
                shape.finish(color=None, fill=fill_rgb, fill_opacity=opacity)
                shape.commit()
                applied_count += 1

            elif otype == "rect":
                stroke_rgb = hex_to_rgb_float(item.get("color", "#1e5eff"), (0.12, 0.37, 1.0))
                sw = max(0.5, float(item.get("strokeWidth", 2.0)))
                fill_hex = item.get("fillColor")
                fill_rgb = hex_to_rgb_float(fill_hex) if fill_hex and fill_hex != "transparent" else None
                opacity = max(0.05, min(1.0, float(item.get("opacity", 1.0))))
                shape = page.new_shape()
                shape.draw_rect(rect)
                shape.finish(
                    color=stroke_rgb,
                    fill=fill_rgb,
                    width=sw,
                    stroke_opacity=opacity,
                    fill_opacity=opacity * 0.25 if fill_rgb else 1.0,
                )
                shape.commit()
                applied_count += 1

            elif otype == "ellipse":
                stroke_rgb = hex_to_rgb_float(item.get("color", "#1e5eff"), (0.12, 0.37, 1.0))
                sw = max(0.5, float(item.get("strokeWidth", 2.0)))
                fill_hex = item.get("fillColor")
                fill_rgb = hex_to_rgb_float(fill_hex) if fill_hex and fill_hex != "transparent" else None
                opacity = max(0.05, min(1.0, float(item.get("opacity", 1.0))))
                shape = page.new_shape()
                shape.draw_oval(rect)
                shape.finish(
                    color=stroke_rgb,
                    fill=fill_rgb,
                    width=sw,
                    stroke_opacity=opacity,
                    fill_opacity=opacity * 0.25 if fill_rgb else 1.0,
                )
                shape.commit()
                applied_count += 1

            elif otype in ("line", "arrow"):
                stroke_rgb = hex_to_rgb_float(item.get("color", "#e11d48"), (0.88, 0.11, 0.28))
                sw = max(0.5, float(item.get("strokeWidth", 2.5)))
                opacity = max(0.05, min(1.0, float(item.get("opacity", 1.0))))
                x1 = float(item.get("x1", x))
                y1 = float(item.get("y1", y))
                x2 = float(item.get("x2", x + w))
                y2 = float(item.get("y2", y + h))
                p1 = fitz.Point(x1, y1)
                p2 = fitz.Point(x2, y2)
                shape = page.new_shape()
                shape.draw_line(p1, p2)
                shape.finish(color=stroke_rgb, width=sw, stroke_opacity=opacity)
                if otype == "arrow":
                    dx = x2 - x1
                    dy = y2 - y1
                    length = math.hypot(dx, dy)
                    if length > 4:
                        ux, uy = dx / length, dy / length
                        head_len = max(8.0, sw * 4.2)
                        head_w = max(4.5, sw * 2.2)
                        bx = x2 - ux * head_len
                        by = y2 - uy * head_len
                        left = fitz.Point(bx - uy * head_w, by + ux * head_w)
                        right = fitz.Point(bx + uy * head_w, by - ux * head_w)
                        shape.draw_polyline([p2, left, right, p2])
                        shape.finish(
                            color=stroke_rgb,
                            fill=stroke_rgb,
                            width=0.5,
                            stroke_opacity=opacity,
                            fill_opacity=opacity,
                        )
                shape.commit()
                applied_count += 1

            elif otype == "path":
                pts = item.get("points") or []
                if len(pts) >= 2:
                    stroke_rgb = hex_to_rgb_float(item.get("color", "#161922"), (0.08, 0.1, 0.13))
                    sw = max(0.5, float(item.get("strokeWidth", 2.2)))
                    opacity = max(0.05, min(1.0, float(item.get("opacity", 1.0))))
                    fitz_pts = [fitz.Point(float(pt[0]), float(pt[1])) for pt in pts]
                    shape = page.new_shape()
                    shape.draw_polyline(fitz_pts)
                    shape.finish(
                        color=stroke_rgb,
                        width=sw,
                        lineCap=1,
                        lineJoin=1,
                        stroke_opacity=opacity,
                    )
                    shape.commit()
                    applied_count += 1

            elif otype == "text":
                text_val = str(item.get("text", ""))
                bg_hex = item.get("bgColor")
                if bg_hex and bg_hex != "transparent":
                    bg_rgb = hex_to_rgb_float(bg_hex, (1.0, 1.0, 1.0))
                    shape = page.new_shape()
                    shape.draw_rect(rect)
                    shape.finish(color=None, fill=bg_rgb)
                    shape.commit()
                if text_val.strip():
                    fsize = max(6.0, float(item.get("fontSize", 14.0)))
                    color_hex = item.get("color", "#161922")
                    ffam = item.get("fontFamily", "sans")
                    bold = bool(item.get("bold", False))
                    align = item.get("align", "left")
                    escaped_lines = "<br/>".join(
                        html.escape(ln) if ln else "&nbsp;"
                        for ln in text_val.replace("\r\n", "\n").split("\n")
                    )
                    css = build_cjk_css(
                        font_family=ffam,
                        font_size=fsize,
                        color=color_hex,
                        bold=bold,
                        align=align,
                        line_height=1.3,
                    )
                    pad_rect = fitz.Rect(
                        rect.x0 + 2,
                        rect.y0 + 1,
                        max(rect.x0 + 12, rect.x1 - 2),
                        max(rect.y0 + fsize * 1.4, rect.y1 + fsize * 0.6),
                    )
                    page.insert_htmlbox(
                        pad_rect,
                        f"<div>{escaped_lines}</div>",
                        css=css,
                        archive=FONT_ARCHIVE,
                    )
                applied_count += 1

            elif otype in ("image", "stamp", "signature"):
                data_url = item.get("dataUrl") or ""
                if data_url:
                    img_bytes = _decode_data_url(data_url)
                    page.insert_image(rect, stream=img_bytes, keep_proportion=False)
                    applied_count += 1

    return applied_count


def _wrap_text_first_and_rest(
    font: fitz.Font,
    text: str,
    fontsize: float,
    first_max_width: float,
    rest_max_width: float | None = None,
) -> list[str]:
    """Wrap text with separate max width for line 0 (inline start) and subsequent lines (left-aligned)."""
    first_limit = max(fontsize * 1.6, first_max_width)
    rest_limit = max(fontsize * 1.6, rest_max_width if rest_max_width is not None else first_limit)
    out_lines: list[str] = []

    for raw_line in text.replace("\r\n", "\n").split("\n"):
        if not raw_line:
            out_lines.append("")
            continue
        cur_limit = first_limit if len(out_lines) == 0 else rest_limit
        if font.text_length(raw_line, fontsize=fontsize) <= cur_limit:
            out_lines.append(raw_line)
            continue

        tokens = re.findall(r"[A-Za-z0-9_.,:;/$%+-]+|\s+|.", raw_line)
        cur = ""
        for tok in tokens:
            cur_limit = first_limit if len(out_lines) == 0 else rest_limit
            cand = cur + tok
            if not cur and font.text_length(cand, fontsize=fontsize) > cur_limit:
                for ch in tok:
                    cur_limit = first_limit if len(out_lines) == 0 else rest_limit
                    if cur and font.text_length(cur + ch, fontsize=fontsize) > cur_limit:
                        out_lines.append(cur.rstrip())
                        cur = ch
                    else:
                        cur += ch
            elif font.text_length(cand, fontsize=fontsize) <= cur_limit:
                cur = cand
            else:
                if cur.strip():
                    out_lines.append(cur.rstrip())
                    cur = tok.lstrip()
                else:
                    cur = tok
        if cur or not out_lines:
            out_lines.append(cur.rstrip())
    return out_lines


def _wrap_text_to_width(font: fitz.Font, text: str, fontsize: float, max_width: float) -> list[str]:
    """Wrap text by paragraphs and word/CJK-character width so it never overflows right margin."""
    return _wrap_text_first_and_rest(font, text, fontsize, max_width, max_width)


_INT_PRICE_RE = re.compile(r"^[+\-\u2212\u2013]?[£$€¥\uffe5]?\s?\d[\d,]*$")
_DEC_PART_RE = re.compile(r"^\.\d{1,3}$")
_DUAL_PRICE_SPLIT_RE = re.compile(r"^([+\-\u2212\u2013]?[£$€¥\uffe5]?\s?\d[\d,]*)(\.\d{1,3})$")


def _char_height_factor(text: str) -> tuple[float, float]:
    """Return (ink_height / font_size, descender_below_baseline / font_size) for accurate OCR sizing."""
    if any(ord(ch) > 0x2E7F for ch in text):
        return 0.88, 0.06
    has_true_desc = any(ch in "gjpqy" for ch in text)
    has_punct_desc = any(ch in ",;()[]" for ch in text)
    has_asc_or_cap = any(ch.isupper() or ch.isdigit() or ch in "bdfhklti!?£$€¥\uffe5/%" for ch in text)
    if has_true_desc and has_asc_or_cap:
        return 0.94, 0.21
    if has_punct_desc and has_asc_or_cap:
        return 0.86, 0.12
    if has_asc_or_cap:
        return 0.72, 0.0
    if has_true_desc:
        return 0.73, 0.21
    return 0.53, 0.0


def _analyze_ocr_ink_metrics(
    pix: fitz.Pixmap,
    bbox_pt: tuple[float, float, float, float],
    scale: float,
    bg_hex: str,
    text: str,
) -> dict[str, Any]:
    """Measure tight ink height, stroke-based bold weight, core foreground color, and baseline from OCR bbox."""
    br, bg_g, bb = hex_to_rgb_float(bg_hex, (1.0, 1.0, 1.0))
    bg_r, bg_g_i, bg_b = int(br * 255), int(bg_g * 255), int(bb * 255)
    bg_luma = 0.299 * bg_r + 0.587 * bg_g_i + 0.114 * bg_b
    fallback_hex = "#ffffff" if bg_luma < 128 else "#161922"
    x0_pt, y0_pt, x1_pt, y1_pt = bbox_pt
    box_h_pt = max(6.0, y1_pt - y0_pt)
    fallback_fsize = round(max(6.0, min(96.0, box_h_pt * 0.86)), 1)
    h_factor, desc_factor = _char_height_factor(text)
    fallback = {
        "color": fallback_hex,
        "is_bold": False,
        "font_size": fallback_fsize,
        "origin_y": round(y1_pt - fallback_fsize * desc_factor, 2),
        "ink_y1": y1_pt,
        "desc_factor": desc_factor,
    }
    try:
        w, h = pix.width, pix.height
        px0 = max(0, min(w - 1, int(math.floor(x0_pt * scale)) - 1))
        py0 = max(0, min(h - 1, int(math.floor(y0_pt * scale)) - 1))
        px1 = max(px0 + 1, min(w, int(math.ceil(x1_pt * scale)) + 1))
        py1 = max(py0 + 1, min(h, int(math.ceil(y1_pt * scale)) + 1))
        step_x = max(1, (px1 - px0) // 160)
        step_y = max(1, (py1 - py0) // 72)
        n_comp = pix.n
        samples = pix.samples

        row_dists: list[tuple[int, list[tuple[int, float, int, int, int]]]] = []
        max_dist = 0.0
        for py in range(py0, py1, step_y):
            row_off = py * w * n_comp
            row_px: list[tuple[int, float, int, int, int]] = []
            for px in range(px0, px1, step_x):
                off = row_off + px * n_comp
                if off + 2 < len(samples):
                    r, g, b = samples[off], samples[off + 1], samples[off + 2]
                    dist = math.hypot(r - bg_r, g - bg_g_i, b - bg_b)
                    if dist > max_dist:
                        max_dist = dist
                    row_px.append((px, dist, r, g, b))
            row_dists.append((py, row_px))

        if max_dist < 24.0:
            return fallback

        ink_thresh = max(36.0, max_dist * 0.36)
        ink_rows: list[int] = []
        all_ink: list[tuple[float, int, int, int]] = []
        runs_px: list[float] = []
        for py, row_px in row_dists:
            in_run = 0
            row_ink_count = 0
            for _, dist, r, g, b in row_px:
                if dist >= ink_thresh:
                    row_ink_count += 1
                    in_run += 1
                    all_ink.append((dist, r, g, b))
                else:
                    if in_run > 0:
                        runs_px.append(float(in_run * step_x))
                        in_run = 0
            if in_run > 0:
                runs_px.append(float(in_run * step_x))
            if row_ink_count > 0:
                ink_rows.append(py)

        if not ink_rows or not all_ink:
            return fallback

        # Ignore stray single-pixel speckle rows far from main band (keep rows with active ink)
        ink_y0_px = ink_rows[0]
        ink_y1_px = ink_rows[-1] + step_y
        ink_h_px = max(4.0, float(ink_y1_px - ink_y0_px))
        ink_h_pt = ink_h_px / scale
        ink_y1_pt = ink_y1_px / scale

        # Compute true font size from tight ink height & character shape factor
        raw_fsize = ink_h_pt / h_factor
        # Keep sane bounds relative to Vision box so stray border pixels never explode size
        fsize = round(max(6.0, min(96.0, max(box_h_pt * 0.58, min(box_h_pt * 1.48, raw_fsize)))), 1)
        est_size_px = max(6.0, fsize * scale)

        # Bold detection from median horizontal ink run thickness / em size (independent of descenders/spaces)
        is_bold = False
        if runs_px:
            med_run_px = statistics.median(runs_px)
            is_bold = (med_run_px / est_size_px) >= 0.145

        # Core foreground color: top 20% highest-contrast pixels (avoids light JPEG edge halo)
        all_ink.sort(key=lambda c: c[0], reverse=True)
        top_count = max(1, int(len(all_ink) * 0.20))
        top_pixels = all_ink[:top_count]
        mr = int(statistics.median(p[1] for p in top_pixels))
        mg = int(statistics.median(p[2] for p in top_pixels))
        mb = int(statistics.median(p[3] for p in top_pixels))
        color_hex = f"#{mr:02x}{mg:02x}{mb:02x}"

        # Anchor baseline precisely using actual ink bottom and descender allowance
        origin_y = round(ink_y1_pt - fsize * desc_factor, 2)
        return {
            "color": color_hex,
            "is_bold": is_bold,
            "font_size": fsize,
            "origin_y": origin_y,
            "ink_y1": ink_y1_pt,
            "desc_factor": desc_factor,
        }
    except Exception:
        return fallback


def _normalize_ocr_block_fonts(items: list[dict[str, Any]]) -> None:
    """Unify font_size and bold across consecutive left-aligned OCR lines in the same block."""
    if len(items) < 2:
        return
    ordered = sorted(items, key=lambda it: (it["bbox"][1], it["bbox"][0]))
    used: set[int] = set()
    for i in range(len(ordered)):
        if i in used:
            continue
        group_idx = [i]
        used.add(i)
        changed = True
        while changed:
            changed = False
            for j in range(len(ordered)):
                if j in used:
                    continue
                cand = ordered[j]
                for gi in group_idx:
                    ref = ordered[gi]
                    same_left = abs(cand["bbox"][0] - ref["bbox"][0]) <= 12.0
                    gap_y = max(cand["bbox"][1] - ref["bbox"][3], ref["bbox"][1] - cand["bbox"][3])
                    close_y = -4.0 <= gap_y <= max(cand["font_size"], ref["font_size"]) * 1.45
                    size_ratio = max(cand["font_size"], ref["font_size"]) / max(1.0, min(cand["font_size"], ref["font_size"]))
                    if same_left and close_y and size_ratio <= 1.24:
                        group_idx.append(j)
                        used.add(j)
                        changed = True
                        break
        if len(group_idx) >= 2:
            grp = [ordered[k] for k in group_idx]
            med_fs = round(round(statistics.median(g["font_size"] for g in grp) * 2.0) / 2.0, 1)
            bold_votes = sum(1 for g in grp if g.get("is_bold"))
            maj_bold = bold_votes >= (len(grp) / 2.0) if bold_votes > 0 else False
            # Keep majority bold only when clearly unanimous/majority (>= 2/3)
            apply_bold = bold_votes / len(grp) >= 0.60
            for g in grp:
                g["font_size"] = med_fs
                if apply_bold:
                    g["is_bold"] = maj_bold
                ink_y1 = g.pop("_ink_y1", None)
                desc_f = g.pop("_desc_factor", 0.0)
                if ink_y1 is not None:
                    g["origin"][1] = round(float(ink_y1) - med_fs * float(desc_f), 2)
    for it in items:
        it.pop("_ink_y1", None)
        it.pop("_desc_factor", None)


def _find_tesseract_bin() -> str | None:
    found = shutil.which("tesseract")
    if found:
        return found
    for cand in ("/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract", "/usr/bin/tesseract"):
        if os.path.isfile(cand):
            return cand
    return None


def _ocr_via_apple_vision(png_bytes: bytes, page_w: float, page_h: float) -> list[dict[str, Any]]:
    """Run local Apple Vision VNRecognizeTextRequest (macOS) with column splitting on wide rows."""
    if sys.platform != "darwin":
        return []
    try:
        import Foundation
        import Vision
    except Exception:
        return []

    ns_data = Foundation.NSData.dataWithBytes_length_(png_bytes, len(png_bytes))
    if not ns_data:
        return []

    req = Vision.VNRecognizeTextRequest.alloc().init()
    req.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    req.setUsesLanguageCorrection_(True)
    try:
        req.setRecognitionLanguages_(["zh-Hans", "zh-Hant", "en-US"])
    except Exception:
        pass

    handler = Vision.VNImageRequestHandler.alloc().initWithData_options_(ns_data, None)
    ok, _ = handler.performRequests_error_([req], None)
    if not ok:
        return []

    raw_boxes: list[dict[str, Any]] = []
    for obs in (req.results() or []):
        cands = obs.topCandidates_(1)
        if not cands:
            continue
        cand = cands[0]
        text = str(cand.string() or "").strip()
        if not text:
            continue
        bb = obs.boundingBox()
        obs_x0 = float(bb.origin.x) * page_w
        obs_w = float(bb.size.width) * page_w
        obs_y0 = (1.0 - (float(bb.origin.y) + float(bb.size.height))) * page_h
        obs_y1 = (1.0 - float(bb.origin.y)) * page_h
        est_fsize = max(6.0, (obs_y1 - obs_y0) * 0.80)

        tok_matches = list(re.finditer(r"\S+", text))
        should_probe_split = len(tok_matches) >= 2 and (
            "  " in text or "\t" in text or obs_w > page_w * 0.30
        )

        split_segments: list[dict[str, Any]] = []
        if should_probe_split and hasattr(cand, "boundingBoxForRange_error_"):
            tok_rects: list[tuple[int, int, str, float, float, float, float]] = []
            for m in tok_matches:
                s_idx, e_idx = m.start(), m.end()
                try:
                    rect_obs, _ = cand.boundingBoxForRange_error_(
                        Foundation.NSMakeRange(s_idx, e_idx - s_idx), None
                    )
                except Exception:
                    rect_obs = None
                if rect_obs is None:
                    tok_rects = []
                    break
                rbb = rect_obs.boundingBox()
                tx0 = float(rbb.origin.x) * page_w
                tx1 = (float(rbb.origin.x) + float(rbb.size.width)) * page_w
                ty0 = (1.0 - (float(rbb.origin.y) + float(rbb.size.height))) * page_h
                ty1 = (1.0 - float(rbb.origin.y)) * page_h
                tok_rects.append((s_idx, e_idx, m.group(), tx0, ty0, tx1, ty1))

            if len(tok_rects) >= 2:
                groups: list[list[tuple[int, int, str, float, float, float, float]]] = [[tok_rects[0]]]
                gap_thresh = max(14.0, est_fsize * 1.65)
                for tr in tok_rects[1:]:
                    prev = groups[-1][-1]
                    gap = tr[3] - prev[5]
                    if gap >= gap_thresh:
                        groups.append([tr])
                    else:
                        groups[-1].append(tr)
                for grp in groups:
                    seg_str = text[grp[0][0]:grp[-1][1]].strip()
                    if not seg_str:
                        continue
                    split_segments.append(
                        {
                            "text": seg_str,
                            "bbox": (
                                min(t[3] for t in grp),
                                min(t[4] for t in grp),
                                max(t[5] for t in grp),
                                max(t[6] for t in grp),
                            ),
                        }
                    )

        if split_segments:
            raw_boxes.extend(split_segments)
        else:
            raw_boxes.append({"text": text, "bbox": (obs_x0, obs_y0, obs_x0 + obs_w, obs_y1)})
    return raw_boxes


def _ocr_via_tesseract(
    png_bytes: bytes,
    img_w: int,
    img_h: int,
    page_w: float,
    page_h: float,
) -> list[dict[str, Any]]:
    """Fallback local OCR using Tesseract CLI TSV output if Vision is unavailable."""
    tess = _find_tesseract_bin()
    if not tess or img_w <= 0 or img_h <= 0:
        return []

    langs = "eng"
    try:
        lp = subprocess.run([tess, "--list-langs"], capture_output=True, text=True, timeout=5)
        avail = {ln.strip() for ln in (lp.stdout + "\n" + lp.stderr).splitlines()}
        if "chi_sim" in avail:
            langs = "chi_sim+eng"
    except Exception:
        pass

    tmp_path = ""
    try:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            tf.write(png_bytes)
            tmp_path = tf.name
        proc = subprocess.run(
            [tess, tmp_path, "stdout", "-l", langs, "--psm", "6", "tsv"],
            capture_output=True,
            text=True,
            timeout=20,
        )
        if proc.returncode != 0 or not proc.stdout:
            return []

        sx = page_w / float(img_w)
        sy = page_h / float(img_h)
        lines_map: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
        rows_tsv = proc.stdout.splitlines()
        for line in rows_tsv[1:]:
            cols = line.split("\t")
            if len(cols) < 12 or cols[0] != "5":
                continue
            txt = cols[11].strip()
            if not txt:
                continue
            conf = float(cols[10]) if cols[10] else 0.0
            if conf < 15.0:
                continue
            x = float(cols[6]) * sx
            y = float(cols[7]) * sy
            w = float(cols[8]) * sx
            h = float(cols[9]) * sy
            key = (cols[2], cols[3], cols[4])
            lines_map.setdefault(key, []).append(
                {"text": txt, "x0": x, "y0": y, "x1": x + w, "y1": y + h, "h": h}
            )

        out: list[dict[str, Any]] = []
        for words in lines_map.values():
            words.sort(key=lambda d: d["x0"])
            med_h = statistics.median(w["h"] for w in words)
            gap_thresh = max(14.0, med_h * 1.45)
            groups: list[list[dict[str, Any]]] = [[words[0]]]
            for wd in words[1:]:
                prev = groups[-1][-1]
                if wd["x0"] - prev["x1"] >= gap_thresh:
                    groups.append([wd])
                else:
                    groups[-1].append(wd)
            for grp in groups:
                parts: list[str] = []
                for idx, wd in enumerate(grp):
                    if idx > 0:
                        prev_t = grp[idx - 1]["text"]
                        cur_t = wd["text"]
                        both_cjk = bool(
                            re.search(r"[\u4e00-\u9fff]$", prev_t)
                            and re.match(r"^[\u4e00-\u9fff]", cur_t)
                        )
                        if not both_cjk:
                            parts.append(" ")
                    parts.append(wd["text"])
                seg_text = "".join(parts).strip()
                if not seg_text:
                    continue
                out.append(
                    {
                        "text": seg_text,
                        "bbox": (
                            min(d["x0"] for d in grp),
                            min(d["y0"] for d in grp),
                            max(d["x1"] for d in grp),
                            max(d["y1"] for d in grp),
                        ),
                    }
                )
        return out
    except Exception:
        return []
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except Exception:
                pass


def _ocr_page_fields(page: fitz.Page, pix_1x: fitz.Pixmap) -> list[dict[str, Any]]:
    """Extract editable text fields from an image/scanned PDF page using local offline OCR."""
    pw = float(page.rect.width)
    ph = float(page.rect.height)
    max_dim = max(1.0, pw, ph)
    ocr_scale = max(1.5, min(2.5, 2200.0 / max_dim))
    pix_hi = page.get_pixmap(matrix=fitz.Matrix(ocr_scale, ocr_scale), alpha=False)
    png_bytes = pix_hi.tobytes("png")

    detected = _ocr_via_apple_vision(png_bytes, pw, ph)
    if not detected:
        detected = _ocr_via_tesseract(png_bytes, pix_hi.width, pix_hi.height, pw, ph)
    if not detected:
        return []

    items: list[dict[str, Any]] = []
    for seg in detected:
        txt = str(seg.get("text", "")).replace("\xa0", " ").strip()
        if not txt:
            continue
        x0, y0, x1, y1 = [float(v) for v in seg["bbox"]]
        x0 = max(1.0, min(pw - 2.0, x0))
        y0 = max(1.0, min(ph - 2.0, y0))
        x1 = max(x0 + 4.0, min(pw - 1.0, x1))
        y1 = max(y0 + 4.0, min(ph - 1.0, y1))

        bg_color = _sample_bg_color_from_pix(pix_1x, (x0, y0, x1, y1), None)
        metrics = _analyze_ocr_ink_metrics(pix_hi, (x0, y0, x1, y1), ocr_scale, bg_color, txt)
        fsize = metrics["font_size"]
        color_hex = metrics["color"]
        is_bold = metrics["is_bold"]
        origin_y = metrics["origin_y"]

        items.append(
            {
                "bbox": [round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)],
                "origin": [round(x0, 2), origin_y],
                "text": txt,
                "font_name": "",
                "font_style": "sans",
                "font_size": fsize,
                "color": color_hex,
                "is_bold": is_bold,
                "is_italic": False,
                "bg_color": bg_color,
                "is_ocr": True,
                "_ink_y1": metrics["ink_y1"],
                "_desc_factor": metrics["desc_factor"],
            }
        )
    _normalize_ocr_block_fonts(items)
    return items


def _extract_page_fields(page: fitz.Page) -> list[dict[str, Any]]:
    """Extract ordered, horizontally split editable text fields (with OCR fallback for images)."""
    text_dict = page.get_text("dict")
    pix_1x = page.get_pixmap(matrix=fitz.Matrix(1, 1), alpha=False)
    raw_items: list[dict[str, Any]] = []

    for block in text_dict.get("blocks", []):
        if block.get("type") != 0:
            continue
        for ln in block.get("lines", []):
            raw_spans = [s for s in ln.get("spans", []) if s.get("text", "").strip()]
            if not raw_spans:
                continue
            raw_spans.sort(key=lambda s: float(s["bbox"][0]))

            seg_groups: list[list[dict[str, Any]]] = []
            for sp in raw_spans:
                if not seg_groups:
                    seg_groups.append([sp])
                    continue
                prev_sp = seg_groups[-1][-1]
                prev_size = float(prev_sp.get("size", 11.0))
                cur_size = float(sp.get("size", 11.0))
                gap = float(sp["bbox"][0]) - float(prev_sp["bbox"][2])
                same_color = int_color_to_hex(sp.get("color")) == int_color_to_hex(prev_sp.get("color"))
                same_size = abs(cur_size - prev_size) <= 1.6
                same_bold = bool(int(sp.get("flags", 0)) & 16) == bool(int(prev_sp.get("flags", 0)) & 16)

                if gap <= max(10.0, prev_size * 1.15) and same_color and same_size and same_bold:
                    seg_groups[-1].append(sp)
                else:
                    seg_groups.append([sp])

            for grp in seg_groups:
                parts: list[str] = []
                for i, sp in enumerate(grp):
                    txt = sp.get("text", "")
                    if i > 0:
                        gap = float(sp["bbox"][0]) - float(grp[i - 1]["bbox"][2])
                        if (
                            gap > max(1.5, float(sp.get("size", 11.0)) * 0.16)
                            and not parts[-1].endswith(" ")
                            and not txt.startswith(" ")
                        ):
                            parts.append(" ")
                    parts.append(txt)
                seg_text = "".join(parts).replace("\xa0", " ").strip()
                seg_text = re.sub(r"^\xad(?=[£$€¥\uffe5\s\d])", "-", seg_text)
                if not seg_text:
                    continue

                x0 = min(float(s["bbox"][0]) for s in grp)
                y0 = min(float(s["bbox"][1]) for s in grp)
                x1 = max(float(s["bbox"][2]) for s in grp)
                y1 = max(float(s["bbox"][3]) for s in grp)
                primary = max(grp, key=lambda s: len(s.get("text", "")))
                first = grp[0]
                origin = first.get("origin") or [x0, y1 - float(primary.get("size", 11.0)) * 0.2]
                fsize = float(primary.get("size", 11.0))
                flags = int(primary.get("flags", 0))
                font_name = str(primary.get("font", ""))
                is_bold = _is_bold_font_name(font_name, flags)
                is_italic = bool(flags & 2) or ("italic" in font_name.lower() or "oblique" in font_name.lower())
                color_hex = int_color_to_hex(primary.get("color"))
                bg_color = _sample_bg_color_from_pix(pix_1x, (x0, y0, x1, y1), color_hex)

                raw_items.append(
                    {
                        "bbox": [round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)],
                        "origin": [round(float(origin[0]), 2), round(float(origin[1]), 2)],
                        "text": seg_text,
                        "font_name": font_name,
                        "font_style": _infer_font_style(font_name),
                        "font_size": round(fsize, 1),
                        "color": color_hex,
                        "is_bold": is_bold,
                        "is_italic": is_italic,
                        "bg_color": bg_color,
                        "is_ocr": False,
                    }
                )

    if not raw_items and page.get_images(full=False):
        raw_items = _ocr_page_fields(page, pix_1x)

    # Sort into natural top-to-bottom, left-to-right visual reading rows
    raw_items.sort(key=lambda it: (it["origin"][1], it["bbox"][0]))
    rows: list[list[dict[str, Any]]] = []
    for it in raw_items:
        if not rows:
            rows.append([it])
            continue
        ref = rows[-1][0]
        tol = max(it["font_size"], ref["font_size"]) * 0.45
        if abs(it["origin"][1] - ref["origin"][1]) <= tol:
            rows[-1].append(it)
        else:
            rows.append([it])

    # Merge tight split dual-size currency prices (e.g. '£2,786' at 18pt + '.70' at 12pt) into ONE field
    for row in rows:
        row.sort(key=lambda it: it["bbox"][0])
        merged_row: list[dict[str, Any]] = []
        i = 0
        while i < len(row):
            cur_it = row[i]
            if i + 1 < len(row):
                nxt_it = row[i + 1]
                cur_txt = cur_it["text"].strip()
                nxt_txt = nxt_it["text"].strip()
                gap = float(nxt_it["bbox"][0]) - float(cur_it["bbox"][2])
                vert_overlap = min(float(cur_it["bbox"][3]), float(nxt_it["bbox"][3])) > max(
                    float(cur_it["bbox"][1]), float(nxt_it["bbox"][1])
                )
                if (
                    _INT_PRICE_RE.match(cur_txt)
                    and _DEC_PART_RE.match(nxt_txt)
                    and -2.5 <= gap <= max(4.5, cur_it["font_size"] * 0.45)
                    and vert_overlap
                ):
                    lx0, ly0, lx1, ly1 = [float(v) for v in cur_it["bbox"]]
                    rx0, ry0, rx1, ry1 = [float(v) for v in nxt_it["bbox"]]
                    combined: dict[str, Any] = {
                        **cur_it,
                        "text": f"{cur_txt}{nxt_txt}",
                        "bbox": [
                            round(min(lx0, rx0), 2),
                            round(min(ly0, ry0), 2),
                            round(max(lx1, rx1), 2),
                            round(max(ly1, ry1), 2),
                        ],
                        "orig_parts_bboxes": [list(cur_it["bbox"]), list(nxt_it["bbox"])],
                    }
                    if abs(float(cur_it["font_size"]) - float(nxt_it["font_size"])) > 0.8:
                        combined["decimal_style"] = {
                            "font_size": round(float(nxt_it["font_size"]), 1),
                            "color": nxt_it["color"],
                            "is_bold": bool(nxt_it["is_bold"]),
                            "is_italic": bool(nxt_it["is_italic"]),
                            "font_name": nxt_it.get("font_name", ""),
                            "font_style": nxt_it.get("font_style", "sans"),
                            "baseline_dy": round(float(nxt_it["origin"][1]) - float(cur_it["origin"][1]), 2),
                            "gap": round(max(0.0, rx0 - lx1), 2),
                            "base_int_size": round(float(cur_it["font_size"]), 1),
                        }
                    merged_row.append(combined)
                    i += 2
                    continue
            merged_row.append(cur_it)
            i += 1
        row[:] = merged_row

    ordered: list[dict[str, Any]] = []
    counter = 0
    for row in rows:
        row.sort(key=lambda it: it["bbox"][0])
        for idx_in_row, it in enumerate(row):
            counter += 1
            txt = it["text"]
            label = txt[:18] + ("…" if len(txt) > 18 else "")
            if idx_in_row > 0:
                prev_txt = row[idx_in_row - 1]["text"].strip()
                if prev_txt.endswith((":", "\uff1a")) and len(prev_txt) <= 26 and not txt.endswith((":", "\uff1a")):
                    cleaned = prev_txt.rstrip(":\uff1a").strip()
                    if cleaned:
                        label = cleaned
            it["id"] = f"f_{counter}"
            it["order"] = counter
            it["label"] = label
            it["align"] = "left"
            ordered.append(it)
    _detect_field_alignments(ordered, float(page.rect.width))
    return ordered


_MONEY_RE = re.compile(
    r"^(\(?[+\-\u2212\u2013\xad]?[£$€¥\uffe5]?\s?\d[\d,]*(\.\d+)?\)?|\.\d{1,3}|[+\-\u2212\u2013\xad]?[£$€¥\uffe5])$"
)


def _detect_field_alignments(fields: list[dict[str, Any]], page_w: float) -> None:
    """Detect right-aligned columns, centered headers & split price groups in-place."""
    if not fields:
        return

    # Group into visual rows
    rows: list[list[dict[str, Any]]] = []
    for f in fields:
        if not rows:
            rows.append([f])
            continue
        ref = rows[-1][0]
        tol = max(f["font_size"], ref["font_size"]) * 0.45
        if abs(f["origin"][1] - ref["origin"][1]) <= tol:
            rows[-1].append(f)
        else:
            rows.append([f])

    candidates: list[tuple[int, dict[str, Any]]] = []
    for r_idx, row in enumerate(rows):
        row.sort(key=lambda x: x["bbox"][0])
        if len(row) == 1:
            fx0, _, fx1, _ = row[0]["bbox"]
            if fx0 > page_w * 0.12 and fx1 < page_w * 0.88 and abs(((fx0 + fx1) / 2.0) - (page_w / 2.0)) <= 5.0:
                row[0]["align"] = "center"
        last_f = row[-1]
        x0, _, x1, _ = last_f["bbox"]
        w = x1 - x0
        # Ignore full-width body paragraphs starting on the left
        if x0 < page_w * 0.25 and w > page_w * 0.55:
            continue
        candidates.append((r_idx, last_f))

    # Signal 1: Multiple rows sharing the same right edge x1 (+/- 4.5pt) with varying x0
    for _, f in candidates:
        fx1 = f["bbox"][2]
        cluster = [other for _, other in candidates if abs(other["bbox"][2] - fx1) <= 4.5]
        if len(cluster) >= 2:
            x0s = [c["bbox"][0] for c in cluster]
            if max(x0s) - min(x0s) > 4.0:
                for c in cluster:
                    c["align"] = "right"

    # Signal 2: Standalone right-side monetary / decimal values
    for _, f in candidates:
        x0, _, x1, _ = f["bbox"]
        txt = f["text"].strip()
        if x1 > page_w * 0.58 and x0 > page_w * 0.40 and _MONEY_RE.match(txt):
            f["align"] = "right"

    # Propagate right-alignment leftward along tightly joined price fragments (e.g. -£5,348 + .69)
    for row in rows:
        if len(row) < 2:
            continue
        for k in range(len(row) - 2, -1, -1):
            right_f = row[k + 1]
            cur_f = row[k]
            if right_f.get("align") != "right":
                continue
            gap = right_f["bbox"][0] - cur_f["bbox"][2]
            cur_txt = cur_f["text"].strip()
            if cur_txt.endswith((":", "\uff1a")):
                continue
            has_num_or_curr = bool(re.search(r"[\d£$€¥\uffe5]", cur_txt))
            if gap <= max(8.0, right_f["font_size"] * 1.5) and (_MONEY_RE.match(cur_txt) or has_num_or_curr):
                cur_f["align"] = "right"


def compute_page_reflow(
    base_fields: list[dict[str, Any]],
    overrides: dict[str, dict[str, Any]],
    page_w: float,
    page_h: float,
    embedded_fonts: dict[str, bytes] | None = None,
) -> list[dict[str, Any]]:
    """Compute bidirectional (left/right/center) reflow + manual drag offsets without disturbing untouched text."""
    if not base_fields:
        return []

    max_orig_x1 = max(float(f["bbox"][2]) for f in base_fields)
    right_limit = min(page_w - 18.0, max(180.0, max_orig_x1 + 2.0, page_w - 42.0))
    left_limit = 20.0
    work: list[dict[str, Any]] = []

    for f in base_fields:
        fid = f["id"]
        ov = overrides.get(fid)
        edited = ov is not None
        ov = ov or {}

        base_align = str(f.get("align", "left"))
        text = str(ov.get("text", f["text"]))
        fsize = max(5.0, float(ov.get("font_size", f["font_size"])))
        ffam = str(ov.get("font_family", "auto"))
        bold = bool(ov.get("bold", f["is_bold"]))
        italic = bool(ov.get("italic", f["is_italic"]))
        color = str(ov.get("color", f["color"]))
        bg_color = str(ov.get("bg_color", f["bg_color"]))
        align = str(ov.get("align", base_align))
        offset_x = float(ov.get("offset_x", 0.0))
        offset_y = float(ov.get("offset_y", 0.0))
        moved = abs(offset_x) > 0.1 or abs(offset_y) > 0.1

        ox0, oy0, ox1, oy1 = [float(v) for v in f["bbox"]]
        orig_w = max(4.0, ox1 - ox0)
        orig_h = max(6.0, oy1 - oy0)
        orig_bx, orig_by = [float(v) for v in f["origin"]]
        baseline_offset = orig_by - oy0

        weight_changed = bold != bool(f["is_bold"]) or italic != bool(f["is_italic"])
        font = _resolve_edit_font(
            text or f["text"],
            font_family=ffam,
            orig_font_name=f["font_name"],
            bold=bold,
            italic=italic,
            embedded_fonts=embedded_fonts,
            weight_changed=weight_changed,
        )

        text_changed = (
            text != f["text"]
            or abs(fsize - float(f["font_size"])) > 0.05
            or ffam != "auto"
            or bold != bool(f["is_bold"])
            or italic != bool(f["is_italic"])
            or align != base_align
        )

        dec_style = f.get("decimal_style")
        dec_match = _DUAL_PRICE_SPLIT_RE.match(text.strip()) if (dec_style and "\n" not in text) else None

        if text_changed:
            if dec_style and dec_match:
                int_part, dec_part = dec_match.group(1), dec_match.group(2)
                dec_ratio = fsize / max(1.0, float(dec_style.get("base_int_size", fsize)))
                dec_size = max(4.0, float(dec_style["font_size"]) * dec_ratio)
                dec_gap = float(dec_style.get("gap", 0.0)) * dec_ratio
                dec_font = _resolve_edit_font(
                    dec_part,
                    font_family=ffam if ffam != "auto" else "auto",
                    orig_font_name=dec_style.get("font_name", ""),
                    bold=bool(ov.get("bold", dec_style.get("is_bold", bold))),
                    italic=bool(ov.get("italic", dec_style.get("is_italic", italic))),
                    embedded_fonts=embedded_fonts,
                    weight_changed=("bold" in ov or "italic" in ov),
                )
                total_w = (
                    font.text_length(int_part, fontsize=fsize)
                    + dec_gap
                    + dec_font.text_length(dec_part, fontsize=dec_size)
                )
                lines = [text.strip()]
                new_w = total_w
                if align == "right":
                    new_x1 = ox1
                    new_x0 = max(left_limit, ox1 - total_w)
                elif align == "center":
                    cx = (ox0 + ox1) / 2.0
                    new_x0 = max(left_limit, cx - total_w / 2.0)
                    new_x1 = new_x0 + total_w
                else:
                    new_x0 = ox0
                    new_x1 = ox0 + total_w
                line_xs = [new_x0]
            elif align == "right":
                avail_w = max(48.0, ox1 - left_limit)
                lines = _wrap_text_to_width(font, text, fsize, avail_w) if text.strip() else [""]
                line_ws = [font.text_length(ln, fontsize=fsize) if ln else 0.0 for ln in lines]
                new_w = max(line_ws, default=0.0)
                new_x1 = ox1
                new_x0 = max(left_limit, ox1 - new_w) if text.strip() else ox1
                line_xs = [max(left_limit, ox1 - lw) for lw in line_ws]
            elif align == "center":
                cx = (ox0 + ox1) / 2.0
                avail_w = max(48.0, right_limit - left_limit)
                lines = _wrap_text_to_width(font, text, fsize, avail_w) if text.strip() else [""]
                line_ws = [font.text_length(ln, fontsize=fsize) if ln else 0.0 for ln in lines]
                new_w = max(line_ws, default=0.0)
                line_xs = [max(left_limit, cx - lw / 2.0) for lw in line_ws]
                new_x0 = min(line_xs) if line_xs else ox0
                new_x1 = max((lx + lw for lx, lw in zip(line_xs, line_ws)), default=ox1)
            else:
                avail_w = max(48.0, right_limit - ox0)
                lines = _wrap_text_to_width(font, text, fsize, avail_w) if text.strip() else [""]
                new_w = max((font.text_length(ln, fontsize=fsize) for ln in lines), default=0.0)
                new_x0 = ox0
                new_x1 = ox0 + new_w
                line_xs = [ox0] * len(lines)

            if not text.strip():
                new_w = 0.0
                new_h = orig_h
            elif len(lines) == 1:
                new_h = max(orig_h, fsize * 1.15)
            else:
                new_h = max(orig_h, (len(lines) - 1) * fsize * 1.28 + fsize * 1.2)
        else:
            lines = text.split("\n")
            new_w = orig_w
            new_h = orig_h
            new_x0 = ox0
            new_x1 = ox1
            line_xs = [ox0] * len(lines)

        work.append(
            {
                "id": fid,
                "order": f["order"],
                "label": f["label"],
                "orig_text": f["text"],
                "text": text,
                "orig_bbox": [ox0, oy0, ox1, oy1],
                "orig_parts_bboxes": f.get("orig_parts_bboxes"),
                "decimal_style": dec_style,
                "is_ocr": bool(f.get("is_ocr", False)),
                "orig_origin": [orig_bx, orig_by],
                "baseline_offset": baseline_offset,
                "new_x0": new_x0,
                "new_y0": oy0,
                "new_x1": new_x1,
                "new_y1": oy0 + new_h,
                "new_w": new_w,
                "new_h": new_h,
                "lines": lines,
                "line_xs": line_xs,
                "font": font,
                "font_name": f["font_name"],
                "font_style": f["font_style"],
                "font_family": ffam,
                "font_size": fsize,
                "color": color,
                "is_bold": bold,
                "is_italic": italic,
                "bg_color": bg_color,
                "align": align,
                "edited": text_changed,
                "moved": moved,
                "offset_x": offset_x,
                "offset_y": offset_y,
                "shifted_x": False,
                "shifted_y": False,
            }
        )

    # Group into visual rows based on original baseline Y
    rows: list[list[dict[str, Any]]] = []
    for item in sorted(work, key=lambda x: (x["orig_origin"][1], x["orig_bbox"][0])):
        if not rows:
            rows.append([item])
            continue
        ref = rows[-1][0]
        tol = max(item["font_size"], ref["font_size"]) * 0.45
        if abs(item["orig_origin"][1] - ref["orig_origin"][1]) <= tol:
            rows[-1].append(item)
        else:
            rows.append([item])

    # Pass 1A: Left-to-right push for left/center aligned fields
    for row in rows:
        row.sort(key=lambda x: x["orig_bbox"][0])
        row_left_x = row[0]["orig_bbox"][0]
        for i in range(1, len(row)):
            prev = row[i - 1]
            cur = row[i]
            if prev["align"] == "right" or cur["moved"]:
                continue
            orig_gap = max(0.0, cur["orig_bbox"][0] - prev["orig_bbox"][2])
            min_gap = max(3.5, min(orig_gap if orig_gap > 0 else 4.0, prev["font_size"] * 0.85))
            prev_last_x1 = prev["line_xs"][-1] + (
                prev["font"].text_length(prev["lines"][-1], fontsize=prev["font_size"])
                if (prev["edited"] or prev["shifted_x"]) and prev["lines"] and prev["lines"][-1]
                else prev["new_w"]
            )
            if prev["edited"] or prev["shifted_x"]:
                is_inline_neighbor = orig_gap <= prev["font_size"] * 2.5
                if is_inline_neighbor:
                    target_x0 = prev_last_x1 + orig_gap
                elif prev_last_x1 + min_gap > cur["orig_bbox"][0]:
                    target_x0 = prev_last_x1 + min_gap
                else:
                    target_x0 = cur["orig_bbox"][0]

                if abs(target_x0 - cur["new_x0"]) > 0.2:
                    cur["shifted_x"] = True
                    avail_first = right_limit - target_x0
                    avail_rest = max(48.0, right_limit - row_left_x)
                    if avail_first < max(36.0, cur["font_size"] * 3.5):
                        cur["new_x0"] = row_left_x
                        cur["new_y0"] = max(cur["new_y0"], prev["new_y1"] + 2.0)
                        cur["shifted_y"] = True
                        lines = _wrap_text_to_width(cur["font"], cur["text"], cur["font_size"], avail_rest) if cur["text"].strip() else [""]
                        cur["lines"] = lines
                        cur["line_xs"] = [row_left_x] * len(lines)
                        cur["new_w"] = max((cur["font"].text_length(ln, fontsize=cur["font_size"]) for ln in lines), default=0.0)
                        cur["new_h"] = max(cur["new_h"], (len(lines) - 1) * cur["font_size"] * 1.28 + cur["font_size"] * 1.2)
                        cur["new_x1"] = row_left_x + cur["new_w"]
                    else:
                        cur["new_x0"] = target_x0
                        if cur["edited"] or target_x0 + cur["new_w"] > right_limit:
                            lines = _wrap_text_first_and_rest(
                                cur["font"], cur["text"], cur["font_size"], avail_first, avail_rest
                            ) if cur["text"].strip() else [""]
                            cur["lines"] = lines
                            cur["line_xs"] = [target_x0] + [row_left_x] * max(0, len(lines) - 1)
                            right_ends = [
                                lx + cur["font"].text_length(ln, fontsize=cur["font_size"])
                                for lx, ln in zip(cur["line_xs"], lines)
                            ]
                            cur["new_x1"] = max(right_ends, default=target_x0)
                            cur["new_w"] = max(4.0, cur["new_x1"] - min(cur["line_xs"]))
                            if len(lines) > 1:
                                cur["new_h"] = max(cur["new_h"], (len(lines) - 1) * cur["font_size"] * 1.28 + cur["font_size"] * 1.2)
                        else:
                            cur["line_xs"] = [target_x0] * len(cur["lines"])
                            cur["new_x1"] = target_x0 + cur["new_w"]
                    cur["new_y1"] = cur["new_y0"] + cur["new_h"]

    # Pass 1B: Right-to-left push for right-aligned columns & split price segments (e.g. -£5,348 + .69)
    for row in rows:
        row.sort(key=lambda x: x["orig_bbox"][0])
        for i in range(len(row) - 2, -1, -1):
            right_item = row[i + 1]
            cur = row[i]
            if right_item["align"] != "right" or cur["moved"]:
                continue
            orig_gap = max(0.0, right_item["orig_bbox"][0] - cur["orig_bbox"][2])
            if not (right_item["edited"] or right_item["shifted_x"] or cur["edited"]):
                continue

            is_tight_price_pair = orig_gap <= max(8.0, right_item["font_size"] * 1.6) and cur["align"] == "right"
            min_gap = orig_gap if is_tight_price_pair else max(4.0, min(orig_gap, right_item["font_size"] * 0.85))
            if is_tight_price_pair:
                target_x1 = right_item["new_x0"] - orig_gap
            elif cur["new_x1"] + min_gap > right_item["new_x0"]:
                target_x1 = right_item["new_x0"] - min_gap
            else:
                continue

            dx = target_x1 - cur["new_x1"]
            if abs(dx) > 0.2:
                if cur["new_x0"] + dx < left_limit:
                    dx = left_limit - cur["new_x0"]
                cur["new_x0"] += dx
                cur["new_x1"] += dx
                cur["line_xs"] = [lx + dx for lx in cur["line_xs"]]
                cur["shifted_x"] = True

    # Pass 2: Vertical push-down ONLY when an un-moved field grew taller or shifted vertically
    for r_idx, row in enumerate(rows):
        for f_item in row:
            if f_item["moved"]:
                continue
            grew_or_dropped = (f_item["new_y1"] > f_item["orig_bbox"][3] + 0.5) or f_item["shifted_y"]
            if not grew_or_dropped:
                continue
            f_left = min(f_item["line_xs"]) if f_item["line_xs"] else f_item["new_x0"]
            for r2_idx in range(r_idx + 1, len(rows)):
                row2 = rows[r2_idx]
                needed_push = 0.0
                for g_item in row2:
                    if g_item["moved"]:
                        continue
                    g_left = min(g_item["line_xs"]) if g_item["line_xs"] else g_item["new_x0"]
                    horiz_overlap = not (
                        f_item["new_x1"] + 2.0 < g_left
                        or g_item["new_x1"] + 2.0 < f_left
                    )
                    if not horiz_overlap:
                        continue
                    orig_vgap = g_item["orig_bbox"][1] - f_item["orig_bbox"][3]
                    min_vgap = max(0.5, min(orig_vgap, max(2.0, f_item["font_size"] * 0.25))) if orig_vgap >= 0 else 0.5
                    if f_item["new_y1"] + min_vgap > g_item["new_y0"]:
                        needed_push = max(needed_push, (f_item["new_y1"] + min_vgap) - g_item["new_y0"])
                if needed_push > 0.2:
                    for g_item in row2:
                        if g_item["moved"]:
                            continue
                        g_item["new_y0"] += needed_push
                        g_item["new_y1"] += needed_push
                        g_item["shifted_y"] = True

    # Apply manual drag offsets (offset_x, offset_y) clamped to page bounds
    for item in work:
        if item["moved"]:
            dx = item["offset_x"]
            dy = item["offset_y"]
            w_span = max(4.0, item["new_x1"] - item["new_x0"])
            h_span = max(6.0, item["new_y1"] - item["new_y0"])
            clamped_x0 = max(4.0, min(page_w - 4.0 - min(w_span, page_w - 8.0), item["new_x0"] + dx))
            clamped_y0 = max(4.0, min(page_h - 4.0 - min(h_span, page_h - 8.0), item["new_y0"] + dy))
            actual_dx = clamped_x0 - item["new_x0"]
            actual_dy = clamped_y0 - item["new_y0"]
            item["new_x0"] += actual_dx
            item["new_x1"] += actual_dx
            item["line_xs"] = [lx + actual_dx for lx in item["line_xs"]]
            item["new_y0"] += actual_dy
            item["new_y1"] += actual_dy

    # Pass 3: Assemble output objects in original reading order
    result: list[dict[str, Any]] = []
    for item in sorted(work, key=lambda x: x["order"]):
        ox0, oy0, _, _ = item["orig_bbox"]
        shifted = (not item["moved"]) and (
            abs(item["new_x0"] - ox0) > 0.3
            or abs(item["new_y0"] - oy0) > 0.3
        )
        dirty = item["edited"] or shifted or item["moved"]
        min_x0 = min(item["line_xs"]) if item["line_xs"] else item["new_x0"]
        new_origin_x = item["line_xs"][0] if item["line_xs"] else item["new_x0"]
        new_origin_y = item["new_y0"] + item["baseline_offset"]
        result.append(
            {
                "id": item["id"],
                "order": item["order"],
                "label": item["label"],
                "orig_text": item["orig_text"],
                "text": item["text"],
                "orig_bbox": [round(v, 2) for v in item["orig_bbox"]],
                "bbox": [
                    round(min_x0, 2),
                    round(item["new_y0"], 2),
                    round(max(min_x0 + 6.0, item["new_x1"]), 2),
                    round(item["new_y1"], 2),
                ],
                "origin": [round(new_origin_x, 2), round(new_origin_y, 2)],
                "lines": item["lines"],
                "line_xs": [round(x, 2) for x in item["line_xs"]],
                "font_name": item["font_name"],
                "font_style": item["font_style"],
                "font_family": item["font_family"],
                "font_size": round(item["font_size"], 1),
                "color": item["color"],
                "is_bold": item["is_bold"],
                "is_italic": item["is_italic"],
                "bg_color": item["bg_color"],
                "align": item["align"],
                "decimal_style": item.get("decimal_style"),
                "orig_parts_bboxes": item.get("orig_parts_bboxes"),
                "is_ocr": bool(item.get("is_ocr", False)),
                "edited": item["edited"],
                "moved": item["moved"],
                "offset_x": round(item["offset_x"], 2),
                "offset_y": round(item["offset_y"], 2),
                "shifted": shifted,
                "dirty": dirty,
            }
        )
    return result


def _safe_redact_rect(page_rect: fitz.Rect, bbox: list[float] | tuple[float, float, float, float]) -> fitz.Rect:
    """Inset redaction rect inside glyph bounds so adjacent 0pt-gap lines are never wiped."""
    ox0, oy0, ox1, oy1 = [float(v) for v in bbox]
    w = max(1.0, ox1 - ox0)
    h = max(1.0, oy1 - oy0)
    h_inset = min(0.35, w * 0.12)
    v_inset = min(2.2, h * 0.22)
    x0 = max(0.0, ox0 + h_inset)
    y0 = max(0.0, oy0 + v_inset)
    x1 = min(page_rect.width, max(x0 + 1.0, ox1 - h_inset))
    y1 = min(page_rect.height, max(y0 + 1.0, oy1 - v_inset))
    return fitz.Rect(x0, y0, x1, y1)


def _apply_text_redactions(page: fitz.Page) -> None:
    """Apply redactions removing ONLY text, preserving images, backgrounds, and vector borders."""
    if hasattr(fitz, "PDF_REDACT_LINE_ART_NONE"):
        page.apply_redactions(
            images=fitz.PDF_REDACT_IMAGE_NONE,
            graphics=fitz.PDF_REDACT_LINE_ART_NONE,
        )
    else:
        page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE)


class PDFDocumentSession:
    """Thread-safe active PDF session with clean base pages, auto-reflow field overrides, undo/redo, overlays, and export."""

    MAX_UNDO = 30

    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.doc: fitz.Document | None = None
        self.filename: str = ""
        self.source_ext: str = ".pdf"
        self.is_image_source: bool = False
        self.page_ids: list[str] = []
        self.base_pages: dict[str, bytes] = {}
        self.base_fields: dict[str, list[dict[str, Any]]] = {}
        self.base_font_buffers: dict[str, dict[str, bytes]] = {}
        self.field_overrides: dict[str, dict[str, dict[str, Any]]] = {}
        self.undo_stack: list[tuple[bytes, list[str], dict[str, bytes], dict[str, dict[str, dict[str, Any]]]]] = []
        self.redo_stack: list[tuple[bytes, list[str], dict[str, bytes], dict[str, dict[str, dict[str, Any]]]]] = []

    def close(self) -> None:
        with self.lock:
            if self.doc is not None:
                try:
                    self.doc.close()
                except Exception:
                    pass
                self.doc = None
            self.filename = ""
            self.page_ids.clear()
            self.base_pages.clear()
            self.base_fields.clear()
            self.base_font_buffers.clear()
            self.field_overrides.clear()
            self.undo_stack.clear()
            self.redo_stack.clear()

    def _ensure_doc(self) -> fitz.Document:
        if self.doc is None:
            raise ValueError("No document is open yet")
        return self.doc

    def _validate_index(self, index: int) -> None:
        doc = self._ensure_doc()
        if index < 0 or index >= len(doc):
            raise ValueError(f"Page index out of range: {index}")

    def _extract_single_page_bytes(self, src_doc: fitz.Document, index: int) -> bytes:
        tmp = fitz.open()
        try:
            tmp.insert_pdf(src_doc, from_page=index, to_page=index)
            return tmp.tobytes(garbage=1)
        finally:
            tmp.close()

    def _sync_base_page(self, index: int) -> None:
        doc = self._ensure_doc()
        pid = self.page_ids[index]
        self.base_pages[pid] = self._extract_single_page_bytes(doc, index)
        self.base_fields.pop(pid, None)
        self.base_font_buffers.pop(pid, None)
        self.field_overrides.pop(pid, None)

    def _get_base_fields_for_page(self, index: int) -> tuple[list[dict[str, Any]], float, float]:
        doc = self._ensure_doc()
        pid = self.page_ids[index]
        if pid not in self.base_pages:
            self.base_pages[pid] = self._extract_single_page_bytes(doc, index)
        if pid not in self.base_fields:
            bdoc = fitz.open(stream=self.base_pages[pid], filetype="pdf")
            try:
                bpage = bdoc[0]
                self.base_fields[pid] = _extract_page_fields(bpage)
                self.base_font_buffers[pid] = _extract_page_font_buffers(bdoc, bpage)
            finally:
                bdoc.close()
        rect = doc[index].rect
        return self.base_fields[pid], float(rect.width), float(rect.height)

    def _rebuild_page_from_base(self, index: int) -> list[dict[str, Any]]:
        doc = self._ensure_doc()
        pid = self.page_ids[index]
        base_fields, pw, ph = self._get_base_fields_for_page(index)
        embedded_fonts = self.base_font_buffers.get(pid)
        base_map = {bf["id"]: bf for bf in base_fields}
        overrides = self.field_overrides.get(pid, {})
        reflowed = compute_page_reflow(base_fields, overrides, pw, ph, embedded_fonts=embedded_fonts)

        bdoc = fitz.open(stream=self.base_pages[pid], filetype="pdf")
        try:
            page = bdoc[0]
            page_rect = page.rect
            dirty_items = [it for it in reflowed if it["dirty"]]
            if dirty_items:
                native_dirty = [it for it in dirty_items if not it.get("is_ocr")]
                ocr_dirty = [it for it in dirty_items if it.get("is_ocr")]

                if native_dirty:
                    for it in native_dirty:
                        part_boxes = it.get("orig_parts_bboxes") or [it["orig_bbox"]]
                        for pb in part_boxes:
                            r = _safe_redact_rect(page_rect, pb)
                            page.add_redact_annot(r, fill=False)
                    _apply_text_redactions(page)

                for it in ocr_dirty:
                    bg_rgb = hex_to_rgb_float(it.get("bg_color"), (1.0, 1.0, 1.0))
                    part_boxes = it.get("orig_parts_bboxes") or [it["orig_bbox"]]
                    for pb in part_boxes:
                        ox0, oy0, ox1, oy1 = [float(v) for v in pb]
                        cover = fitz.Rect(
                            max(0.0, ox0 - 1.2),
                            max(0.0, oy0 - 1.0),
                            min(page_rect.width, ox1 + 1.2),
                            min(page_rect.height, oy1 + 1.0),
                        )
                        page.draw_rect(cover, color=None, fill=bg_rgb, overlay=True)

                for it in dirty_items:
                    if not it["text"].strip():
                        continue
                    fsize = max(5.0, float(it["font_size"]))
                    text_rgb = hex_to_rgb_float(it["color"], (0.09, 0.1, 0.13))
                    bf = base_map.get(it["id"]) or {}
                    ov_item = overrides.get(it["id"], {})
                    wt_changed = (
                        bool(it["is_bold"]) != bool(bf.get("is_bold", it["is_bold"]))
                        or bool(it["is_italic"]) != bool(bf.get("is_italic", it["is_italic"]))
                    )
                    font = _resolve_edit_font(
                        it["text"],
                        font_family=it["font_family"],
                        orig_font_name=it["font_name"],
                        bold=it["is_bold"],
                        italic=it["is_italic"],
                        embedded_fonts=embedded_fonts,
                        weight_changed=wt_changed,
                    )
                    base_x, base_y = it["origin"]
                    line_xs = it.get("line_xs") or [base_x] * len(it["lines"])

                    dec_style = it.get("decimal_style")
                    dec_m = (
                        _DUAL_PRICE_SPLIT_RE.match(it["lines"][0].strip())
                        if dec_style and len(it["lines"]) == 1
                        else None
                    )
                    if dec_style and dec_m:
                        int_part, dec_part = dec_m.group(1), dec_m.group(2)
                        dec_ratio = fsize / max(1.0, float(dec_style.get("base_int_size", fsize)))
                        dec_size = max(4.0, float(dec_style["font_size"]) * dec_ratio)
                        dec_gap = float(dec_style.get("gap", 0.0)) * dec_ratio
                        dec_dy = float(dec_style.get("baseline_dy", 0.0)) * dec_ratio
                        dec_font = _resolve_edit_font(
                            dec_part,
                            font_family=it["font_family"] if it["font_family"] != "auto" else "auto",
                            orig_font_name=dec_style.get("font_name", ""),
                            bold=bool(ov_item.get("bold", dec_style.get("is_bold", it["is_bold"]))),
                            italic=bool(ov_item.get("italic", dec_style.get("is_italic", it["is_italic"]))),
                            embedded_fonts=embedded_fonts,
                            weight_changed=("bold" in ov_item or "italic" in ov_item),
                        )
                        dec_rgb = (
                            text_rgb
                            if it["color"] != (dec_style.get("color") or it["color"]) and overrides.get(it["id"], {}).get("color")
                            else hex_to_rgb_float(dec_style.get("color", it["color"]), text_rgb)
                        )
                        draw_x = max(2.0, float(line_xs[0]))
                        draw_y = min(page_rect.height - 2.0, base_y)
                        tw_int = fitz.TextWriter(page_rect)
                        tw_int.append(fitz.Point(draw_x, draw_y), int_part, font=font, fontsize=fsize)
                        tw_int.write_text(page, color=text_rgb)

                        int_w = font.text_length(int_part, fontsize=fsize)
                        tw_dec = fitz.TextWriter(page_rect)
                        tw_dec.append(
                            fitz.Point(draw_x + int_w + dec_gap, min(page_rect.height - 2.0, draw_y + dec_dy)),
                            dec_part,
                            font=dec_font,
                            fontsize=dec_size,
                        )
                        tw_dec.write_text(page, color=dec_rgb)
                    else:
                        tw = fitz.TextWriter(page_rect)
                        line_step = fsize * 1.28
                        for li, ln in enumerate(it["lines"]):
                            if not ln:
                                continue
                            draw_x = max(2.0, float(line_xs[li]) if li < len(line_xs) else base_x)
                            draw_y = min(page_rect.height - 2.0, base_y + li * line_step)
                            tw.append(fitz.Point(draw_x, draw_y), ln, font=font, fontsize=fsize)
                        tw.write_text(page, color=text_rgb)

            # Replace page at `index` cleanly
            doc.insert_pdf(bdoc, from_page=0, to_page=0, start_at=index)
            doc.delete_page(index + 1)
            return reflowed
        finally:
            bdoc.close()

    def _snapshot(self) -> None:
        if self.doc is None:
            return
        snap_bytes = self.doc.tobytes(garbage=1)
        self.undo_stack.append(
            (
                snap_bytes,
                list(self.page_ids),
                dict(self.base_pages),
                copy.deepcopy(self.field_overrides),
            )
        )
        if len(self.undo_stack) > self.MAX_UNDO:
            self.undo_stack.pop(0)
        self.redo_stack.clear()

    def new_blank(self, width: float = 595.0, height: float = 842.0, filename: str = "Untitled.pdf") -> dict[str, Any]:
        with self.lock:
            if self.doc is not None:
                self.doc.close()
            self.doc = fitz.open()
            self.doc.new_page(width=width, height=height)
            self.filename = filename
            self.source_ext = ".pdf"
            self.is_image_source = False
            self.page_ids = [uuid.uuid4().hex[:12]]
            self.base_pages.clear()
            self.base_fields.clear()
            self.field_overrides.clear()
            self._sync_base_page(0)
            self.undo_stack.clear()
            self.redo_stack.clear()
            return self.get_info()

    def open_file(self, data: bytes, filename: str, page_size: str = "fit") -> dict[str, Any]:
        ext = os.path.splitext(filename.lower())[1] or ".pdf"
        pdf_bytes = convert_to_pdf_bytes(data, filename, page_size=page_size)
        new_doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        base_name = os.path.splitext(os.path.basename(filename))[0] or "Document"
        with self.lock:
            if self.doc is not None:
                self.doc.close()
            self.doc = new_doc
            self.filename = f"{base_name}.pdf"
            self.source_ext = ext
            self.is_image_source = ext in IMAGE_EXTS
            self.page_ids = [uuid.uuid4().hex[:12] for _ in range(len(self.doc))]
            self.base_pages.clear()
            self.base_fields.clear()
            self.field_overrides.clear()
            for idx in range(len(self.doc)):
                self._sync_base_page(idx)
            self.undo_stack.clear()
            self.redo_stack.clear()
            return self.get_info()

    def insert_file(
        self,
        data: bytes,
        filename: str,
        insert_after: int | None = None,
        page_size: str = "a4",
    ) -> dict[str, Any]:
        pdf_bytes = convert_to_pdf_bytes(data, filename, page_size=page_size)
        src_doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        try:
            with self.lock:
                if self.doc is None:
                    self.doc = fitz.open()
                    self.filename = f"{os.path.splitext(os.path.basename(filename))[0] or 'Merged'}.pdf"
                    self.page_ids = []
                    self.base_pages.clear()
                    self.base_fields.clear()
                    self.field_overrides.clear()
                    self.undo_stack.clear()
                    self.redo_stack.clear()
                else:
                    self._snapshot()

                total = len(self.doc)
                if insert_after is None or insert_after >= total - 1:
                    start_at = total
                    self.doc.insert_pdf(src_doc)
                else:
                    start_at = max(0, insert_after + 1)
                    self.doc.insert_pdf(src_doc, start_at=start_at)

                added_ids = [uuid.uuid4().hex[:12] for _ in range(len(src_doc))]
                self.page_ids[start_at:start_at] = added_ids
                for offset in range(len(added_ids)):
                    self._sync_base_page(start_at + offset)
                return self.get_info()
        finally:
            src_doc.close()

    def get_info(self) -> dict[str, Any]:
        with self.lock:
            if self.doc is None:
                return {
                    "has_doc": False,
                    "filename": "",
                    "page_count": 0,
                    "can_undo": False,
                    "can_redo": False,
                    "pages": [],
                }
            pages = []
            for idx, page in enumerate(self.doc):
                rect = page.rect
                pages.append(
                    {
                        "index": idx,
                        "page_id": self.page_ids[idx],
                        "width": round(rect.width, 2),
                        "height": round(rect.height, 2),
                        "rotation": page.rotation,
                    }
                )
            return {
                "has_doc": True,
                "filename": self.filename,
                "source_ext": self.source_ext,
                "is_image_source": self.is_image_source,
                "page_count": len(self.doc),
                "can_undo": len(self.undo_stack) > 0,
                "can_redo": len(self.redo_stack) > 0,
                "pages": pages,
            }

    def render_page(self, index: int, zoom: float = 2.0) -> bytes:
        with self.lock:
            self._validate_index(index)
            assert self.doc is not None
            z = max(0.5, min(4.0, float(zoom)))
            page = self.doc[index]
            pix = page.get_pixmap(matrix=fitz.Matrix(z, z), alpha=False)
            return pix.tobytes("png")

    def render_thumb(self, index: int, max_w: int = 240) -> bytes:
        with self.lock:
            self._validate_index(index)
            assert self.doc is not None
            page = self.doc[index]
            w = max(1.0, page.rect.width)
            scale = min(1.0, max(60.0, float(max_w)) / w)
            pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
            return pix.tobytes("png")

    def get_page_fields(self, index: int) -> list[dict[str, Any]]:
        with self.lock:
            self._validate_index(index)
            pid = self.page_ids[index]
            base_fields, pw, ph = self._get_base_fields_for_page(index)
            overrides = self.field_overrides.get(pid, {})
            return compute_page_reflow(
                base_fields,
                overrides,
                pw,
                ph,
                embedded_fonts=self.base_font_buffers.get(pid),
            )

    def extract_text_blocks(self, index: int) -> list[dict[str, Any]]:
        return self.get_page_fields(index)

    def update_page_field(
        self,
        index: int,
        field_id: str,
        updates: dict[str, Any],
    ) -> dict[str, Any]:
        with self.lock:
            self._validate_index(index)
            pid = self.page_ids[index]
            base_fields, _, _ = self._get_base_fields_for_page(index)
            base_match = next((f for f in base_fields if f["id"] == field_id), None)
            if base_match is None:
                raise ValueError(f"Field not found: {field_id}")

            self._snapshot()
            page_ov = self.field_overrides.setdefault(pid, {})
            cur_ov = dict(page_ov.get(field_id, {}))

            for key in ("text", "font_size", "font_family", "color", "bold", "italic", "align", "bg_color", "offset_x", "offset_y"):
                if key in updates and updates[key] is not None:
                    cur_ov[key] = updates[key]

            # If text, style, and position match base exactly, remove override so it resets cleanly
            base_align = str(base_match.get("align", "left"))
            if (
                str(cur_ov.get("text", base_match["text"])) == base_match["text"]
                and float(cur_ov.get("font_size", base_match["font_size"])) == float(base_match["font_size"])
                and str(cur_ov.get("font_family", "auto")) == "auto"
                and bool(cur_ov.get("bold", base_match["is_bold"])) == bool(base_match["is_bold"])
                and bool(cur_ov.get("italic", base_match["is_italic"])) == bool(base_match["is_italic"])
                and str(cur_ov.get("color", base_match["color"])) == base_match["color"]
                and str(cur_ov.get("bg_color", base_match["bg_color"])) == base_match["bg_color"]
                and str(cur_ov.get("align", base_align)) == base_align
                and abs(float(cur_ov.get("offset_x", 0.0))) <= 0.1
                and abs(float(cur_ov.get("offset_y", 0.0))) <= 0.1
            ):
                page_ov.pop(field_id, None)
            else:
                page_ov[field_id] = cur_ov

            fields = self._rebuild_page_from_base(index)
            return {"doc": self.get_info(), "fields": fields}

    def reset_page_fields(self, index: int) -> dict[str, Any]:
        with self.lock:
            self._validate_index(index)
            pid = self.page_ids[index]
            if self.field_overrides.get(pid):
                self._snapshot()
                self.field_overrides.pop(pid, None)
                fields = self._rebuild_page_from_base(index)
            else:
                fields = self.get_page_fields(index)
            return {"doc": self.get_info(), "fields": fields}

    def export_fields_json(self) -> dict[str, Any]:
        with self.lock:
            doc = self._ensure_doc()
            pages_out: list[dict[str, Any]] = []
            for idx in range(len(doc)):
                fields = self.get_page_fields(idx)
                pages_out.append(
                    {
                        "page_index": idx,
                        "page_id": self.page_ids[idx],
                        "fields": [
                            {
                                "id": f["id"],
                                "order": f["order"],
                                "label": f["label"],
                                "text": f["text"],
                            }
                            for f in fields
                        ],
                    }
                )
            return {"filename": self.filename, "pages": pages_out}

    def import_fields_json(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self.lock:
            doc = self._ensure_doc()
            self._snapshot()
            updated_count = 0
            touched_indices: set[int] = set()

            if isinstance(payload.get("pages"), list):
                for p_entry in payload["pages"]:
                    if not isinstance(p_entry, dict):
                        continue
                    idx = p_entry.get("page_index")
                    if idx is None and p_entry.get("page_id") in self.page_ids:
                        idx = self.page_ids.index(p_entry["page_id"])
                    if idx is None or not (0 <= int(idx) < len(doc)):
                        continue
                    idx = int(idx)
                    pid = self.page_ids[idx]
                    base_fields, _, _ = self._get_base_fields_for_page(idx)
                    valid_ids = {f["id"]: f for f in base_fields}
                    for f_entry in p_entry.get("fields", []):
                        if not isinstance(f_entry, dict):
                            continue
                        fid = f_entry.get("id")
                        if fid in valid_ids and "text" in f_entry:
                            self.field_overrides.setdefault(pid, {})[fid] = {
                                **self.field_overrides.get(pid, {}).get(fid, {}),
                                "text": str(f_entry["text"]),
                            }
                            updated_count += 1
                            touched_indices.add(idx)
            elif isinstance(payload.get("fields"), dict):
                # Flat { field_id: value } applied to page 0 by default
                pid = self.page_ids[0]
                base_fields, _, _ = self._get_base_fields_for_page(0)
                valid_ids = {f["id"]: f for f in base_fields}
                for fid, val in payload["fields"].items():
                    if fid in valid_ids:
                        self.field_overrides.setdefault(pid, {})[fid] = {
                            **self.field_overrides.get(pid, {}).get(fid, {}),
                            "text": str(val),
                        }
                        updated_count += 1
                        touched_indices.add(0)

            for idx in sorted(touched_indices):
                self._rebuild_page_from_base(idx)
            return {"doc": self.get_info(), "updated_count": updated_count}

    def edit_text_in_place(
        self,
        index: int,
        bbox: list[float],
        new_text: str,
        font_size: float = 12.0,
        color: str = "#161922",
        font_family: str = "auto",
        bold: bool = False,
        italic: bool = False,
        align: str = "left",
        bg_color: str = "#ffffff",
        origin: list[float] | None = None,
        orig_font_name: str = "",
        field_id: str | None = None,
    ) -> dict[str, Any]:
        with self.lock:
            self._validate_index(index)
            if field_id:
                res = self.update_page_field(
                    index,
                    field_id,
                    {
                        "text": new_text,
                        "font_size": font_size,
                        "color": color,
                        "font_family": font_family,
                        "bold": bold,
                        "italic": italic,
                        "align": align,
                        "bg_color": bg_color,
                    },
                )
                return res["doc"]

            # Fallback matching closest field by bbox center if field_id omitted
            cur_fields = self.get_page_fields(index)
            if len(bbox) == 4 and cur_fields:
                cx = (float(bbox[0]) + float(bbox[2])) / 2.0
                cy = (float(bbox[1]) + float(bbox[3])) / 2.0
                for f in cur_fields:
                    fx0, fy0, fx1, fy1 = f["bbox"]
                    if abs(((fx0 + fx1) / 2.0) - cx) < 3.0 and abs(((fy0 + fy1) / 2.0) - cy) < 3.0:
                        res = self.update_page_field(
                            index,
                            f["id"],
                            {
                                "text": new_text,
                                "font_size": font_size,
                                "color": color,
                                "font_family": font_family,
                                "bold": bold,
                                "italic": italic,
                                "align": align,
                                "bg_color": bg_color,
                            },
                        )
                        return res["doc"]

            assert self.doc is not None
            if len(bbox) != 4:
                raise ValueError("Invalid text box coordinates")

            self._snapshot()
            page = self.doc[index]
            page_rect = page.rect

            x0, y0, x1, y1 = [float(v) for v in bbox]
            redact_rect = _safe_redact_rect(page_rect, (x0, y0, x1, y1))
            page.add_redact_annot(redact_rect, fill=False)
            _apply_text_redactions(page)

            if new_text.strip():
                fsize = max(5.0, float(font_size))
                text_rgb = hex_to_rgb_float(color, (0.09, 0.1, 0.13))
                font = _resolve_edit_font(
                    new_text,
                    font_family=font_family,
                    orig_font_name=orig_font_name,
                    bold=bold,
                    italic=italic,
                )
                lines = _wrap_text_to_width(font, new_text, fsize, max(48.0, page_rect.width - 24.0 - x0))
                box_w = max(10.0, x1 - x0)

                if origin and len(origin) == 2 and y0 - 4.0 <= float(origin[1]) <= y1 + 4.0:
                    base_x = float(origin[0])
                    base_y = float(origin[1])
                else:
                    base_x = x0
                    base_y = y1 - fsize * 0.2

                tw = fitz.TextWriter(page.rect)
                line_step = fsize * 1.28
                for li, ln in enumerate(lines):
                    if not ln:
                        continue
                    lw = font.text_length(ln, fontsize=fsize)
                    if align == "center":
                        draw_x = max(2.0, x0 + (box_w - lw) / 2.0)
                    elif align == "right":
                        draw_x = max(2.0, x1 - lw)
                    else:
                        draw_x = base_x
                    draw_y = min(page_rect.height - 2.0, base_y + li * line_step)
                    tw.append(fitz.Point(draw_x, draw_y), ln, font=font, fontsize=fsize)
                tw.write_text(page, color=text_rgb)

            self._sync_base_page(index)
            return self.get_info()

    def commit_overlays(self, overlays_by_page_id: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
        with self.lock:
            doc = self._ensure_doc()
            has_items = any(bool(v) for v in (overlays_by_page_id or {}).values())
            if not has_items:
                return self.get_info()
            self._snapshot()
            pid_map = {pid: idx for idx, pid in enumerate(self.page_ids)}
            _burn_overlays_on_doc(doc, pid_map, overlays_by_page_id)
            for pid, items in (overlays_by_page_id or {}).items():
                if items and pid in pid_map:
                    self._sync_base_page(pid_map[pid])
            return self.get_info()

    def apply_watermark(
        self,
        text: str,
        font_size: float = 42.0,
        opacity: float = 0.22,
        angle: float = 35.0,
        color: str = "#64748b",
        page_range: str | None = None,
    ) -> dict[str, Any]:
        clean = (text or "").strip()
        if not clean:
            raise ValueError("Watermark text cannot be empty")
        with self.lock:
            doc = self._ensure_doc()
            indices = parse_page_range(page_range, len(doc))
            self._snapshot()
            wm_bytes = _render_watermark_png(
                clean,
                font_size=max(12.0, min(140.0, float(font_size))),
                color_hex=color,
                opacity=max(0.05, min(0.9, float(opacity))),
                angle=float(angle),
            )
            with Image.open(io.BytesIO(wm_bytes)) as im:
                wm_w = im.width / 2.0
                wm_h = im.height / 2.0

            for idx in indices:
                page = doc[idx]
                pr = page.rect
                max_w = pr.width * 0.85
                max_h = pr.height * 0.85
                scale = min(1.0, max_w / max(1.0, wm_w), max_h / max(1.0, wm_h))
                dw = wm_w * scale
                dh = wm_h * scale
                cx, cy = pr.width / 2.0, pr.height / 2.0
                target = fitz.Rect(cx - dw / 2.0, cy - dh / 2.0, cx + dw / 2.0, cy + dh / 2.0)
                page.insert_image(target, stream=wm_bytes, overlay=True)
                self._sync_base_page(idx)
            return self.get_info()

    def rotate_page(self, index: int, delta: int = 90) -> dict[str, Any]:
        with self.lock:
            self._validate_index(index)
            assert self.doc is not None
            self._snapshot()
            page = self.doc[index]
            page.set_rotation((page.rotation + int(delta)) % 360)
            self._sync_base_page(index)
            return self.get_info()

    def duplicate_page(self, index: int) -> dict[str, Any]:
        with self.lock:
            self._validate_index(index)
            assert self.doc is not None
            self._snapshot()
            self.doc.fullcopy_page(index, index + 1)
            new_pid = uuid.uuid4().hex[:12]
            self.page_ids.insert(index + 1, new_pid)
            old_pid = self.page_ids[index]
            if old_pid in self.base_pages:
                self.base_pages[new_pid] = self.base_pages[old_pid]
            if old_pid in self.field_overrides:
                self.field_overrides[new_pid] = copy.deepcopy(self.field_overrides[old_pid])
            return self.get_info()

    def delete_page(self, index: int) -> dict[str, Any]:
        with self.lock:
            self._validate_index(index)
            assert self.doc is not None
            if len(self.doc) <= 1:
                raise ValueError("At least 1 page must remain; cannot delete the last page")
            self._snapshot()
            self.doc.delete_page(index)
            pid = self.page_ids.pop(index)
            self.base_pages.pop(pid, None)
            self.base_fields.pop(pid, None)
            self.field_overrides.pop(pid, None)
            return self.get_info()

    def insert_blank_page(self, after_index: int | None = None, width: float = 595.0, height: float = 842.0) -> dict[str, Any]:
        with self.lock:
            doc = self._ensure_doc()
            self._snapshot()
            total = len(doc)
            pos = total if after_index is None else max(0, min(total, after_index + 1))
            if pos < total:
                ref_rect = doc[max(0, pos - 1)].rect
                width, height = ref_rect.width, ref_rect.height
            doc.new_page(pno=pos, width=width, height=height)
            self.page_ids.insert(pos, uuid.uuid4().hex[:12])
            self._sync_base_page(pos)
            return self.get_info()

    def reorder_pages(self, new_order: list[int]) -> dict[str, Any]:
        with self.lock:
            doc = self._ensure_doc()
            total = len(doc)
            if len(new_order) != total or sorted(new_order) != list(range(total)):
                raise ValueError("Invalid page order parameter")
            if new_order == list(range(total)):
                return self.get_info()
            self._snapshot()
            doc.select(new_order)
            self.page_ids = [self.page_ids[i] for i in new_order]
            return self.get_info()

    def search_text(self, query: str) -> dict[str, Any]:
        q = (query or "").strip()
        if not q:
            return {"query": "", "total_matches": 0, "results": []}
        with self.lock:
            doc = self._ensure_doc()
            results: list[dict[str, Any]] = []
            total_matches = 0
            for idx, page in enumerate(doc):
                rects = page.search_for(q)
                if rects:
                    total_matches += len(rects)
                    results.append(
                        {
                            "page_index": idx,
                            "page_id": self.page_ids[idx],
                            "count": len(rects),
                            "rects": [[round(r.x0, 2), round(r.y0, 2), round(r.x1, 2), round(r.y1, 2)] for r in rects],
                        }
                    )
            return {
                "query": q,
                "total_matches": total_matches,
                "results": results,
            }

    def undo(self) -> dict[str, Any]:
        with self.lock:
            doc = self._ensure_doc()
            if not self.undo_stack:
                raise ValueError("Nothing to undo")
            self.redo_stack.append(
                (
                    doc.tobytes(garbage=1),
                    list(self.page_ids),
                    dict(self.base_pages),
                    copy.deepcopy(self.field_overrides),
                )
            )
            prev_bytes, prev_ids, prev_bases, prev_ov = self.undo_stack.pop()
            doc.close()
            self.doc = fitz.open(stream=prev_bytes, filetype="pdf")
            self.page_ids = prev_ids
            self.base_pages = prev_bases
            self.base_fields.clear()
            self.field_overrides = prev_ov
            return self.get_info()

    def redo(self) -> dict[str, Any]:
        with self.lock:
            doc = self._ensure_doc()
            if not self.redo_stack:
                raise ValueError("Nothing to redo")
            self.undo_stack.append(
                (
                    doc.tobytes(garbage=1),
                    list(self.page_ids),
                    dict(self.base_pages),
                    copy.deepcopy(self.field_overrides),
                )
            )
            next_bytes, next_ids, next_bases, next_ov = self.redo_stack.pop()
            doc.close()
            self.doc = fitz.open(stream=next_bytes, filetype="pdf")
            self.page_ids = next_ids
            self.base_pages = next_bases
            self.base_fields.clear()
            self.field_overrides = next_ov
            return self.get_info()

    def export_pdf(
        self,
        page_range: str | None = None,
        overlays_by_page_id: dict[str, list[dict[str, Any]]] | None = None,
    ) -> bytes:
        with self.lock:
            doc = self._ensure_doc()
            indices = parse_page_range(page_range, len(doc))
            clone = fitz.open(stream=doc.tobytes(garbage=1), filetype="pdf")
            try:
                if overlays_by_page_id:
                    pid_map = {pid: idx for idx, pid in enumerate(self.page_ids)}
                    _burn_overlays_on_doc(clone, pid_map, overlays_by_page_id)
                if indices != list(range(len(clone))):
                    clone.select(indices)
                try:
                    clone.subset_fonts()
                except Exception:
                    pass
                return clone.tobytes(deflate=True, garbage=4)
            finally:
                clone.close()

    def export_image(
        self,
        page_index: int = 0,
        fmt: str = "png",
        overlays_by_page_id: dict[str, list[dict[str, Any]]] | None = None,
    ) -> bytes:
        with self.lock:
            self._validate_index(page_index)
            assert self.doc is not None
            clone = fitz.open(stream=self.doc.tobytes(garbage=1), filetype="pdf")
            try:
                if overlays_by_page_id:
                    pid_map = {pid: idx for idx, pid in enumerate(self.page_ids)}
                    _burn_overlays_on_doc(clone, pid_map, overlays_by_page_id)
                page = clone[page_index]
                max_dim = max(1.0, float(page.rect.width), float(page.rect.height))
                scale = max(1.5, min(2.5, 3200.0 / max_dim))
                pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
                norm_fmt = (fmt or "png").strip().lower()
                if norm_fmt in ("jpg", "jpeg"):
                    im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                    buf = io.BytesIO()
                    im.save(buf, format="JPEG", quality=95, subsampling=0)
                    return buf.getvalue()
                return pix.tobytes("png")
            finally:
                clone.close()
