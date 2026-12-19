# Zhiyan PDF · Local & Self-Hosted PDF & Image Editing Workbench

[![Platform](https://img.shields.io/badge/Platform-macOS%20%7C%20Windows%20%7C%20Linux-2f2b28?style=flat-square)](#running-from-source--packaging)
[![Offline](https://img.shields.io/badge/Privacy-100%25%20Local%20%2F%20Self--Hosted-16a34a?style=flat-square)](#core-capabilities)
[![Python](https://img.shields.io/badge/Python-3.12%2B-3776ab?style=flat-square)](requirements-server.txt)

An offline-first desktop and self-hosted web workbench for editing PDFs and images in place. Documents and images are processed locally or on your own server without uploading files to external third-party services—ideal for editing statements, invoices, contracts, quotes, and screenshots.

---

## Core Capabilities

1. **Excel-Style In-Place Editing**
   - Automatically highlights editable text and number boxes across the page; click any box to edit immediately with bidirectional sync between the left field list and the page canvas.
   - Single-row top formatting bar for font size, typeface, color, background cover color, and alignment without obstructing surrounding content.
2. **Automatic Alignment & Dual-Size Currency Merging**
   - Detects left-, center-, and right-aligned columns automatically.
   - Merges split currency amounts (e.g., large integer + smaller decimals like `£2,786` + `.70`) into a single editable field while preserving the right edge and original visual proportion when edited.
   - Pushes neighboring and lower fields cleanly when text expands and wraps lines to prevent overlaps.
3. **Direct Image Editing & Offline OCR**
   - Imports `.jpg`, `.jpeg`, `.png`, `.webp`, `.bmp`, `.gif`, `.tif`, and `.tiff` at original pixel dimensions by default (no forced A4 margins).
   - Uses **Apple Vision OCR** on macOS and **Tesseract OCR** (`chi_sim+eng` / `eng`) on Linux and Windows when available, sampling foreground ink and background fill colors to cover and redraw edited text cleanly.
   - Exports directly to standard **PDF** (with font subsetting) or high-resolution **PNG / JPG**.
4. **Full Page Management & Annotation Tools**
   - Multi-page thumbnails, drag-to-reorder, rotate, duplicate, insert blank A4 pages, split/extract by page range, and full-text search.
   - Whiteout cover blocks, highlighter, freehand drawing, shapes (rectangle, ellipse, arrow, line), reusable handwritten signatures, customizable stamps, diagonal text watermarks, JSON batch form fill, and undo/redo (`Cmd/Ctrl + Z`).

---

## Supported Formats & Shortcuts

| Category | Details |
| :--- | :--- |
| **Import** | `.pdf`, `.jpg` / `.jpeg` / `.png` / `.webp` / `.bmp` / `.gif` / `.tif` / `.tiff`, `.md`, `.txt`, `.html`, `.json` (batch fill) |
| **Export** | `.pdf` (subsetted fonts), high-res `.png`, high-res `.jpg`, `.json` field data |
| **Inline Editing** | **Click field box**: select all & edit · `Enter`: apply & auto-align · `Tab` / `Shift+Tab`: next / previous field · `Esc`: cancel |
| **Nudge & Snap** | `Option/Alt + drag` for snap alignment guides, or arrow keys (`Shift + arrow` for larger steps) |
| **Undo / Redo** | `Cmd/Ctrl + Z` undo, `Cmd/Ctrl + Shift + Z` redo |

---

## Usage Notes

- **Complex Image Backgrounds**: Solid-color background sampling works cleanly on white or flat-colored statements, invoices, tables, and screenshots. For photos, gradients, or skewed shadows, fine-tune the background cover color in the top formatting bar or combine Whiteout + Add Text.
- **Image OCR on Linux & Windows**: Uses local `tesseract` when present on `PATH` (with `chi_sim+eng` when Simplified Chinese tessdata is installed). On macOS, built-in Apple Vision OCR works out of the box with no extra downloads.
- **Linux CJK Subsetting**: Prefers TrueType `wqy-zenhei.ttc` ahead of Noto CJK CFF SuperOTC on Linux for clean MuPDF font subsetting and exact Unicode round-trip preservation.

---

## Running from Source & Packaging

```bash
git clone https://github.com/iamsherman1234/zhiyan-pdf.git
cd zhiyan-pdf
```

### Desktop Mode (macOS / Windows)

```bash
pip install -r requirements-desktop.txt

# Option 1: Launch native desktop window
python3 desktop_app.py

# Option 2: Launch local web workbench (or run start.command on macOS)
python3 server.py --port 8765
```

### Building Desktop Installers
- **macOS** (`.app` and `.dmg`):
  ```bash
  chmod +x build_macos.sh
  ./build_macos.sh
  ```
  On first launch of an unsigned macOS build, right-click `ZhiyanPDF.app` → Open, or run:
  ```bash
  xattr -cr /Applications/ZhiyanPDF.app
  ```
- **Windows** (single-file `.exe`, run in PowerShell):
  ```powershell
  .\build_windows.ps1
  ```
- **GitHub Actions**: `.github/workflows/build-release.yml` builds macOS `.dmg` and Windows `.exe` artifacts on `v*` tags or manual `workflow_dispatch`.

### Linux Server / PM2 / Cloudflare Tunnel Deployment

Headless Linux servers (Ubuntu 24.04 x86_64 / ARM64) only need the lightweight server dependencies (`requirements-server.txt`)—no `pywebview` or `pyinstaller`:

```bash
# Install CJK fonts and offline Tesseract OCR (Simplified/Traditional Chinese + English)
sudo apt-get update
sudo apt-get install -y --no-install-recommends \
  fonts-noto-cjk fonts-wqy-zenhei tesseract-ocr tesseract-ocr-chi-sim tesseract-ocr-chi-tra
sudo fc-cache -f

# Create virtual environment and install server dependencies
python3 -m venv .venv
.venv/bin/pip install -r requirements-server.txt

# Run headless self-test (import, auto-reflow edit, PDF export, OCR, image export)
.venv/bin/python desktop_app.py --smoke-test

# Start and persist with PM2
pm2 start ecosystem.config.cjs
pm2 save
```

- **Health Check**: `GET /health` returns `{"ok": true, "status": "healthy"}` (always unauthenticated for reverse proxies and probes).
- **Per-Browser Session Isolation**: `server.py` isolates documents per browser using an HttpOnly `zhiyan_sid` cookie (or `X-Session-Id` header). Configure with `--single-session`, `ZHIYAN_MAX_SESSIONS`, and `ZHIYAN_SESSION_TTL`.
- **Optional Auth Token**: Set `ZHIYAN_AUTH_TOKEN` (or `--auth-token`) to require `Authorization: Bearer <token>`, HTTP Basic Auth, `?token=<token>`, or a signed `zhiyan_auth` cookie on all endpoints except `/health`.
- **Cloudflare Tunnel**: Point your `cloudflared` ingress hostname to `http://127.0.0.1:8765`.
