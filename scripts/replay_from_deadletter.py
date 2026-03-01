import os
import json
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DEADLETTER_DIR = BASE_DIR / "data" / "deadletter"
REPLAY_LOG = BASE_DIR / "data" / "replay_log.jsonl"

def iter_deadletter_messages():
    if not DEADLETTER_DIR.exists():
        return
    for day_dir in sorted(DEADLETTER_DIR.glob("*")):
        if not day_dir.is_dir():
            continue
        for msg_file in sorted(day_dir.glob("*.hl7")):
            yield msg_file

def main():
    import subprocess
    count = 0
    for msg_file in iter_deadletter_messages():
        try:
            # Basic replay only: just re-send as-is
            cmd = ["python", "scripts/send_hl7.py", str(msg_file)]
            p = subprocess.run(cmd, capture_output=True, text=True)
            entry = {
                "ts": datetime.utcnow().isoformat() + "Z",
                "file": str(msg_file),
                "rc": p.returncode,
                "stdout": p.stdout[-2000:],
                "stderr": p.stderr[-2000:]
            }
            REPLAY_LOG.parent.mkdir(parents=True, exist_ok=True)
            with REPLAY_LOG.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
            count += 1
        except Exception as e:
            entry = {
                "ts": datetime.utcnow().isoformat() + "Z",
                "file": str(msg_file),
                "error": str(e)
            }
            with REPLAY_LOG.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")

    print(f"Replayed {count} deadletter messages. Log: {REPLAY_LOG}")

if __name__ == "__main__":
    main()
