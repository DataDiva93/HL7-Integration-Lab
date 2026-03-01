# Error Handling Runbook

## Symptoms
- Sender receives ACK AE/AR
- Messages accumulate in data/deadletter

## Triage steps
1. Identify control_id from ACK MSA segment.
2. Open deadletter error JSON:
   data/deadletter/YYYYMMDD/<control_id>.error.json
3. Confirm if failure is:
   - Validation failure (missing PID-3, OBR-4, OBX-5)
   - Downstream API failure (HTTP error or timeout)
4. Fix root cause (message generation, API availability, mapping)
5. Replay using:
   python scripts/replay_from_deadletter.py

## Common causes
- Missing required HL7 fields
- Receiver API down
- Port conflicts
