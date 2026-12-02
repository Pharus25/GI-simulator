"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names
from .definition import (
    BURST_COOLDOWN,
    C1_BASE_DURATION,
    C1_MAX_DURATION,
    C1_PER_STACK_DURATION,
    C1_PHYSICAL_BONUS,
    C4_DAMAGE_BONUS,
    C4_HP_THRESHOLD,
    C6_INITIAL_STACKS,
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    GRIMHEART_DEF_PER_STACK,
    GRIMHEART_DURATION,
    LIGHTFALL_MAX_STACKS,
    RES_SHRED_DURATION,
    SKILL_HOLD_COOLDOWN,
    SKILL_PRESS_COOLDOWN,
    TALENT_NAMES,
    TERMS,
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f'Eula upstream validation failed: {message}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'eula', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS,
    )
    talents = read_json('ChineseSimplified/talents/eula.json', directory)
    constellations = read_json('ChineseSimplified/constellations/eula.json', directory)
    for level in range(1, 16):
        _require(
            abs(DEFINITION.named_parameter('grimheart_def_bonus', level, directory=directory)
                - GRIMHEART_DEF_PER_STACK / 100) < 1e-6,
            'combat2.param9 (grimheart_def_bonus) must be 30%',
        )
        _require(
            abs(DEFINITION.named_parameter('grimheart_duration', level, directory=directory)
                - GRIMHEART_DURATION) < 1e-6,
            'combat2.param13 (grimheart_duration) must be 18s',
        )
        _require(
            abs(DEFINITION.named_parameter('res_shred_duration', level, directory=directory)
                - RES_SHRED_DURATION) < 1e-6,
            'combat2.param6 (res_shred_duration) must be 7s',
        )
        _require(
            abs(DEFINITION.named_parameter('skill_press_cooldown', level, directory=directory)
                - SKILL_PRESS_COOLDOWN) < 1e-6,
            'combat2.param7 (skill_press_cooldown) must be 4s',
        )
        _require(
            abs(DEFINITION.named_parameter('skill_hold_cooldown', level, directory=directory)
                - SKILL_HOLD_COOLDOWN) < 1e-6,
            'combat2.param8 (skill_hold_cooldown) must be 10s',
        )
        _require(
            abs(DEFINITION.named_parameter('lightfall_max_stacks', level, directory=directory)
                - LIGHTFALL_MAX_STACKS) < 1e-6,
            'combat3.param4 (lightfall_max_stacks) must be 30',
        )
        _require(
            abs(DEFINITION.named_parameter('burst_cooldown', level, directory=directory)
                - BURST_COOLDOWN) < 1e-6,
            'combat3.param5 (burst_cooldown) must be 20s',
        )
        _require(
            abs(DEFINITION.named_parameter('burst_energy', level, directory=directory)
                - ENERGY_MAX) < 1e-6,
            'combat3.param6 (burst_energy) must be 80',
        )
        phys = DEFINITION.named_parameter('physical_res_shred', level, directory=directory)
        cryo = DEFINITION.named_parameter('cryo_res_shred', level, directory=directory)
        _require(0.15 < phys <= 0.25 + 1e-6 and abs(phys - cryo) < 1e-6,
                 'combat2.param4/param5 RES shred out of expected range')

    _require('最多叠加2次' in talents['combat2']['description'] and '0.3秒' in talents['combat2']['description'],
             'combat2 description changed')
    _require('至多持续存在7秒' in talents['combat3']['description'] and '0.1秒' in talents['combat3']['description'],
             'combat3 description changed')
    _require('2层冷酷之心' in talents['passive1']['description'] and '50%' in talents['passive1']['description'],
             'passive1 description changed')
    _require('重置' in talents['passive2']['description'] and '冷酷之心' in talents['passive2']['description'],
             'passive2 description changed')
    _require(f'{int(C1_PHYSICAL_BONUS)}%' in constellations['c1']['description']
             and f'{int(C1_BASE_DURATION)}秒' in constellations['c1']['description']
             and f'{int(C1_PER_STACK_DURATION)}秒' in constellations['c1']['description']
             and f'{int(C1_MAX_DURATION)}秒' in constellations['c1']['description'],
             'c1 description changed')
    _require('冷却时间' in constellations['c2']['description'] and '长按' in constellations['c2']['description'],
             'c2 description changed')
    _require('凝浪之光剑' in constellations['c3']['description'] and '3级' in constellations['c3']['description'],
             'c3 description changed')
    _require(f'{C4_HP_THRESHOLD}%' in constellations['c4']['description']
             and f'{int(C4_DAMAGE_BONUS)}%' in constellations['c4']['description'],
             'c4 description changed')
    _require('冰潮的涡旋' in constellations['c5']['description'] and '3级' in constellations['c5']['description'],
             'c5 description changed')
    _require(f'{C6_INITIAL_STACKS}层' in constellations['c6']['description']
             and '50%' in constellations['c6']['description'],
             'c6 description changed')
