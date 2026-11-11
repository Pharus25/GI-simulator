"""固定上游数据的参数与规则校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_skill_arrays
from .definition import DEFINITION

def validate_data(directory) -> None:
    """Validate every upstream parameter used by this character before installation."""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['escoffier']
    validate_skill_arrays({
        'skill_duration': values['combat2']['param3'],
    })
    text = read_json('ChineseSimplified/talents/escoffier.json', directory)
    for passive in ('passive1', 'passive2'):
        if not text[passive]['name']:
            raise ValueError(f'Missing Escoffier {passive} name')
