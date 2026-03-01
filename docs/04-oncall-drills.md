# On-call Drills

## Drill 1: Downstream outage
1. Stop receiver API.
2. Send a valid ORU message.
3. Confirm:
   - ACK AE with API failure
   - Message in deadletter
4. Restart API and replay deadletter.
5. Confirm message stored in DB.

## Drill 2: Malformed message
1. Generate messages with invalid_every=1:
   INVALID_EVERY=1 python scripts/generate_hl7.py
2. Send an invalid message.
3. Confirm validation NACK/AE and deadletter artifacts.

## Drill 3: Burst test
1. Generate 200 messages:
   GEN_COUNT=200 python scripts/generate_hl7.py
2. Send 20 quickly (loop).
3. Confirm:
   - throughput
   - failure rate
   - archive completeness
