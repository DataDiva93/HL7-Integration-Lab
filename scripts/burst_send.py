import os
import time
import socket
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

MLLP_HOST = os.getenv("MLLP_HOST", "127.0.0.1")
MLLP_PORT = int(os.getenv("MLLP_PORT", "32575"))

SB = b"\x0b"
EB = b"\x1c"
CR = b"\x0d"

def send_er7(raw: str) -> str:
    framed = SB + raw.encode("utf-8") + EB + CR
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(5)
        s.connect((MLLP_HOST, MLLP_PORT))
        s.sendall(framed)

        resp = b""
        while True:
            chunk = s.recv(4096)
            if not chunk:
                break
            resp += chunk
            if EB + CR in resp:
                break

    if not resp.startswith(SB):
        return "INVALID_ACK_FRAMING"

    body = resp[1:]
    end_idx = body.find(EB + CR)
    return body[:end_idx].decode("utf-8", errors="replace")

def iter_messages(folder: Path):
    for p in sorted(folder.glob("*.hl7")):
        yield p

def parse_ack_code(ack_er7: str) -> str:
    # MSA|AA|<control_id> or MSA|AE|...
    for line in ack_er7.split("\r"):
        if line.startswith("MSA|"):
            parts = line.split("|")
            if len(parts) >= 2:
                return parts[1].strip()
    return "UNKNOWN"

def main():
    import argparse

    parser = argparse.ArgumentParser(description="Burst-send HL7 messages over MLLP.")
    parser.add_argument("--dir", default="data/sample_messages", help="Directory containing .hl7 files")
    parser.add_argument("--limit", type=int, default=50, help="Max number of files to send")
    parser.add_argument("--sleep-ms", type=int, default=20, help="Delay between sends in milliseconds")
    parser.add_argument("--stop-on-ar", action="store_true", help="Stop if ACK code AR is received")
    args = parser.parse_args()

    folder = Path(args.dir)
    if not folder.exists():
        raise SystemExit(f"Directory not found: {folder}")

    files = list(iter_messages(folder))[: args.limit]
    if not files:
        raise SystemExit(f"No .hl7 files found in {folder}")

    aa = ae = ar = other = 0
    start = time.time()

    for idx, p in enumerate(files, start=1):
        raw = p.read_text(encoding="utf-8")
        try:
            ack = send_er7(raw)
            code = parse_ack_code(ack)
        except Exception as e:
            code = "EXC"
            ack = f"{e}"

        if code == "AA":
            aa += 1
        elif code == "AE":
            ae += 1
        elif code == "AR":
            ar += 1
            if args.stop_on_ar:
                print(f"[{idx}/{len(files)}] {p.name} -> AR (stopping)")
                break
        else:
            other += 1

        if idx % 10 == 0 or idx == len(files):
            elapsed = max(time.time() - start, 0.0001)
            rate = idx / elapsed
            print(f"[{idx}/{len(files)}] AA={aa} AE={ae} AR={ar} OTHER={other} rate={rate:.1f}/s")

        time.sleep(max(args.sleep_ms, 0) / 1000.0)

    elapsed = max(time.time() - start, 0.0001)
    sent = aa + ae + ar + other
    print("\nSummary")
    print(f"Sent: {sent}")
    print(f"AA: {aa}  AE: {ae}  AR: {ar}  OTHER: {other}")
    print(f"Elapsed: {elapsed:.2f}s  Avg rate: {sent/elapsed:.1f}/s")
    print(f"Archive: data/archive/YYYYMMDD/")
    print(f"Dead-letter: data/deadletter/YYYYMMDD/")

if __name__ == "__main__":
    main()
