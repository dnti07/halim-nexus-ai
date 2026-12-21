"""Optional, server-only language model access. Never send a classroom record."""

import json
import os
import re
from urllib import error, request

INSTRUCTION = (
    "You are Halim, a careful secondary-school tutor. Teach in the learner's language. "
    "Give a short explanation, one worked example and a check question. Explain assumptions, "
    "check units and acknowledge uncertainty. Do not invent sources or student records. "
    "Use plain text and keep your reply under 200 words."
)


def available():
    return bool(os.getenv("GEMINI_API_KEY", "").strip())


def validate_history(turns):
    if not isinstance(turns, list) or len(turns) > 4 or len(turns) % 2:
        raise ValueError()
    safe = []
    for i, turn in enumerate(turns):
        role = "user" if i % 2 == 0 else "assistant"
        if not isinstance(turn, dict) or turn.get("role") != role:
            raise ValueError()
        text = turn.get("content")
        if not isinstance(text, str) or not 0 < len(text) <= 1500:
            raise ValueError()
        safe.append(
            {"role": "user" if i % 2 == 0 else "model", "parts": [{"text": text}]}
        )
    return safe


def ask(question, history, note="", *, api_key=None):
    if not isinstance(question, str) or not 0 < len(question.strip()) <= 800:
        raise ValueError()
    key = (api_key or os.getenv("GEMINI_API_KEY", "")).strip()
    model = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
    turns = validate_history(history)
    if not key or not re.fullmatch(r"gemini-[a-z0-9.-]{1,70}", model):
        return {
            "error": "Gemini is not configured here. Use the study guide or device model."
        }
    turns.append({"role": "user", "parts": [{"text": question.strip()}]})
    prompt = INSTRUCTION + ("\nReference lesson: " + note if note else "")
    body = {
        "systemInstruction": {"parts": [{"text": prompt}]},
        "contents": turns,
        "generationConfig": {"maxOutputTokens": 1400},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    req = request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    try:
        with request.urlopen(req, timeout=45) as response:
            payload = json.loads(response.read(256000))
        parts = payload["candidates"][0]["content"]["parts"]
        answer = "\n".join(
            p["text"] for p in parts if "text" in p and not p.get("thought")
        ).strip()
        if answer:
            return {"answer": answer, "model": model}
    except error.HTTPError as exc:
        if exc.code == 429:
            return {
                "error": "The Gemini quota is busy or exhausted. Try later or switch to the guide."
            }
        if exc.code in (400, 401, 403, 404):
            return {"error": "Check the server's Gemini key and model access."}
    except (ValueError, KeyError, IndexError, TypeError, OSError):
        pass
    return {
        "error": "No answer returned. Try a shorter question or switch to the study guide."
    }
