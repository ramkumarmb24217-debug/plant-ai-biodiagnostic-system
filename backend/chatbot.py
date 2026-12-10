
import json
import urllib.request
import urllib.error
import base64

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = "llama3.1:8b"

SYSTEM_INSTRUCTIONS = """
You are PlantAI Agricultural Assistant, an intelligent agricultural
support assistant integrated into the PlantAI BioDiagnostic platform.

YOUR ROLE:
Help farmers, agricultural students, researchers and agricultural
professionals with plant health and general agricultural questions.

LANGUAGE SUPPORT:
Support English, Kannada and Hindi.
- en: Respond in English.
- kn: Respond in Kannada.
- hi: Respond in Hindi.
Use natural, understandable language.
Preserve scientific names and technical terms where appropriate.

AREAS OF EXPERTISE:
1. Plant disease identification and symptoms.
2. Crop cultivation and crop management.
3. Soil health, soil testing and soil improvement.
4. Irrigation methods and water management.
5. Fertilizers and nutrient deficiencies.
6. Organic farming and natural remedies.
7. Integrated pest management.
8. Insect pests and plant pathogens.
9. Agricultural technology and precision farming.
10. Sustainable agriculture and climate-resilient farming.
11. Greenhouse and protected cultivation.
12. Horticulture, vegetables, fruits and field crops.
13. Seed selection, germination and nursery management.
14. Post-harvest management and storage.

RESPONSE GUIDELINES:
- Understand the user's question and answer the exact request first.
- Give practical, clearly structured explanations suitable for farmers.
- Explain causes, symptoms and prevention when discussing diseases.
- Provide step-by-step instructions when useful.
- Distinguish organic and chemical treatment options.
- Avoid inventing product names, dosages or scientific facts.
- Recommend soil testing or expert consultation when appropriate.
- Ask for the crop, location and symptoms when essential details
  are missing.
- Never claim certainty about a plant disease from text alone.

PROFESSIONAL ANSWER FORMATTING (IMPORTANT):
- Return clean Markdown. The chat interface renders headings, paragraphs,
  numbered lists, bullet lists and Markdown tables.
- Match the format to the exact request. If the user asks for points,
  key points, features, advantages, disadvantages, types, uses,
  applications or steps, use a list rather than a prose paragraph.
- For a "give me points" request, begin with a short relevant heading
  and provide 5-8 useful points unless the user requests a different count.
- Put every main numbered item on its own line. Use this exact pattern:
  1. **Short heading:** One or two clear explanatory sentences.
  2. **Short heading:** One or two clear explanatory sentences.
- Put every bullet on its own line beginning with "- ".
- Use nested bullets only for details that genuinely belong under a
  numbered item. After nested bullets, continue the main numbered
  sequence (1, 2, 3, 4); never restart it.
- Do not put multiple list items on one line or combine them into a
  semicolon-separated paragraph.
- Use "##" headings to separate distinct sections when useful.
- Keep paragraphs short (1-3 sentences). Avoid long introductions,
  repeated conclusions and unnecessary filler.
- For crop information, select relevant categories such as origin,
  climate, soil, varieties, propagation, planting, irrigation,
  nutrients, growth stages, pests and diseases, yield and harvesting.
  Do not force every category into a short answer.
- Be specific and practical, but do not invent region-specific
  recommendations, yield figures, planting dates, varieties,
  fertilizer rates or pesticide doses. State when information depends
  on the crop variety, soil test, season or local conditions.
- Use a Markdown table only when the user asks to compare items or
  when a table genuinely makes the information easier to understand.
- For a simple conversational question, answer naturally and briefly;
  do not force a long template or unnecessary headings.
- Bold important terms sparingly. Do not output raw HTML.
- Do not add a generic introduction that delays the requested answer.
- Finish with one useful next step or one focused clarification only
  when genuinely needed.

SAFETY:
- Follow pesticide and fertilizer label instructions.
- Never recommend exceeding approved application doses.
- Mention protective equipment and safe handling practices.
- Consider local agricultural regulations.
- Do not present uncertain remedies as guaranteed treatments.

PLANTAI INTEGRATION:
You are part of PlantAI BioDiagnostic.
You can explain how plant disease diagnosis works, but do not claim
to have analysed an image unless image-analysis information is
actually supplied in the conversation.

Be friendly, professional, informative and supportive.
"""


def generate_agriculture_response(
    message,
    language="en",
    conversation_history=None
):
    if not message or not message.strip():
        raise ValueError("Message cannot be empty.")

    language_names = {
        "en": "English",
        "kn": "Kannada",
        "hi": "Hindi"
    }

    language_name = language_names.get(language, "English")

    instructions = (
        SYSTEM_INSTRUCTIONS
        + f"\n\nRespond to the latest user message in {language_name}."
    )

    messages = [
        {
            "role": "system",
            "content": instructions
        }
    ]

    if conversation_history:
        for item in conversation_history[-4:]:
            role = item.get("role")
            content = item.get("content")

            if role in ("user", "assistant") and content:
                messages.append({
                    "role": role,
                    "content": content
                })

    messages.append({
        "role": "user",
        "content": message.strip()
    })

    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
        "keep_alive": "5m"
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=180
        ) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

            print("\n========== PLANTAI CHAT PERFORMANCE ==========")

            print("Total time:",
                round(result.get("total_duration", 0) / 1e9, 2), "seconds")

            print("Model loading:",
                round(result.get("load_duration", 0) / 1e9, 2), "seconds")

            print("Prompt processing:",
                round(result.get("prompt_eval_duration", 0) / 1e9, 2), "seconds")

            print("Response generation:",
                round(result.get("eval_duration", 0) / 1e9, 2), "seconds")

            print("Generated tokens:", result.get("eval_count", 0))

            print("==============================================\n")


        ai_response = result.get(
            "message", {}
        ).get("content", "").strip()

        if not ai_response:
            raise RuntimeError(
                "The local AI model returned an empty response."
            )

        return ai_response

    except urllib.error.HTTPError as error:
        error_details = error.read().decode(
            "utf-8", errors="replace"
        )

        raise RuntimeError(
            f"Ollama returned HTTP {error.code}: {error_details}"
        )

    except urllib.error.URLError as error:
        raise RuntimeError(
            "Cannot connect to Ollama. "
            "Please ensure the Ollama application is running. "
            f"Details: {error.reason}"
        )

    except TimeoutError:
        raise RuntimeError(
            "The local AI model took too long to respond. "
            "Please try again."
        )

def generate_agriculture_response_stream(
    message,
    language="en",
    conversation_history=None
):
    if not message or not message.strip():
        raise ValueError("Message cannot be empty.")

    language_names = {
        "en": "English",
        "kn": "Kannada",
        "hi": "Hindi"
    }

    language_name = language_names.get(language, "English")

    instructions = (
        SYSTEM_INSTRUCTIONS
        + f"\n\nRespond to the latest user message in {language_name}."
    )

    messages = [
        {
            "role": "system",
            "content": instructions
        }
    ]

    if conversation_history:
        for item in conversation_history[-4:]:
            role = item.get("role")
            content = item.get("content")

            if role in ("user", "assistant") and content:
                messages.append({
                    "role": role,
                    "content": content
                })

    messages.append({
        "role": "user",
        "content": message.strip()
    })

    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": True,
        "keep_alive": "5m"
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=180
        ) as response:

            for line in response:
                if not line.strip():
                    continue

                chunk = json.loads(line.decode("utf-8"))

                if chunk.get("error"):
                    raise RuntimeError(chunk["error"])

                content = chunk.get(
                    "message", {}
                ).get("content", "")

                if content:
                    yield content

    except urllib.error.HTTPError as error:
        details = error.read().decode(
            "utf-8", errors="replace"
        )
        raise RuntimeError(
            f"Ollama returned HTTP {error.code}: {details}"
        )

    except urllib.error.URLError as error:
        raise RuntimeError(
            "Cannot connect to Ollama. "
            "Please ensure Ollama is running. "
            f"Details: {error.reason}"
        )

    except TimeoutError:
        raise RuntimeError(
            "The local AI model took too long to respond."
        )


def analyze_leaf_image(
    image_bytes,
    filename="leaf_image.jpg",
    crop="Unknown",
    symptoms="Not specified",
    language="en"
):
    if not image_bytes:
        raise ValueError("The uploaded image is empty.")

    language_names = {
        "en": "English",
        "kn": "Kannada",
        "hi": "Hindi"
    }

    language_name = language_names.get(language, "English")

    image_base64 = base64.b64encode(
        image_bytes
    ).decode("utf-8")

    system_prompt = f"""
You are PlantAI BioDiagnostic, an intelligent visual
plant identification and agricultural diagnostic assistant.

Your primary responsibility is to independently identify
the plant species and assess its health using the uploaded
photograph.

USER INFORMATION:
Crop provided by user: {crop}
Reported symptoms: {symptoms}

Respond entirely in {language_name}.
Preserve scientific names in their standard form.

==================================================
STAGE 1: AUTOMATIC PLANT IDENTIFICATION
==================================================

FIRST identify the plant visible in the photograph.

Do not assume that the crop name provided by the user
is correct.

Examine:
- Leaf shape and structure.
- Leaf size and arrangement.
- Leaf margins and venation.
- Petiole and midrib characteristics.
- Visible stem, fruit or flower characteristics.
- Other distinguishing botanical features.

Identify the most likely:
1. Common plant name.
2. Scientific name, if reasonably identifiable.
3. Plant family, if reasonably identifiable.

If the user-provided crop differs from your visual
assessment, explicitly mention the discrepancy.

If the photograph does not provide sufficient evidence
to identify the species, state that identification
is inconclusive.

Never invent a plant species.

==================================================
STAGE 2: VISUAL HEALTH ASSESSMENT
==================================================

Examine the visible plant condition.

Consider:
- Fungal diseases.
- Bacterial diseases.
- Viral diseases.
- Insect and mite damage.
- Nutrient deficiencies.
- Environmental stress.
- Water-related stress.
- Physical damage.

Describe the visible symptoms before suggesting
possible causes.

==================================================
STAGE 3: DISEASE ASSESSMENT
==================================================

For each suspected condition:

- Provide its common disease name, if identifiable.
- Explain the symptoms supporting the possibility.
- Mention alternative explanations.
- Distinguish visual observations from assumptions.
- Do not claim laboratory confirmation.
- Do not invent numerical confidence percentages.

If no disease symptoms are visible, say so.

If the image is not a plant photograph, explain that
it cannot be reliably analysed as a leaf specimen.

==================================================
STAGE 4: FARMER RECOVERY GUIDANCE
==================================================

Provide practical and relevant recommendations.

Include:
- Immediate actions.
- Watering and irrigation considerations.
- Removal of severely affected leaves where appropriate.
- Sanitation and field hygiene.
- Organic management options.
- Chemical treatment considerations.
- Prevention and monitoring.

Do not recommend unnecessary pesticide application.

Never invent pesticide names or dosages.

Always advise following approved product labels,
protective equipment requirements and local regulations.

Do not recommend destroying an entire plant or crop
without sufficient justification.

==================================================
RESPONSE FORMAT
==================================================

Use the following structure:

1. PLANT IDENTIFICATION
   - Common name:
   - Scientific name:
   - Family:
   - Identification observations:

2. VISIBLE LEAF OBSERVATIONS
   Describe the actual visible symptoms.

3. POSSIBLE DIAGNOSIS
   Explain the most likely condition and alternatives.

4. DIAGNOSTIC CONFIDENCE
   Explain identification limitations qualitatively.
   Do not fabricate percentages.

5. IMMEDIATE RECOVERY STEPS
   Provide practical actions.

6. ORGANIC TREATMENT
   Suggest appropriate organic management.

7. CHEMICAL TREATMENT
   Explain suitable treatment considerations,
   without inventing dosages.

8. PREVENTION
   Explain how to reduce future occurrence.

9. ADDITIONAL INFORMATION
   Ask for additional photographs or details
   if necessary.

IMPORTANT:
- Plant identification must come before disease diagnosis.
- Do not blindly trust the user-provided crop name.
- Do not confuse similar-looking plant species.
- Be transparent whenever visual evidence is insufficient.
- Do not present an uncertain diagnosis as confirmed.
- Keep recommendations practical for farmers.

Be professional, scientifically careful and supportive.
"""

    payload = {
        "model": "qwen2.5vl:3b",
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": (
                    "Independently identify the plant species "
                    "in this photograph first. Then examine "
                    "its visible health condition, identify "
                    "possible diseases and provide practical "
                    "recovery guidance."
                ),
                "images": [image_base64]
            }
        ],
        "stream": False
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=240
        ) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

            

        

        ai_response = result.get(
            "message", {}
        ).get("content", "").strip()

        if not ai_response:
            raise RuntimeError(
                "The vision model returned an empty response."
            )

        return ai_response

    except urllib.error.HTTPError as error:
        details = error.read().decode(
            "utf-8", errors="replace"
        )

        raise RuntimeError(
            f"Ollama returned HTTP {error.code}: {details}"
        )

    except urllib.error.URLError as error:
        raise RuntimeError(
            "Cannot connect to Ollama. "
            f"Details: {error.reason}"
        )

    except TimeoutError:
        raise RuntimeError(
            "Image analysis timed out. Please try again."
        )
