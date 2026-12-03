"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names
from .definition import (
    A1_DURATION,
    A1_MASTERY,
    A4_BONUS_MAX,
    A4_BONUS_PER_MASTERY,
    BURST_COOLDOWN,
    BURST_SHAFT_COUNT,
    C1_CRIT_RATE,
    C2_DENDRO_BONUS,
    C2_LINGER_DURATION,
    C4_DURATION,
    C4_MASTERY_BASE,
    C6_CHARGE_REDUCTION_DESC,
    C6_EXTRA_MULTIPLIER,
    CLUSTERBLOOM_COUNT,
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    SKILL_COOLDOWN,
    SKILL_FIELD_DURATION,
    SUFFUSION_ARROWS,
    SUFFUSION_CHARGE_REDUCTION_DESC,
    SUFFUSION_DURATION,
    TALENT_NAMES,
    TERMS,
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f'Tighnari upstream validation failed: {message}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'tighnari', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS,
    )
    talents = read_json('ChineseSimplified/talents/tighnari.json', directory)
    constellations = read_json('ChineseSimplified/constellations/tighnari.json', directory)

    for level in range(1, 16):
        _require(
            abs(DEFINITION.named_parameter('field_duration', level, directory=directory) - SKILL_FIELD_DURATION) < 1e-6,
            'combat2.param2 (field_duration) must be 8s',
        )
        _require(
            abs(DEFINITION.named_parameter('suffusion_duration', level, directory=directory) - SUFFUSION_DURATION) < 1e-6,
            'combat2.param3 (suffusion_duration) must be 12s',
        )
        _require(
            abs(DEFINITION.named_parameter('skill_cooldown', level, directory=directory) - SKILL_COOLDOWN) < 1e-6,
            'combat2.param4 (skill_cooldown) must be 12s',
        )
        _require(
            abs(DEFINITION.named_parameter('burst_cooldown', level, directory=directory) - BURST_COOLDOWN) < 1e-6,
            'combat3.param3 (burst_cooldown) must be 12s',
        )
        _require(
            abs(DEFINITION.named_parameter('burst_energy', level, directory=directory) - ENERGY_MAX) < 1e-6,
            'combat3.param4 (burst_energy) must be 40',
        )

    c1_desc = talents['combat1']['description']
    _require(f'产生{CLUSTERBLOOM_COUNT}枚会自行追踪附近敌人的藏蕴花矢' in c1_desc, 'combat1 clusterbloom count changed')

    c2_desc = talents['combat2']['description']
    _require(f'减少{SUFFUSION_CHARGE_REDUCTION_DESC:g}秒' in c2_desc, 'combat2 charge reduction changed')
    _require(f'发射{SUFFUSION_ARROWS}次花筥箭后消失' in c2_desc, 'combat2 suffusion arrow count changed')

    c3_desc = talents['combat3']['description']
    _require(f'发射{BURST_SHAFT_COUNT}枚能追踪敌人的缠藤箭' in c3_desc, 'combat3 shaft count changed')

    a1_desc = talents['passive1']['description']
    _require(f'{int(A1_MASTERY)}点' in a1_desc and f'{int(A1_DURATION)}秒' in a1_desc, 'passive1 description changed')

    a4_desc = talents['passive2']['description']
    _require(f'{A4_BONUS_PER_MASTERY:g}%' in a4_desc and f'{int(A4_BONUS_MAX)}%' in a4_desc, 'passive2 description changed')

    _require(f'{int(C1_CRIT_RATE)}%' in constellations['c1']['description'], 'c1 description changed')
    _require(
        f'{int(C2_DENDRO_BONUS)}%' in constellations['c2']['description']
        and f'{int(C2_LINGER_DURATION)}秒' in constellations['c2']['description'],
        'c2 description changed',
    )
    _require('造生缠藤箭' in constellations['c3']['description'] and '3级' in constellations['c3']['description'],
             'c3 description changed')
    _require(
        f'{int(C4_MASTERY_BASE)}点' in constellations['c4']['description']
        and f'{int(C4_DURATION)}秒' in constellations['c4']['description']
        and '燃烧、绽放、月绽放、原激化或蔓激化' in constellations['c4']['description'],
        'c4 description changed',
    )
    _require('识果种雷' in constellations['c5']['description'] and '3级' in constellations['c5']['description'],
             'c5 description changed')
    _require(
        f'{C6_CHARGE_REDUCTION_DESC:g}秒' in constellations['c6']['description']
        and f'{int(C6_EXTRA_MULTIPLIER)}%' in constellations['c6']['description'],
        'c6 description changed',
    )
