#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")"
ROOT_DIR="$(pwd)"
VENV_DIR="${ROOT_DIR}/.venv-build"
APP_NAME="ZhiyanPDF"
DMG_NAME="ZhiyanPDF-macOS-arm64.dmg"

echo "==> [1/5] Preparing isolated build virtual environment..."
if [ ! -d "${VENV_DIR}" ]; then
  python3 -m venv "${VENV_DIR}"
fi
"${VENV_DIR}/bin/python" -m pip install --upgrade pip -q
"${VENV_DIR}/bin/pip" install -r requirements-desktop.txt -q

echo "==> [2/5] Generating application icons..."
"${VENV_DIR}/bin/python" scripts/generate_icons.py

echo "==> [3/5] Building ${APP_NAME}.app with PyInstaller..."
rm -rf build "dist/${APP_NAME}" "dist/${APP_NAME}.app" "dist/${DMG_NAME}"
"${VENV_DIR}/bin/pyinstaller" \
  --onedir \
  --windowed \
  --noconfirm \
  --clean \
  --name "${APP_NAME}" \
  --icon "${ROOT_DIR}/assets/icon.icns" \
  --add-data "${ROOT_DIR}/static:static" \
  --collect-submodules webview \
  --collect-submodules Vision \
  --collect-submodules Foundation \
  --collect-submodules CoreML \
  --collect-submodules Quartz \
  --hidden-import Vision \
  --hidden-import Quartz \
  --hidden-import Foundation \
  --osx-bundle-identifier "com.zhiyan.pdfworkbench" \
  desktop_app.py

echo "==> [4/5] Applying local ad-hoc code signature and verifying..."
codesign --force --deep --sign - "dist/${APP_NAME}.app"
codesign --verify --deep --strict "dist/${APP_NAME}.app"

echo "==> [5/5] Creating distributable DMG installer..."
DMG_STAGE="$(mktemp -d)"
trap 'rm -rf "${DMG_STAGE}"' EXIT

cp -R "dist/${APP_NAME}.app" "${DMG_STAGE}/"
ln -s /Applications "${DMG_STAGE}/Applications"

cat > "${DMG_STAGE}/FIRST_LAUNCH_README.txt" <<'EOF'
Zhiyan PDF · Offline Local PDF & Image Workbench

[Installation]
Drag ZhiyanPDF.app into the Applications folder.

[First Launch on macOS]
Because this build is not signed with a paid Apple Developer certificate,
macOS Gatekeeper may warn that the developer cannot be verified:

Option 1 (GUI):
Right-click (or Control-click) ZhiyanPDF.app in Applications -> Open ->
click Open again in the confirmation dialog.

Option 2 (Terminal):
Remove the quarantine attribute so you can launch it normally:
xattr -cr /Applications/ZhiyanPDF.app
EOF

hdiutil create \
  -volname "${APP_NAME}" \
  -srcfolder "${DMG_STAGE}" \
  -ov \
  -format UDZO \
  "dist/${DMG_NAME}"

hdiutil verify "dist/${DMG_NAME}"

echo "========================================"
echo "Build complete!"
ls -lh "dist/${DMG_NAME}"
du -sh "dist/${APP_NAME}.app"
