"""固定上游数据的参数与规则校验，调用时才读取资源。"""
import hashlib
import json
from gi_simulator.data.upstream import read_json
from .definition import DEFINITION, RULE_SIGNATURES

def validate_data(directory):
    DEFINITION.validate_components(directory)

    for kind, signature in RULE_SIGNATURES.items():
        record = read_json(f"ChineseSimplified/{kind}/furina.json", directory)
        descriptions = {
            k: v["description"] for k, v in record.items() if isinstance(v, dict) and "description" in v
        }
        actual = hashlib.sha256(
            json.dumps(descriptions, ensure_ascii=False, sort_keys=True).encode()
        ).hexdigest()
        if actual != signature:
            raise ValueError("Furina descriptions changed; review mechanics")
