"""固定上游数据的参数与规则校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_skill_arrays
from .definition import DEFINITION

def validate_data(directory):
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['skirk']
    validate_skill_arrays({**{f'e_{key}': value for key, value in values['combat2'].items()},
                           **{f'q_{key}': value for key, value in values['combat3'].items()}})
    text = read_json('ChineseSimplified/talents/skirk.json', directory)
    for key in ('passive1', 'passive2', 'passive3'):
        if not text[key]['name'] or not text[key]['description']:
            raise ValueError(f'Missing Skirk {key}')
