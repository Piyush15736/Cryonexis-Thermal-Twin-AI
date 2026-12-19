"""Run from the repository root with python -m aws_backend.verify."""
from datetime import datetime, timezone
import json
from pathlib import Path
from core.cloud import invoke

event=json.loads(Path(__file__).with_name("test_event.json").read_text())
try:
    result=invoke(**event)
except Exception as exc:
    raise SystemExit(f"Cloud verification failed ({type(exc).__name__}). Check login, region, role and package.") from None
print(datetime.now(timezone.utc).isoformat(), "Lambda matched local calculation")
print(json.dumps(result["best"],indent=2))
