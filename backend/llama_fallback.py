"""Optional Llama Vision fallback for low-confidence CNN plant-leaf scans.

Configure LLAMA_API_KEY (Groq-compatible API key), LLAMA_API_BASE_URL (optional),
and LLAMA_MODEL (optional). The CNN remains the primary classifier.
"""
import base64
import json
import os
import re
from pathlib import Path

import requests
from dotenv import load_dotenv

# Resolve .env relative to the repository root, not the shell's current folder.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=False)


def classify_with_llama(image_bytes: bytes, mime_type: str = "image/jpeg", cnn_candidates=None):
    api_key = os.getenv("LLAMA_API_KEY", "").strip()
    if not api_key:
        return {
            "status": "unavailable",
            "message": "Llama fallback is not configured. Set LLAMA_API_KEY on the backend.",
        }

    base_url = os.getenv(
        "LLAMA_API_BASE_URL",
        "https://api.groq.com/openai/v1/chat/completions",
    ).strip()
    model = os.getenv(
        "LLAMA_MODEL",
        "qwen/qwen3.8-27b",
    ).strip()

    candidates = cnn_candidates or []
    prompt = (
        "You are a cautious plant pathology visual assistant. Examine the supplied "
        "plant-leaf image. The primary CNN was uncertain; its candidate labels are "
        + json.dumps(candidates, ensure_ascii=False)
        + ". Do not force a diagnosis. First decide whether the image clearly shows "
        "a plant leaf. If it is not a plant leaf, return is_leaf=false and status=not_leaf. "
        "If it is a leaf but evidence is insufficient or the disease cannot be "
        "distinguished, return status=uncertain. If a likely condition is visible, "
        "return status=identified and describe it as a possible identification, not "
        "a confirmed diagnosis. Do not invent laboratory certainty or recommend "
        "specific pesticide products/doses. Return ONLY valid JSON with keys: "
        "is_leaf (boolean), status (identified|uncertain|not_leaf), plant_name, "
        "disease_name, confidence (low|medium), visual_evidence (array of short "
        "strings), differential_diagnoses (array of short strings), next_steps "
        "(array of safe field-check suggestions), disclaimer (string)."
    )
    image_data = base64.b64encode(image_bytes).decode("ascii")
    payload = {
        "model": model,
        "temperature": 0.1,
        "max_completion_tokens": 700,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{mime_type};base64,{image_data}"
                    },
                },
            ],
        }],
    }

    try:
        response = requests.post(
            base_url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=(10, 45),
        )
        if not response.ok:
            # Log provider error details without exposing the API key.
            print(f"[LLAMA FALLBACK] HTTP {response.status_code}: {response.text[:1200]}")
            response.raise_for_status()
        body = response.json()
        content = body["choices"][0]["message"]["content"]
        if isinstance(content, list):
            content = " ".join(
                part.get("text", "") for part in content
                if isinstance(part, dict)
            )
        content = str(content).strip()
        content = re.sub(r"^\s*```(?:json)?", "", content, flags=re.I)
        content = re.sub(r"```\s*$", "", content)
        match = re.search(r"\{.*\}", content, flags=re.S)
        if not match:
            raise ValueError("Llama returned no JSON diagnosis.")
        result = json.loads(match.group(0))

        status = str(result.get("status", "uncertain")).lower()
        if status not in {"identified", "uncertain", "not_leaf"}:
            status = "uncertain"
        is_leaf = result.get("is_leaf") is True
        if not is_leaf and status == "identified":
            status = "not_leaf"

        def clean_list(value):
            if not isinstance(value, list):
                return []
            return [str(item).strip()[:240] for item in value[:6] if str(item).strip()]

        return {
            "status": status,
            "is_leaf": is_leaf,
            "plant_name": str(result.get("plant_name", "Unknown"))[:100],
            "disease_name": str(result.get("disease_name", "Unidentified condition"))[:140],
            "confidence": str(result.get("confidence", "low")).lower()
                if str(result.get("confidence", "low")).lower() in {"low", "medium"}
                else "low",
            "visual_evidence": clean_list(result.get("visual_evidence")),
            "differential_diagnoses": clean_list(result.get("differential_diagnoses")),
            "next_steps": clean_list(result.get("next_steps")),
            "disclaimer": str(
                result.get("disclaimer")
                or "AI-assisted visual suggestion only; confirm with a qualified local plant-health expert."
            )[:500],
            "provider": "Llama Vision",
            "model": model,
        }
    except requests.RequestException as exc:
        print(f"[LLAMA FALLBACK] Provider request failed: {exc}")
        return {"status": "unavailable", "message": "Llama service could not be reached. The CNN result is preserved."}
    except (KeyError, ValueError, TypeError, json.JSONDecodeError) as exc:
        print(f"[LLAMA FALLBACK] Could not parse response: {exc}")
        return {"status": "unavailable", "message": "Llama returned an unreadable response. The CNN result is preserved."}
