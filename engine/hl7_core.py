import datetime as dt
import json
from typing import Tuple, Dict, Any, Optional

# hl7apy is used for safe segment/field access patterns
# Note: We still accept raw ER7 input and parse using hl7apy parser
from hl7apy.parser import parse_message

def _now_ts():
    return dt.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

def parse_er7(raw_er7: str):
    # Find groups disabled because we want robustness over strict conformance in this lab
    return parse_message(raw_er7, find_groups=False)

def get_msh_fields(msg) -> Tuple[str, str]:
    # MSH-9 message type, MSH-10 control ID
    # hl7apy gives attributes like msg.msh.msh_9.value when present
    msg_type = getattr(msg.msh.msh_9, "value", "") if hasattr(msg, "msh") else ""
    control_id = getattr(msg.msh.msh_10, "value", "") if hasattr(msg, "msh") else ""
    return msg_type, control_id

def validate_required(msg, msg_type: str) -> Tuple[bool, Optional[str]]:
    # Minimal “enterprise realistic” checks (expand as needed)
    # ADT: must have PID-3 (MRN)
    # ORU: must have PID-3, OBR-4 (test), and at least one OBX-5 (result)
    try:
        if msg_type.startswith("ADT"):
            if not hasattr(msg, "pid") or not getattr(msg.pid.pid_3, "value", ""):
                return False, "Missing PID-3 (MRN)"
            return True, None

        if msg_type.startswith("ORU"):
            if not hasattr(msg, "pid") or not getattr(msg.pid.pid_3, "value", ""):
                return False, "Missing PID-3 (MRN)"
            if not hasattr(msg, "obr") or not getattr(msg.obr.obr_4, "value", ""):
                return False, "Missing OBR-4 (Test Code)"
            if not hasattr(msg, "obx"):
                return False, "Missing OBX segment"
            # OBX can be repeating. hl7apy may represent as list-like.
            obx_segments = msg.obx if isinstance(msg.obx, list) else [msg.obx]
            has_obx5 = any(getattr(obx.obx_5, "value", "") for obx in obx_segments)
            if not has_obx5:
                return False, "Missing OBX-5 (Result Value)"
            return True, None

        # Other types accepted but treated as “unsupported route”
        return True, None
    except Exception as e:
        return False, f"Validation error: {e}"

def normalize_adt(msg, control_id: str, msg_type: str) -> Dict[str, Any]:
    pid = msg.pid
    return {
        "patient": {
            "mrn": getattr(pid.pid_3, "value", ""),
            "name": getattr(pid.pid_5, "value", ""),
            "dob": getattr(pid.pid_7, "value", ""),
            "sex": getattr(pid.pid_8, "value", "")
        },
        "meta": {
            "message_type": msg_type,
            "message_control_id": control_id,
            "timestamp": _now_ts()
        }
    }

def normalize_oru(msg, control_id: str, msg_type: str) -> Dict[str, Any]:
    pid = msg.pid
    obr = msg.obr
    obx_segments = msg.obx if isinstance(msg.obx, list) else [msg.obx]
    first_obx = obx_segments[0]

    return {
        "patient": {
            "mrn": getattr(pid.pid_3, "value", ""),
            "name": getattr(pid.pid_5, "value", ""),
            "dob": getattr(pid.pid_7, "value", ""),
            "sex": getattr(pid.pid_8, "value", "")
        },
        "order": {
            "placer": getattr(obr.obr_2, "value", ""),
            "filler": getattr(obr.obr_3, "value", ""),
            "test_code": getattr(obr.obr_4, "value", ""),
            "test_name": getattr(obr.obr_4, "value", "")
        },
        "result": {
            "value": getattr(first_obx.obx_5, "value", ""),
            "units": getattr(first_obx.obx_6, "value", ""),
            "abnormal_flag": getattr(first_obx.obx_8, "value", "")
        },
        "meta": {
            "message_type": msg_type,
            "message_control_id": control_id,
            "timestamp": _now_ts()
        }
    }
