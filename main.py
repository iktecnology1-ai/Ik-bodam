"""BODAM 10.6 API: Python service with an optional C++ text-preparation helper."""
from __future__ import annotations
import json, os, re, subprocess
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
CPP_BIN = ROOT / "cpp" / "bodam_core"
app = FastAPI(title="BODAM 10.6 API", version="1.0.0")
allowed = os.getenv("ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in allowed], allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=6000)
    model: str = Field(default="gemini-2.5-flash", max_length=80)
    history: list[dict[str, Any]] = Field(default_factory=list, max_length=12)

def prepare_message(message: str) -> str:
    """Use the C++ helper when compiled; safely fall back to Python."""
    if CPP_BIN.exists() and os.access(CPP_BIN, os.X_OK):
        try:
            result = subprocess.run([str(CPP_BIN)], input=message, text=True, capture_output=True, timeout=2, check=True)
            cleaned = result.stdout.strip()
            if cleaned:
                return cleaned
        except (subprocess.SubprocessError, OSError):
            pass
    return re.sub(r"\s+", " ", message).strip()

@app.get("/")
def root():
    return {"name": "BODAM 10.6", "status": "ready", "docs": "/docs"}

@app.get("/health")
def health():
    return {"ok": True, "service": "BODAM 10.6", "cpp_core": CPP_BIN.exists()}

@app.post("/chat")
def chat(payload: ChatRequest):
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=503, detail="Server owner: set GEMINI_API_KEY in hosting environment variables.")
    message = prepare_message(payload.message)
    model = payload.model if re.fullmatch(r"gemini-[a-zA-Z0-9.-]+", payload.model) else "gemini-2.5-flash"
    # Only accept a short, bounded history and map roles to Gemini's schema.
    contents = []
    for item in payload.history[-12:]:
        role = item.get("role")
        parts = item.get("parts") or []
        text = " ".join(str(p.get("text", "")) for p in parts if isinstance(p, dict))[:6000]
        if role in ("user", "model") and text.strip():
            contents.append({"role": role, "parts": [{"text": text}]})
    if not contents or contents[-1].get("role") != "user" or contents[-1]["parts"][0]["text"] != message:
        contents.append({"role": "user", "parts": [{"text": message}]})
    body = {
        "systemInstruction": {"parts": [{"text": "You are BODAM, a helpful and friendly AI assistant created by IK Technology. Reply in the same language the user uses (Hindi, Urdu, or English). Be clear, useful, and honest. Do not claim you performed actions on the user's device unless the browser actually did so."}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.7, "maxOutputTokens": 900}
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    req = Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(req, timeout=45) as response:
            data = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:1200]
        raise HTTPException(status_code=502, detail=f"AI provider error ({exc.code}): {detail}")
    except (URLError, TimeoutError) as exc:
        raise HTTPException(status_code=502, detail=f"Could not reach AI provider: {exc}")
    reply = "".join(p.get("text", "") for p in data.get("candidates", [{}])[0].get("content", {}).get("parts", []))
    if not reply:
        raise HTTPException(status_code=502, detail="AI provider returned an empty response.")
    return {"reply": reply, "model": model, "assistant": "BODAM 10.6"}
