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


## PlantAI AgriMap — Phase 1

AgriMap adds a full-page Google Maps workspace for optional browser geolocation, manual map-area selection, agricultural service discovery, place markers and Google Maps directions.

### Google Maps setup

1. Create or select a Google Cloud project and enable billing as required by Google Maps Platform.
2. Enable **Maps JavaScript API**, **Places API (New)** and **Geocoding API**.
3. Create a browser API key. Restrict it by HTTP referrer (for local development, add the exact `http://127.0.0.1:8000/*` and/or `http://localhost:8000/*` origin you use) and restrict API access to only the APIs enabled above.
4. Add this to the project-root `.env`:

```env
GOOGLE_MAPS_API_KEY=your_restricted_browser_maps_key
```

5. Restart FastAPI, sign in and open **AgriMap** from the navigation.

The browser key is necessarily visible to Maps JavaScript. Protect it with HTTP-referrer and API restrictions; do not use a server-only secret as a browser key. Without a key, AgriMap displays setup instructions and the rest of PlantAI continues working.

### Phase 1 scope and limitations

- Full-page interactive Google Map with map controls.
- Optional current location using browser permission.
- Manual town/district/address geocoding to set the search area.
- Text search for KVKs, soil-testing labs, agriculture offices, agricultural universities, nurseries, irrigation suppliers and other places.
- Result markers, place cards and Google Maps directions links.

Nearby place data is supplied by Google Places. It is not a verified government directory; farmers should confirm services and availability before travelling. Weather-linked crop risk and AI-generated local advisory are planned for a later phase and are not included in Phase 1.
