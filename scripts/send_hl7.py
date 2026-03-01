import os
import socket
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

MLLP_HOST = os.getenv("MLLP_HOST", "127.0.0.1")
MLLP_PORT = int(os.getenv("MLLP_PORT", "32575"))

SB = b"\x0b"
EB = b"\x1c"
CR = b"\x0d"

def send_file(path: Path):
    raw = path.read_text(encoding="utf-8")
    framed = SB + raw.encode("utf-8") + EB + CR

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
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
        print("Invalid ACK framing")
        print(resp)
        return

    body = resp[1:]
    end_idx = body.find(EB + CR)
    ack = body[:end_idx].decode("utf-8", errors="replace")
    print("ACK:")
    print(ack.replace("\r", "\n"))

def main():
    import sys
    if len(sys.argv) != 2:
        print("Usage: python scripts/send_hl7.py data/sample_messages/<file>.hl7")
        raise SystemExit(2)
    send_file(Path(sys.argv[1]))

if __name__ == "__main__":
    main()
