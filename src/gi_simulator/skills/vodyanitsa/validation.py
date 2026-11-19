"""固定上游数据的参数与规则校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_skill_arrays, validate_character_names
from .definition import DEFINITION, LINKED_TALENT_IDS, TALENT_NAMES, CONSTELLATION_NAMES, TERMS

def validate_data(directory):
    for kind in ('talents', 'constellations'):
        record = read_json(f'ChineseSimplified/{kind}/vodyanitsa.json', directory)
        if record['id'] != 14001 or record['name'] != '沃雅妮莎':
            raise ValueError('Unexpected Vodyanitsa identity')
        if kind == 'talents' and any(f'LINK#{link}' not in record['passive2']['descriptionRaw'] for link in LINKED_TALENT_IDS):
            raise ValueError('Vodyanitsa linked talent references changed; review mechanics')
    DEFINITION.validate_components(directory)
    for combat in ('combat1', 'combat2', 'combat3'):
        validate_skill_arrays(read_json('stats/talents.json', directory)['vodyanitsa'][combat])
    validate_character_names('vodyanitsa', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
