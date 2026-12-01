#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
#  PlantAI BioDiagnostic — Start Script
#  Usage: bash start.sh
# ─────────────────────────────────────────────────────────────
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║   🌿  PlantAI BioDiagnostic — Startup               ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""

# Install Python deps if needed
pip3 install fastapi uvicorn pillow torch torchvision opencv-python-headless --quiet

echo ""
echo "▶  Starting Python backend on http://localhost:8000"
echo "▶  Open index.html in your browser (or use Live Server)"
echo ""
echo "   TIP: Open index.html directly in Chrome/Firefox, OR"
echo "   run: python3 -m http.server 3000  (for local HTTP server)"
echo "   Then visit: http://localhost:3000"
echo ""

python3 -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
