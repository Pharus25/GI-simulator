"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names
from .definition import (
    A1_BOLT_MULTIPLIER,
    A1_MORTUARY_BONUS,
    A4_BOLT_EM_RATIO,
    A4_NORMAL_EM_RATIO,
    BURST_COOLDOWN,
    BURST_DURATION,
    BURST_EM_BONUS,
    C1_ATK_SPD,
    C1_DURATION,
    C2_DURATION,
    C2_ELECTRO_PER_STACK,
    C2_ICD,
    C2_MAX_STACKS,
    C4_ENERGY,
    C4_MAX_PROCS,
    C6_DURATION,
    C6_ICD,
    C6_MAX_STACKS,
    C6_STACKS_GAINED,
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    MORTUARY_COOLDOWN,
    PACTSWORN_EXTENSION,
    SKILL_COOLDOWN,
    TALENT_NAMES,
    TERMS,
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f'Cyno upstream validation failed: {message}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'cyno', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS,
    )
    talents = read_json('ChineseSimplified/talents/cyno.json', directory)
    constellations = read_json('ChineseSimplified/constellations/cyno.json', directory)

    for level in range(1, 16):
        _require(
            abs(DEFINITION.named_parameter('pactsworn_extension', level, directory=directory) - PACTSWORN_EXTENSION) < 1e-6,
            'combat2.param3 (pactsworn_extension) must be 4s',
        )
        _require(
            abs(DEFINITION.named_parameter('skill_cooldown', level, directory=directory) - SKILL_COOLDOWN) < 1e-6,
            'combat2.param4 (skill_cooldown) must be 7.5s',
        )
        _require(
            abs(DEFINITION.named_parameter('mortuary_cooldown', level, directory=directory) - MORTUARY_COOLDOWN) < 1e-6,
            'combat2.param5 (mortuary_cooldown) must be 3s',
        )
        _require(
            abs(DEFINITION.named_parameter('burst_em_bonus', level, directory=directory) - BURST_EM_BONUS) < 1e-6,
            'combat3.param12 (burst_em_bonus) must be 100',
        )
        _require(
            abs(DEFINITION.named_parameter('burst_duration', level, directory=directory) - BURST_DURATION) < 1e-6,
            'combat3.param13 (burst_duration) must be 10s',
        )
        _require(
            abs(DEFINITION.named_parameter('burst_cooldown', level, directory=directory) - BURST_COOLDOWN) < 1e-6,
            'combat3.param14 (burst_cooldown) must be 20s',
        )
        _require(
            abs(DEFINITION.named_parameter('burst_energy', level, directory=directory) - ENERGY_MAX) < 1e-6,
            'combat3.param15 (burst_energy) must be 80',
        )

    a1_desc = talents['passive1']['description']
    _require(
        f'{int(A1_MORTUARY_BONUS)}%' in a1_desc and f'{int(A1_BOLT_MULTIPLIER)}%' in a1_desc,
        'passive1 description changed',
    )

    a4_desc = talents['passive2']['description']
    _require(
        f'{int(A4_NORMAL_EM_RATIO)}%' in a4_desc and f'{int(A4_BOLT_EM_RATIO)}%' in a4_desc,
        'passive2 description changed',
    )

    _require(
        f'{int(C1_ATK_SPD)}%' in constellations['c1']['description']
        and f'{int(C1_DURATION)}秒' in constellations['c1']['description'],
        'c1 description changed',
    )
    _require(
        f'{int(C2_ELECTRO_PER_STACK)}%' in constellations['c2']['description']
        and f'{int(C2_DURATION)}秒' in constellations['c2']['description']
        and f'{C2_ICD:g}秒' in constellations['c2']['description']
        and f'{C2_MAX_STACKS}层' in constellations['c2']['description'],
        'c2 description changed',
    )
    _require('圣仪·煟煌随狼行' in constellations['c3']['description'] and '3级' in constellations['c3']['description'],
             'c3 description changed')
    _require(
        f'{int(C4_ENERGY)}点' in constellations['c4']['description']
        and f'{C4_MAX_PROCS}次' in constellations['c4']['description'],
        'c4 description changed',
    )
    _require('秘仪·律渊渡魂' in constellations['c5']['description'] and '3级' in constellations['c5']['description'],
             'c5 description changed')
    _require(
        f'{C6_STACKS_GAINED}层' in constellations['c6']['description']
        and f'{int(C6_DURATION)}秒' in constellations['c6']['description']
        and f'{C6_MAX_STACKS}层' in constellations['c6']['description']
        and f'{C6_ICD:g}秒' in constellations['c6']['description'],
        'c6 description changed',
    )
