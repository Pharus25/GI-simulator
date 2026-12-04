"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names
from .definition import (
    CONSTELLATION_NAMES,
    DEFINITION,
    SKILL_COOLDOWN,
    BURST_DURATION,
    TALENT_NAMES,
    TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'xianyun',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    if DEFINITION.named_parameter('skill_cooldown', 1, directory=directory) != SKILL_COOLDOWN:
        raise ValueError('Xianyun skill cooldown mismatch')
    if DEFINITION.named_parameter('burst_duration', 1, directory=directory) != BURST_DURATION:
        raise ValueError('Xianyun burst duration mismatch')
    talents = read_json('ChineseSimplified/talents/xianyun.json', directory)
    if '4%' not in talents['passive1']['description'] or '10%' not in talents['passive1']['description']:
        raise ValueError('Xianyun passive1 crit rate text mismatch')
    if '9000' not in talents['passive2']['description'] or '200%' not in talents['passive2']['description']:
        raise ValueError('Xianyun passive2 flat bonus text mismatch')
