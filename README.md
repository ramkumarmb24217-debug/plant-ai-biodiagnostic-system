# 🌿 PlantAI BioDiagnostic — Standalone Version

Pure **HTML + CSS + JS** frontend + **Python FastAPI** backend. No React, no Node.js, no build step.

## 📁 Project Structure

```
plant-ai-simple/
│
├── index.html          ← Main HTML page (open this in browser)
├── style.css           ← All styles (Vanilla CSS)
├── app.js              ← All logic (Vanilla JavaScript)
├── start.sh            ← One-click startup script
│
└── backend/
    ├── __init__.py
    ├── main.py         ← FastAPI server (run this)
    ├── model.py        ← PyTorch MobileNetV3 classifier
    ├── gradcam.py      ← Grad-CAM heatmap engine
    ├── pathology_db.py ← 100+ crop disease database
    └── preprocessing.py← Image preprocessing pipeline
```

## 🚀 How to Run

### Step 1 — Start the Python Backend

```bash
cd plant-ai-simple
python3 -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Or use the convenience script:
```bash
bash start.sh
```

### Step 2 — Open the Frontend

Option A — Open directly:
```
Double-click index.html in Finder
```

Option B — Serve via Python HTTP server (recommended to avoid CORS issues):
```bash
python3 -m http.server 3000
# Then open: http://localhost:3000
```

## 🔧 Requirements

```bash
pip3 install fastapi uvicorn pillow torch torchvision opencv-python-headless
```

## ✨ Features

- 📷 **File upload** or **Live Camera** capture
- 🔬 **PyTorch MobileNetV3** deep learning inference
- 🌡️ **Grad-CAM** explainable AI heatmaps
- 💊 Organic & Chemical treatment recommendations
- 🌿 Covers 100+ diseases across Tomato, Citrus, Mango, Banana, Rice, Wheat, Grape, Potato & more
- ⚡ Real-time confidence meter & Top-3 predictions

---
**by Ram PlantAI Technologies** · Powered by PyTorch MobileNetV3 + Grad-CAM
