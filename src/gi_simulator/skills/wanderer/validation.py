"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names
from .definition import (
    A1_CRYO_CRIT_RATE,
    A1_ELECTRO_ENERGY,
    A1_ELECTRO_ICD,
    A1_HYDRO_POINTS,
    A1_MAX_ELEMENTS,
    A1_PYRO_ATK_PERCENT,
    A4_ARROW_COUNT,
    A4_ARROW_MULTIPLIER,
    A4_BASE_PROB,
    A4_ICD,
    A4_PROB_STEP,
    BURST_COOLDOWN,
    C1_A4_ARROW_BONUS,
    C1_ATK_SPD,
    C2_BURST_DMG_MAX,
    C2_BURST_DMG_PER_POINT,
    C4_MAX_ELEMENTS,
    C6_EXTRA_RATIO,
    C6_ICD,
    C6_MAX_PROCS,
    C6_POINT_RESTORE,
    C6_POINT_THRESHOLD,
    CHARGED_STAMINA,
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    INITIAL_POINTS,
    SKILL_COOLDOWN,
    TALENT_NAMES,
    TERMS,
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f'Wanderer upstream validation failed: {message}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'wanderer', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS,
    )
    talents = read_json('ChineseSimplified/talents/wanderer.json', directory)
    constellations = read_json('ChineseSimplified/constellations/wanderer.json', directory)

    for level in range(1, 16):
        _require(
            abs(DEFINITION.named_parameter('charged_stamina', level, directory=directory) - CHARGED_STAMINA) < 1e-6,
            'combat1.param6 (charged_stamina) must be 50',
        )
        _require(
            abs(DEFINITION.named_parameter('initial_points', level, directory=directory) - INITIAL_POINTS) < 1e-6,
            'combat2.param4 (initial_points) must be 100',
        )
        _require(
            abs(DEFINITION.named_parameter('skill_cooldown', level, directory=directory) - SKILL_COOLDOWN) < 1e-6,
            'combat2.param5 (skill_cooldown) must be 6s',
        )
        _require(
            abs(DEFINITION.named_parameter('burst_cooldown', level, directory=directory) - BURST_COOLDOWN) < 1e-6,
            'combat3.param2 (burst_cooldown) must be 15s',
        )
        _require(
            abs(DEFINITION.named_parameter('burst_energy', level, directory=directory) - ENERGY_MAX) < 1e-6,
            'combat3.param3 (burst_energy) must be 60',
        )

    a1_desc = talents['passive1']['description']
    _require(
        f'{A1_HYDRO_POINTS}点' in a1_desc
        and f'{int(A1_PYRO_ATK_PERCENT)}%' in a1_desc
        and f'{int(A1_CRYO_CRIT_RATE)}%' in a1_desc
        and f'{A1_ELECTRO_ENERGY:g}点' in a1_desc
        and f'{A1_ELECTRO_ICD:g}秒' in a1_desc
        and f'{A1_MAX_ELEMENTS}种' in a1_desc,
        'passive1 description changed',
    )

    a4_desc = talents['passive2']['description']
    _require(
        f'{int(A4_BASE_PROB * 100)}%' in a4_desc
        and f'{A4_ARROW_COUNT}枚' in a4_desc
        and f'{int(A4_ARROW_MULTIPLIER)}%' in a4_desc
        and f'{int(A4_PROB_STEP * 100)}%' in a4_desc
        and f'{A4_ICD:g}秒' in a4_desc,
        'passive2 description changed',
    )

    _require(
        f'{int(C1_ATK_SPD)}%' in constellations['c1']['description']
        and f'{int(C1_A4_ARROW_BONUS)}%' in constellations['c1']['description'],
        'c1 description changed',
    )
    _require(
        f'{int(C2_BURST_DMG_PER_POINT)}%' in constellations['c2']['description']
        and f'{int(C2_BURST_DMG_MAX)}%' in constellations['c2']['description'],
        'c2 description changed',
    )
    _require('狂言·式乐五番' in constellations['c3']['description'] and '3级' in constellations['c3']['description'],
             'c3 description changed')
    _require(f'{C4_MAX_ELEMENTS}种' in constellations['c4']['description'], 'c4 description changed')
    _require('羽画·风姿华歌' in constellations['c5']['description'] and '3级' in constellations['c5']['description'],
             'c5 description changed')
    _require(
        f'{int(C6_EXTRA_RATIO * 100)}%' in constellations['c6']['description']
        and f'{C6_POINT_THRESHOLD}点' in constellations['c6']['description']
        and f'{C6_POINT_RESTORE}点' in constellations['c6']['description']
        and f'{C6_ICD:g}秒' in constellations['c6']['description']
        and f'{C6_MAX_PROCS}次' in constellations['c6']['description'],
        'c6 description changed',
    )
