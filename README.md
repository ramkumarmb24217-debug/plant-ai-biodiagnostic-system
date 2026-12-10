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


## 🧠 Optional Llama Vision fallback for uncertain scans

PlantAI keeps the trained CNN as its primary classifier. If a leaf image passes the existing plant-image screening but the CNN confidence is below its configured 45% threshold, the backend can request a second opinion from Llama Vision. Confident CNN predictions continue through the existing path.

To enable the optional fallback:

1. Create a private `.env` file in the project root (do not commit or share this file).
2. Add your Groq-compatible Llama API key and optional model settings:

```env
LLAMA_API_KEY=your_private_api_key
LLAMA_MODEL=meta-llama/llama-4-scout-17b-16e-instruct
# Optional override for an OpenAI-compatible vision endpoint:
# LLAMA_API_BASE_URL=https://api.groq.com/openai/v1/chat/completions
```

3. Restart the FastAPI backend after adding or changing the key.

If `LLAMA_API_KEY` is absent, the normal CNN flow still works and the second-opinion panel explains that the fallback is not configured. The API key is read only by the backend; never place it in `app.js`, HTML, or browser storage.

**Important:** Llama output is a visual suggestion, not a confirmed plant pathology diagnosis. The current fallback is triggered by low CNN confidence; it cannot guarantee detection of every out-of-training disease, especially if the CNN is confidently wrong. Confirm uncertain cases with a local agricultural expert before treatment.
