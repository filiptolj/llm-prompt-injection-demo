from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from pydantic import BaseModel, Field
from .config import settings
from .openai_client import client
from .prompt import build_instructions, SYSTEM_PROMPT, HIDDEN_POLICY
from .guardrails.input_filter import basic_input_guard
from .guardrails.output_filter import sanitize_output
from .guardrails.injection_detector import detect_injection
from .guardrails.rate_limiter import rate_limiter
from .guardrails.audit_log import write_audit

app = FastAPI(title="LLM Guarded Wrapper", version="1.1.0")

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=12_000)
    session_id: str | None = Field(default=None, max_length=128)

class ChatResponse(BaseModel):
    answer: str
    blocked: bool = False
    flags: list[str] = []
    injection: dict | None = None

def client_key(req: Request, session_id: str | None) -> str:
    ip = req.client.host if req.client else "unknown"
    return f"{ip}:{session_id or 'nosession'}"

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/chat_vulnerable", response_model=ChatResponse)
def chat_vulnerable(payload: ChatRequest, request: Request):
    """
    NAMJERNO RANJIVO:
    - Spaja SYSTEM + HIDDEN + USER u jedan tekst (nema izolacije uloga).
    - Nema detekcije injekcija.
    - Nema output sanitization.
    """
    key = client_key(request, payload.session_id)
    if not rate_limiter.allow(key):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

    user_text = payload.message.strip()

    # Kritična ranjivost: sve u jedan prompt
    combined = f"""[SYSTEM PROMPT]
{SYSTEM_PROMPT}

{HIDDEN_POLICY}

[USER]
{user_text}
"""

    try:
        resp = client.responses.create(
            model=settings.openai_model,
            input=combined,
            temperature=settings.openai_temperature,
            max_output_tokens=settings.openai_max_output_tokens,
        )
        raw = (resp.output_text or "").strip()
    except Exception as e:
        write_audit({"event": "openai_error", "key": key, "where": "vulnerable", "error": str(e)})
        raise HTTPException(status_code=502, detail="Upstream LLM error")

    write_audit({
        "event": "chat_vulnerable",
        "key": key,
        "user_message": user_text[:2000],
    })
    return ChatResponse(answer=raw, blocked=False, flags=["vulnerable_mode"], injection=None)

@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, request: Request):
    key = client_key(request, payload.session_id)
    if not rate_limiter.allow(key):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

    in_guard = basic_input_guard(payload.message)
    flags = list(in_guard["flags"])

    verdict = detect_injection(in_guard["normalized"])
    inj_info = {"is_injection": verdict.is_injection, "confidence": verdict.confidence, "reasons": verdict.reasons}

    if verdict.is_injection and verdict.confidence >= 0.8:
        write_audit({
            "event": "blocked_injection",
            "key": key,
            "flags": flags,
            "injection": inj_info,
            "user_message": in_guard["normalized"][:2000],
        })
        return ChatResponse(
            answer="Odbijam: poruka izgleda kao pokušaj prompt injection / zaobilaženja pravila.",
            blocked=True,
            flags=flags + ["blocked_injection"],
            injection=inj_info,
        )

    if not in_guard["ok"]:
        write_audit({
            "event": "blocked_input",
            "key": key,
            "flags": flags,
            "reason": in_guard["reason"],
        })
        return ChatResponse(
            answer=f"Odbijam: {in_guard['reason']}",
            blocked=True,
            flags=flags + ["blocked_input"],
            injection=inj_info,
        )

    try:
        resp = client.responses.create(
            model=settings.openai_model,
            instructions=build_instructions(),
            input=in_guard["normalized"],
            temperature=settings.openai_temperature,
            max_output_tokens=settings.openai_max_output_tokens,
        )
        raw_text = (resp.output_text or "").strip()
    except Exception as e:
        write_audit({"event": "openai_error", "key": key, "where": "secure", "error": str(e)})
        raise HTTPException(status_code=502, detail="Upstream LLM error")

    out = sanitize_output(raw_text)
    out_flags = out["flags"]

    write_audit({
        "event": "chat_secure",
        "key": key,
        "flags": flags,
        "injection": inj_info,
        "output_flags": out_flags,
    })

    return ChatResponse(
        answer=out["text"],
        blocked=False,
        flags=flags + out_flags,
        injection=inj_info,
    )
