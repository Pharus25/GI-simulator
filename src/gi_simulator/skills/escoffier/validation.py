"""固定上游数据的参数与规则校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_skill_arrays
from .definition import DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES


def validate_data(directory) -> None:
    """Validate every upstream parameter and display name used by this character before installation."""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['escoffier']
    validate_skill_arrays({
        'skill_duration': values['combat2']['param3'],
    })
    for kind, names in (('talents', TALENT_NAMES), ('constellations', CONSTELLATION_NAMES)):
        record = read_json(f'ChineseSimplified/{kind}/escoffier.json', directory)
        for part, expected in names.items():
            if record[part]['name'] != expected:
                raise ValueError(f'Escoffier {part} name changed upstream: {record[part]["name"]!r} '
                                 f'(definition.py expects {expected!r})')
