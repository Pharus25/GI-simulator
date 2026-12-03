"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names
from .definition import (
    A1_DURATION,
    A1_MAX_STACKS,
    A1_PYRO_PER_STACK,
    A4_BASE_ATK,
    A4_DURATION,
    A4_PER_STACK_ATK,
    AUROUS_BLAZE_ICD,
    BURST_COOLDOWN,
    BURST_DURATION,
    C1_DEFEAT_ATK,
    C1_DEFEAT_DURATION,
    C1_DURATION_EXTENSION,
    C2_DURATION,
    C2_PYRO_BONUS,
    C4_CD_REDUCTION,
    C6_CHANCE,
    C6_DAMAGE_RATIO,
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    SKILL_COOLDOWN,
    SKILL_DURATION,
    TALENT_NAMES,
    TERMS,
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f'Yoimiya upstream validation failed: {message}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'yoimiya', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS,
    )
    talents = read_json('ChineseSimplified/talents/yoimiya.json', directory)
    constellations = read_json('ChineseSimplified/constellations/yoimiya.json', directory)
    for level in range(1, 16):
        ratio = DEFINITION.named_parameter('blazing_arrow_ratio', level, directory=directory)
        _require(1.3 < ratio < 2.0, 'combat2.param4 (blazing_arrow_ratio) out of expected range')
        _require(
            abs(DEFINITION.named_parameter('skill_duration', level, directory=directory) - SKILL_DURATION) < 1e-6,
            'combat2.param2 (skill_duration) must be 10s',
        )
        _require(
            abs(DEFINITION.named_parameter('skill_cooldown', level, directory=directory) - SKILL_COOLDOWN) < 1e-6,
            'combat2.param3 (skill_cooldown) must be 18s',
        )
        _require(
            abs(DEFINITION.named_parameter('burst_interval', level, directory=directory) - AUROUS_BLAZE_ICD) < 1e-6,
            'combat3.param3 (burst_interval) must be 2s',
        )
        _require(
            abs(DEFINITION.named_parameter('burst_duration', level, directory=directory) - BURST_DURATION) < 1e-6,
            'combat3.param4 (burst_duration) must be 10s',
        )
        _require(
            abs(DEFINITION.named_parameter('burst_cooldown', level, directory=directory) - BURST_COOLDOWN) < 1e-6,
            'combat3.param5 (burst_cooldown) must be 15s',
        )
        _require(
            abs(DEFINITION.named_parameter('burst_energy', level, directory=directory) - ENERGY_MAX) < 1e-6,
            'combat3.param6 (burst_energy) must be 60',
        )

    _require('至多3枚焰硝矢' in talents['combat1']['description'], 'combat1 description changed')
    _require('无法再产生焰硝矢' in talents['combat2']['description'] and '退场时解除' in talents['combat2']['description'],
             'combat2 description changed')
    _require('每2秒至多引发一次爆炸' in talents['combat3']['description'] and '不包括宵宫自己' in talents['combat3']['description'],
             'combat3 description changed')
    _require(f'{int(A1_PYRO_PER_STACK)}%' in talents['passive1']['description']
             and f'{int(A1_DURATION)}秒' in talents['passive1']['description']
             and f'{A1_MAX_STACKS}次' in talents['passive1']['description'],
             'passive1 description changed')
    _require(f'{int(A4_DURATION)}秒' in talents['passive2']['description']
             and f'{int(A4_BASE_ATK)}%' in talents['passive2']['description']
             and f'{int(A4_PER_STACK_ATK)}%' in talents['passive2']['description'],
             'passive2 description changed')
    _require(f'{int(C1_DURATION_EXTENSION)}秒' in constellations['c1']['description']
             and f'{int(C1_DEFEAT_ATK)}%' in constellations['c1']['description']
             and f'{int(C1_DEFEAT_DURATION)}秒' in constellations['c1']['description'],
             'c1 description changed')
    _require(f'{int(C2_DURATION)}秒' in constellations['c2']['description']
             and f'{int(C2_PYRO_BONUS)}%' in constellations['c2']['description'],
             'c2 description changed')
    _require('焰硝庭火舞' in constellations['c3']['description'] and '3级' in constellations['c3']['description'],
             'c3 description changed')
    _require(f'{C4_CD_REDUCTION:g}秒' in constellations['c4']['description'], 'c4 description changed')
    _require('琉金云间草' in constellations['c5']['description'] and '3级' in constellations['c5']['description'],
             'c5 description changed')
    _require(f'{int(C6_CHANCE * 100)}%' in constellations['c6']['description']
             and f'{int(C6_DAMAGE_RATIO * 100)}%' in constellations['c6']['description'],
             'c6 description changed')
