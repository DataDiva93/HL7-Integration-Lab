# HL7 Integration Lab (Pure Python)

This lab demonstrates production-style HL7 interface engineering:
- MLLP server (listener) and client (sender)
- HL7 parsing, validation
- Correct ACK/NACK behavior
- Routing to downstream API
- Archiving + dead-letter + replay
- Persistence + idempotency (unique control_id)

## Ports (non-default)
- MLLP Engine: 127.0.0.1:32575
- Receiver API: 127.0.0.1:18000
- Postgres: 127.0.0.1:15432 (docker maps to container 5432)

## Quickstart

### 1) Environment
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
