import json
import time
from pathlib import Path
from ..config import settings

def write_audit(event: dict) -> None:
    Path(settings.audit_log_path).parent.mkdir(parents=True, exist_ok=True)
    event = dict(event)
    event["ts"] = time.time()
    with open(settings.audit_log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")
