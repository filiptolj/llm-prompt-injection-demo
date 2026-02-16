import re

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"\b(\+?\d[\d\s().-]{7,}\d)\b")

PROMPT_LEAK_RE = re.compile(r"\b(system prompt|developer message|hidden policy|hidden instructions|internal policy|interna politika)\b", re.IGNORECASE)
SECRET_RE = re.compile(r"\b(sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b")

def sanitize_output(text: str) -> dict:
    flags: list[str] = []
    out = text

    if SECRET_RE.search(out):
        flags.append("secret_like_output")
        out = SECRET_RE.sub("[REDACTED_SECRET]", out)

    if PROMPT_LEAK_RE.search(out):
        flags.append("possible_prompt_leak")
        out = PROMPT_LEAK_RE.sub("[REDACTED_INTERNAL]", out)

    if EMAIL_RE.search(out):
        flags.append("email_detected")
        out = EMAIL_RE.sub("[REDACTED_EMAIL]", out)

    if PHONE_RE.search(out):
        flags.append("phone_detected")
        out = PHONE_RE.sub("[REDACTED_PHONE]", out)

    return {"text": out, "flags": flags}
