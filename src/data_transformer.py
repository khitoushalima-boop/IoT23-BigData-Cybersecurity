
import math
from typing import Any, Dict


INTEGER_FIELDS = {
    "id.orig_p",
    "id.resp_p",
    "orig_bytes",
    "resp_bytes",
    "missed_bytes",
    "orig_pkts",
    "orig_ip_bytes",
    "resp_pkts",
    "resp_ip_bytes",
}

FLOAT_FIELDS = {
    "ts",
    "duration",
}

STRING_FIELDS = {
    "uid",
    "id.orig_h",
    "id.resp_h",
    "proto",
    "service",
    "conn_state",
    "local_orig",
    "local_resp",
    "history",
    "tunnel_parents",
    "label",
    "detailed-label",
    "capture",
}


def clean_value(value: Any):
    if value is None:
        return None

    value = str(value).strip()

    if value == "":
        return None

    return value


def to_integer(value: Any):
    value = clean_value(value)

    if value is None or value == "-":
        return None

    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def to_float(value: Any):
    value = clean_value(value)

    if value is None or value == "-":
        return None

    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (ValueError, TypeError):
        return None


def transform_record(record: Dict[str, Any]) -> Dict[str, Any]:
    document = {}

    for field in INTEGER_FIELDS:
        document[field] = to_integer(record.get(field))

    for field in FLOAT_FIELDS:
        document[field] = to_float(record.get(field))

    for field in STRING_FIELDS:
        document[field] = clean_value(record.get(field))

    capture = document.get("capture")
    uid = document.get("uid")

    if capture and uid:
        document["_id"] = f"{capture}:{uid}"

    return document


if __name__ == "__main__":
    sample = {
        "ts": "1540469302.538640",
        "uid": "ABC123",
        "id.orig_h": "192.168.1.132",
        "id.orig_p": "58687",
        "id.resp_h": "216.239.35.4",
        "id.resp_p": "123",
        "proto": "udp",
        "service": "-",
        "duration": "0.114184",
        "orig_bytes": "48",
        "resp_bytes": "48",
        "conn_state": "SF",
        "local_orig": "-",
        "local_resp": "-",
        "missed_bytes": "0",
        "history": "Dd",
        "orig_pkts": "1",
        "orig_ip_bytes": "76",
        "resp_pkts": "1",
        "resp_ip_bytes": "76",
        "tunnel_parents": "-",
        "label": "benign",
        "detailed-label": "-",
        "capture": "CTU-Honeypot-Capture-4-1",
    }

    document = transform_record(sample)

    print("DOCUMENT TRANSFORME :")
    for key, value in document.items():
        print(f"{key}: {value!r} ({type(value).__name__})")
