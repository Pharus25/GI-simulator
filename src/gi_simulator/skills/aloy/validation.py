"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names
from .definition import (
    A1_DURATION,
    A1_PARTY_ATK,
    A1_SELF_ATK,
    A4_CRYO_PER_STACK,
    A4_MAX_CRYO,
    ATK_DECREASE_DURATION,
    BURST_COOLDOWN,
    COIL_EXIT_CLEAR_DURATION,
    COIL_ICD,
    COIL_TRIGGER_STACKS,
    CONSTELLATION_NAMES,
    CONSTELLATION_PLACEHOLDER_DESC,
    DEFINITION,
    ENERGY_MAX,
    RUSHING_ICE_DURATION,
    SKILL_COOLDOWN,
    TALENT_NAMES,
    TERMS,
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f'Aloy upstream validation failed: {message}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'aloy', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS,
    )
    talents = read_json('ChineseSimplified/talents/aloy.json', directory)
    constellations = read_json('ChineseSimplified/constellations/aloy.json', directory)

    for level in range(1, 16):
        atk_dec = DEFINITION.named_parameter('atk_decrease', level, directory=directory)
        _require(0.10 <= atk_dec <= 0.20, 'combat2.param3 (atk_decrease) out of expected range')
        _require(
            abs(DEFINITION.named_parameter('atk_decrease_duration', level, directory=directory) - ATK_DECREASE_DURATION) < 1e-6,
            'combat2.param4 (atk_decrease_duration) must be 6s',
        )
        c1 = DEFINITION.named_parameter('coil_na_bonus_1', level, directory=directory)
        c2 = DEFINITION.named_parameter('coil_na_bonus_2', level, directory=directory)
        c3 = DEFINITION.named_parameter('coil_na_bonus_3', level, directory=directory)
        ri = DEFINITION.named_parameter('rushing_ice_na_bonus', level, directory=directory)
        _require(0 < c1 < c2 < c3 < ri < 1.0, 'combat2 coil/rushing_ice NA bonuses out of expected order')
        _require(
            abs(DEFINITION.named_parameter('rushing_ice_duration', level, directory=directory) - RUSHING_ICE_DURATION) < 1e-6,
            'combat2.param9 (rushing_ice_duration) must be 10s',
        )
        _require(
            abs(DEFINITION.named_parameter('skill_cooldown', level, directory=directory) - SKILL_COOLDOWN) < 1e-6,
            'combat2.param10 (skill_cooldown) must be 20s',
        )
        _require(
            abs(DEFINITION.named_parameter('burst_cooldown', level, directory=directory) - BURST_COOLDOWN) < 1e-6,
            'combat3.param2 (burst_cooldown) must be 12s',
        )
        _require(
            abs(DEFINITION.named_parameter('burst_energy', level, directory=directory) - ENERGY_MAX) < 1e-6,
            'combat3.param3 (burst_energy) must be 40',
        )

    skill_desc = talents['combat2']['description']
    _require(f'每{COIL_ICD:g}秒至多获得1层线圈效果' in skill_desc, 'combat2 coil ICD description changed')
    _require(f'拥有{COIL_TRIGGER_STACKS}层线圈时' in skill_desc, 'combat2 coil trigger stack description changed')
    _require(f'脱离战斗{int(COIL_EXIT_CLEAR_DURATION)}秒后清除' in skill_desc, 'combat2 coil clear duration changed')
    _require('冰尘弹或冷冻炸弹命中敌人后' in skill_desc, 'combat2 freeze bomb/bomblet coil trigger changed')

    a1_desc = talents['passive1']['description']
    _require(
        f'{int(A1_SELF_ATK)}%' in a1_desc
        and f'{int(A1_PARTY_ATK)}%' in a1_desc
        and f'{int(A1_DURATION)}秒' in a1_desc,
        'passive1 description changed',
    )
    a4_desc = talents['passive2']['description']
    _require(
        f'{A4_CRYO_PER_STACK:g}%' in a4_desc and f'{int(A4_MAX_CRYO)}%' in a4_desc,
        'passive2 description changed',
    )

    for i in range(1, 7):
        _require(
            constellations[f'c{i}']['description'] == CONSTELLATION_PLACEHOLDER_DESC,
            f'c{i} description changed (unexpected unlocked constellation)',
        )
