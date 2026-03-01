# Interface Control Document (ICD)

## Supported Message Types
- ADT^A01
- ORU^R01

## Transport
- MLLP over TCP
- Host: 127.0.0.1
- Port: 32575

## ACK Rules
- AA: accepted and routed to receiver API
- AE: accepted but error (validation failure or routing failure)
- AR: application reject (server-level failure)

## Routing
- ORU^R01 -> POST http://127.0.0.1:18000/ingest/oru
- ADT^A01 -> POST http://127.0.0.1:18000/ingest/adt

## Archiving
- Archive: data/archive/YYYYMMDD/<control_id>.hl7
- Dead-letter: data/deadletter/YYYYMMDD/<control_id>.hl7 + <control_id>.error.json

## Idempotency
- Postgres enforces uniqueness on control_id.

