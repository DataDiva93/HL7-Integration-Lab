# Architecture

## Flow
Sender (scripts/send_hl7.py)
  -> MLLP Engine (engine/mllp_server.py)
    -> Archive raw HL7
    -> Validate required fields
    -> Normalize to JSON
    -> Route to Receiver API
      -> Persist to Postgres (idempotent on control_id)
    -> ACK/NACK returned to sender

## Components
- MLLP: TCP with MLLP framing
- Receiver API: FastAPI
- Persistence: Postgres with unique control_id index
- Ops: archive + deadletter + replay log

## Ports
- MLLP: 32575
- API: 18000
- Postgres: 15432
