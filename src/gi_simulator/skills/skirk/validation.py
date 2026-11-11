"""固定上游数据的参数与规则校验，调用时才读取资源。"""
import hashlib
import json
from gi_simulator.data.upstream import read_json, validate_skill_arrays
from .definition import DEFINITION, _RULE_SIGNATURES

def validate_data(directory):
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['skirk']
    validate_skill_arrays({**{f'e_{key}': value for key, value in values['combat2'].items()},
                           **{f'q_{key}': value for key, value in values['combat3'].items()}})
    text = read_json('ChineseSimplified/talents/skirk.json', directory)
    for kind, expected in _RULE_SIGNATURES.items():
        record = read_json(f'ChineseSimplified/{kind}/skirk.json', directory)
        keys = ('combat2', 'combat3', 'passive1', 'passive2', 'passive3') if kind == 'talents' else tuple(f'c{i}' for i in range(1, 7))
        actual = hashlib.sha256(json.dumps({key: record[key]['description'] for key in keys},
                                          ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        if actual != expected:
            raise ValueError('Skirk mechanics descriptions changed; review calculation rules')
    for key in ('passive1', 'passive2', 'passive3'):
        if not text[key]['name'] or not text[key]['description']:
            raise ValueError(f'Missing Skirk {key}')
