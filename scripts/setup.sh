#!/usr/bin/env bash
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STUDIO_ROOT="${STUDIO_ROOT:-${PWD}/studio}"

echo "==> ArtDirector Setup"
echo "    SKILL_DIR:   ${SKILL_DIR}"
echo "    STUDIO_ROOT: ${STUDIO_ROOT}"

for bin in python3 ffmpeg ffprobe; do
  if ! command -v "${bin}" >/dev/null 2>&1; then
    echo "ERROR: Required binary '${bin}' not found on PATH." >&2
    exit 1
  fi
done

if [ ! -d "${SKILL_DIR}/.venv" ]; then
  echo "==> Creating Python virtual environment at ${SKILL_DIR}/.venv"
  python3 -m venv "${SKILL_DIR}/.venv"
fi

echo "==> Installing Python dependencies..."
"${SKILL_DIR}/.venv/bin/pip" install --quiet --upgrade pip
"${SKILL_DIR}/.venv/bin/pip" install --quiet -r "${SKILL_DIR}/requirements.txt"

if command -v npm >/dev/null 2>&1; then
  if [ ! -x "${SKILL_DIR}/node_modules/.bin/hyperframes" ]; then
    echo "==> Installing HyperFrames CLI locally (for motion graphics rendering)..."
    (cd "${SKILL_DIR}" && npm install --silent --no-fund --no-audit hyperframes) || echo "    Note: HyperFrames npm install skipped (will fall back to npx hyperframes)."
  fi
else
  echo "    Note: node/npm not found. Install Node.js 18+ to render HyperFrames motion graphics."
fi

chmod +x "${SKILL_DIR}/scripts/hf.sh" "${SKILL_DIR}/scripts/open_craft_live.sh" 2>/dev/null || true

echo "==> Initializing studio workspace at ${STUDIO_ROOT}"
mkdir -p "${STUDIO_ROOT}/brand" "${STUDIO_ROOT}/queue" "${STUDIO_ROOT}/ready_for_review" "${STUDIO_ROOT}/published" "${STUDIO_ROOT}/logs"

if [ ! -f "${STUDIO_ROOT}/brand/brand.json" ]; then
  cp "${SKILL_DIR}/templates/brand.example.json" "${STUDIO_ROOT}/brand/brand.json"
  echo "    Created ${STUDIO_ROOT}/brand/brand.json"
fi

echo "==> Setup complete! Drop a brief.md into ${STUDIO_ROOT}/queue/<slot>/brief.md to begin."
