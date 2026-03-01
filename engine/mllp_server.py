import os
import sys
import json
import socket
import datetime as dt
from pathlib import Path
from typing import Tuple

import requests
from dotenv import load_dotenv

from engine.hl7_core import (
    parse_er7,
    get_msh_fields,
    validate_required,
    normalize_oru,
    normalize_adt,
)

load_dotenv()

MLLP_HOST = os.getenv("MLLP_HOST", "127.0.0.1")
MLLP_PORT = int(os.getenv("MLLP_PORT", "32575"))

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:18000")

BASE_DIR = Path(__file__).resolve().parent.parent
ARCHIVE_DIR = BASE_DIR / "data" / "archive"
DEADLETTER_DIR = BASE_DIR / "data" / "deadletter"

SB = b"\x0b"  # <VT>
EB = b"\x1c"  # <FS>
CR = b"\x0d"  # <CR>


def _utc_day() -> str:
    return dt.datetime.utcnow().strftime("%Y%m%d")


def dated_dir(root: Path) -> Path:
    d = root / _utc_day()
    d.mkdir(parents=True, exist_ok=True)
    return d


def write_artifact(root: Path, control_id: str, suffix: str, content: str) -> Path:
    d = dated_dir(root)
    p = d / f"{control_id}{suffix}"
    p.write_text(content, encoding="utf-8")
    return p


def read_mllp_message(conn: socket.socket) -> str:
    """
    Reads one MLLP framed message:
      <VT> ... <FS><CR>
    Returns raw ER7 text with normalized segment delimiters (\r).
    """
    buf = b""
    while True:
        chunk = conn.recv(4096)
        if not chunk:
            break
        buf += chunk
        if EB + CR in buf:
            break

    if not buf.startswith(SB):
        raise ValueError("Invalid MLLP framing: missing SB (<VT>)")

    body = buf[1:]
    end_idx = body.find(EB + CR)
    if end_idx == -1:
        raise ValueError("Invalid MLLP framing: missing EB+CR (<FS><CR>)")

    er7 = body[:end_idx].decode("utf-8", errors="replace")

    # Normalize segment delimiters: HL7 v2 segments should be separated by \r
    er7 = er7.replace("\r\n", "\r").replace("\n", "\r")
    if not er7.endswith("\r"):
        er7 += "\r"

    return er7


def build_ack(control_id: str, ack_code: str, error_text: str = "") -> str:
    """
    Minimal ACK with optional ERR segment.
    """
    ts = dt.datetime.utcnow().strftime("%Y%m%d%H%M%S")
    msh = f"MSH|^~\\&|HL7LAB|LAB|SENDER|SRC|{ts}||ACK|{control_id}-ACK|P|2.3"
    msa = f"MSA|{ack_code}|{control_id}"
    if error_text:
        err = f"ERR|||{error_text}"
        return "\r".join([msh, msa, err]) + "\r"
    return "\r".join([msh, msa]) + "\r"


def route_to_api(msg_type: str, control_id: str, raw_er7: str, normalized: dict) -> Tuple[bool, str]:
    if msg_type.startswith("ORU"):
        url = f"{API_BASE_URL}/ingest/oru"
    elif msg_type.startswith("ADT"):
        url = f"{API_BASE_URL}/ingest/adt"
    else:
        return False, f"Unsupported msg_type for API route: {msg_type}"

    payload = {
        "msg_type": msg_type,
        "control_id": control_id,
        "raw_er7": raw_er7,
        "normalized": normalized,
    }

    try:
        r = requests.post(url, json=payload, timeout=5)
        if 200 <= r.status_code < 300:
            return True, ""
        return False, f"API error {r.status_code}: {r.text}"
    except Exception as e:
        return False, f"API call failed: {e}"


def handle_message(raw_er7: str) -> Tuple[str, str, str]:
    """
    Returns: (control_id, msg_type, ack_er7)
    Always archives raw input. Dead-letters on any validation/routing error.
    """
    msg = parse_er7(raw_er7)
    msg_type, control_id = get_msh_fields(msg)

    if not control_id:
        control_id = f"NOCTRL-{dt.datetime.utcnow().strftime('%Y%m%d%H%M%S')}"

    # Always archive the raw message
    write_artifact(ARCHIVE_DIR, control_id, ".hl7", raw_er7)

    ok, err = validate_required(msg, msg_type)
    if not ok:
        write_artifact(DEADLETTER_DIR, control_id, ".hl7", raw_er7)
        write_artifact(
            DEADLETTER_DIR,
            control_id,
            ".error.json",
            json.dumps({"error": err, "msg_type": msg_type}, indent=2),
        )
        return control_id, msg_type, build_ack(control_id, "AE", err)

    # Normalize + route
    if msg_type.startswith("ORU"):
        normalized = normalize_oru(msg, control_id, msg_type)
    elif msg_type.startswith("ADT"):
        normalized = normalize_adt(msg, control_id, msg_type)
    else:
        err2 = f"Unsupported message type: {msg_type}"
        write_artifact(DEADLETTER_DIR, control_id, ".hl7", raw_er7)
        write_artifact(
            DEADLETTER_DIR,
            control_id,
            ".error.json",
            json.dumps({"error": err2, "msg_type": msg_type}, indent=2),
        )
        return control_id, msg_type, build_ack(control_id, "AE", err2)

    routed, route_err = route_to_api(msg_type, control_id, raw_er7, normalized)
    if not routed:
        write_artifact(DEADLETTER_DIR, control_id, ".hl7", raw_er7)
        write_artifact(
            DEADLETTER_DIR,
            control_id,
            ".error.json",
            json.dumps({"error": route_err, "msg_type": msg_type}, indent=2),
        )
        return control_id, msg_type, build_ack(control_id, "AE", route_err)

    return control_id, msg_type, build_ack(control_id, "AA")


def serve_forever() -> None:
    print(f"[mllp] listening on {MLLP_HOST}:{MLLP_PORT}")
    print(f"[mllp] routing to API: {API_BASE_URL}")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((MLLP_HOST, MLLP_PORT))
        s.listen(50)

        while True:
            conn, addr = s.accept()
            with conn:
                raw_er7 = ""
                try:
                    raw_er7 = read_mllp_message(conn)
                    control_id, msg_type, ack = handle_message(raw_er7)
                    conn.sendall(SB + ack.encode("utf-8") + EB + CR)
                    print(f"[mllp] {addr} type={msg_type} control_id={control_id} -> ACK")
                except Exception as e:
                    ctrl = f"ERR-{dt.datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
                    err_text = f"Server error: {e}"

                    # Ensure we still write evidence for debugging
                    try:
                        if raw_er7:
                            write_artifact(ARCHIVE_DIR, ctrl, ".hl7", raw_er7)
                            write_artifact(DEADLETTER_DIR, ctrl, ".hl7", raw_er7)
                        write_artifact(DEADLETTER_DIR, ctrl, ".error.json", json.dumps({"error": err_text}, indent=2))
                    except Exception:
                        pass

                    nack = build_ack(ctrl, "AR", err_text)
                    try:
                        conn.sendall(SB + nack.encode("utf-8") + EB + CR)
                    except Exception:
                        pass

                    print(f"[mllp] error from {addr}: {e}", file=sys.stderr)


if __name__ == "__main__":
    serve_forever()
