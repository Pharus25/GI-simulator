"""固定上游数据的参数与规则校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_skill_arrays, validate_character_names
from .definition import DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS


def validate_data(directory) -> None:
    """Validate every upstream parameter and display name used by this character before installation."""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['escoffier']
    validate_skill_arrays({
        'skill_duration': values['combat2']['param3'],
        'arkhe_interval': values['combat2']['param5'],
    })
    validate_character_names('escoffier', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
