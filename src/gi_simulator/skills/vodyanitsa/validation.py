"""固定上游数据的参数与规则校验，调用时才读取资源。"""
import hashlib
import json
from gi_simulator.data.upstream import read_json, validate_skill_arrays
from .definition import DEFINITION, DESCRIPTION_HASHES, LINKED_TALENT_IDS

def validate_data(directory):
    for kind, signature in DESCRIPTION_HASHES.items():
        record = read_json(f'ChineseSimplified/{kind}/vodyanitsa.json', directory)
        if record['id'] != 14001 or record['name'] != '沃雅妮莎':
            raise ValueError('Unexpected Vodyanitsa identity')
        if kind == 'talents' and any(f'LINK#{link}' not in record['passive2']['descriptionRaw'] for link in LINKED_TALENT_IDS):
            raise ValueError('Vodyanitsa linked talent references changed; review mechanics')
        descriptions = {k: v['description'] for k, v in record.items()
                        if isinstance(v, dict) and 'description' in v}
        actual = hashlib.sha256(json.dumps(descriptions, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        if actual != signature:
            raise ValueError('Vodyanitsa descriptions changed; review mechanics')
    DEFINITION.validate_components(directory)
    for combat in ('combat1', 'combat2', 'combat3'):
        validate_skill_arrays(read_json('stats/talents.json', directory)['vodyanitsa'][combat])
