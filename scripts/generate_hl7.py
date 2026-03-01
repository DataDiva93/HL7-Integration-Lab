import os
import random
import uuid
import datetime as dt
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = BASE_DIR / "data" / "sample_messages"
OUT_DIR.mkdir(parents=True, exist_ok=True)

def ts():
    return dt.datetime.utcnow().strftime("%Y%m%d%H%M%S")

def control_id():
    # deterministic enough for lab but unique
    return uuid.uuid4().hex[:20].upper()

def mk_adt(valid=True):
    cid = control_id()
    mrn = f"MRN{random.randint(100000,999999)}"
    if not valid:
        mrn = ""  # break PID-3 requirement

    msg = "\r".join([
        f"MSH|^~\\&|SENDER|SRC|HL7LAB|LAB|{ts()}||ADT^A01|{cid}|P|2.3",
        "EVN|A01|" + ts(),
        f"PID|1||{mrn}^^^HOSP^MR||DOE^JANE||19800101|F|||123 MAIN ST^^ROCHESTER^MN^55901||5551234567",
        "PV1|1|I|W^389^1^HOSP||||1234^PROVIDER^PRIMARY"
    ]) + "\r"
    return cid, "ADT^A01", msg

def mk_oru(valid=True):
    cid = control_id()
    mrn = f"MRN{random.randint(100000,999999)}"
    test_code = "GLU"
    result_val = str(random.randint(60, 250))

    if not valid:
        result_val = ""  # break OBX-5 requirement

    msg = "\r".join([
        f"MSH|^~\\&|SENDER|SRC|HL7LAB|LAB|{ts()}||ORU^R01|{cid}|P|2.3",
        f"PID|1||{mrn}^^^HOSP^MR||DOE^JANE||19800101|F",
        f"OBR|1|PL{random.randint(1000,9999)}|FI{random.randint(1000,9999)}|{test_code}^GLUCOSE",
        f"OBX|1|NM|{test_code}^GLUCOSE||{result_val}|mg/dL|70-110|H|||F"
    ]) + "\r"
    return cid, "ORU^R01", msg

def main():
    n = int(os.getenv("GEN_COUNT", "50"))
    invalid_every = int(os.getenv("INVALID_EVERY", "10"))

    written = 0
    for i in range(1, n + 1):
        make_invalid = (invalid_every > 0 and i % invalid_every == 0)
        if random.random() < 0.5:
            cid, t, m = mk_adt(valid=not make_invalid)
        else:
            cid, t, m = mk_oru(valid=not make_invalid)

        fn = OUT_DIR / f"{t.replace('^','_')}_{cid}.hl7"
        fn.write_text(m, encoding="utf-8")
        written += 1

    print(f"Wrote {written} messages to {OUT_DIR}")

if __name__ == "__main__":
    main()
