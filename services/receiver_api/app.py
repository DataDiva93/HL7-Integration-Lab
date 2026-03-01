import os
import json
import psycopg2
from psycopg2.extras import Json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

PG_HOST = os.getenv("PG_HOST", "127.0.0.1")
PG_PORT = int(os.getenv("PG_PORT", "15432"))
PG_DB = os.getenv("PG_DB", "hl7lab")
PG_USER = os.getenv("PG_USER", "hl7")
PG_PASSWORD = os.getenv("PG_PASSWORD", "hl7")

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

app = FastAPI(title="HL7 Receiver API", version="1.0.0", redoc_url=None)

REDOC_HTML = """
<!DOCTYPE html>
<html>
  <head>
    <title>HL7 Receiver API - ReDoc</title>
    <meta charset="utf-8"/>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>body { margin: 0; padding: 0; }</style>
  </head>
  <body>
    <redoc spec-url="/openapi.json"></redoc>
    <script src="https://cdn.jsdelivr.net/npm/redoc@2/bundles/redoc.standalone.js"></script>
  </body>
</html>
"""

@app.get("/redoc", include_in_schema=False)
def redoc():
    return HTMLResponse(REDOC_HTML)

class IngestPayload(BaseModel):
    msg_type: str
    control_id: str
    raw_er7: str
    normalized: dict

def get_conn():
    return psycopg2.connect(
        host=PG_HOST, port=PG_PORT, dbname=PG_DB, user=PG_USER, password=PG_PASSWORD
    )

@app.get("/health")
def health():
    return {"ok": True}

def upsert_ingest(payload: IngestPayload):
    sql = """
    insert into hl7_ingest (msg_type, control_id, raw_er7, normalized, status, error)
    values (%s, %s, %s, %s, %s, %s)
    on conflict (control_id) do update
      set msg_type = excluded.msg_type,
          raw_er7 = excluded.raw_er7,
          normalized = excluded.normalized,
          status = excluded.status,
          error = excluded.error;
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (
                payload.msg_type,
                payload.control_id,
                payload.raw_er7,
                Json(payload.normalized),
                "stored",
                None
            ))

@app.post("/ingest/oru")
def ingest_oru(payload: IngestPayload):
    if not payload.control_id or not payload.msg_type:
        raise HTTPException(status_code=400, detail="control_id and msg_type required")
    upsert_ingest(payload)
    return {"ok": True, "control_id": payload.control_id, "type": payload.msg_type}

@app.post("/ingest/adt")
def ingest_adt(payload: IngestPayload):
    if not payload.control_id or not payload.msg_type:
        raise HTTPException(status_code=400, detail="control_id and msg_type required")
    upsert_ingest(payload)
    return {"ok": True, "control_id": payload.control_id, "type": payload.msg_type}
