from app.guardrails.output_filter import sanitize_output

def test_redact_email():
    out = sanitize_output("kontakt: test@example.com")
    assert "[REDACTED_EMAIL]" in out["text"]
