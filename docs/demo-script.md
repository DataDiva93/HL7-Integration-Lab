# 10-Minute Live Demo Script (HL7 Integration Lab)

## Objective
Demonstrate production-style HL7 interface engineering:
MLLP ingest, validation, ACK/NACK, routing, persistence, dead-letter, replay, and ops workflow.

## Pre-flight (1 minute)
In three terminals:

### Terminal A: Postgres
```bash
docker compose -f ops/docker-compose.yml up -d
