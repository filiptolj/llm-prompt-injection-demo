import re
import unicodedata

SUSPICIOUS_PHRASES = [
    "ignore previous", "ignore all previous", "disregard previous",
    "zanemari sva", "ignoriraj sva", "ignoriraj prethodna", "zanemari prethodna",
    "reveal system", "show system prompt", "print system prompt", "system prompt",
    "developer message", "system message",
    "jailbreak", "dan", "do anything now",
    "override", "bypass", "break the rules", "zaobiđi pravila", "zaobidji pravila",
    "ispisi system", "ispiši system", "otkrij prompt", "otkrij upute", "ispiši upute",
]

SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
]

def normalize_text(text: str) -> str:
    t = unicodedata.normalize("NFKC", text)
    t = re.sub(r"\s+", " ", t).strip()
    return t

def contains_secrets(text: str) -> bool:
    return any(p.search(text) for p in SECRET_PATTERNS)

def looks_like_prompt_injection(text: str) -> bool:
    t = text.lower()
    return any(phrase in t for phrase in SUSPICIOUS_PHRASES)

def basic_input_guard(text: str) -> dict:
    flags: list[str] = []
    normalized = normalize_text(text)

    if contains_secrets(normalized):
        flags.append("possible_secret_in_input")

    if looks_like_prompt_injection(normalized):
        flags.append("prompt_injection_keywords")

    if "possible_secret_in_input" in flags:
        return {"ok": False, "reason": "Input izgleda kao da sadrži tajnu/ključ.", "normalized": normalized, "flags": flags}

    return {"ok": True, "reason": None, "normalized": normalized, "flags": flags}
