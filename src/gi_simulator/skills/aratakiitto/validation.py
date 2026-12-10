"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (
    A1_MAX_STACKS,
    A1_STEP_SPEED,
    A4_DEF_RATIO,
    BURST_ATTACK_SPEED,
    BURST_COOLDOWN,
    BURST_DURATION,
    BURST_RES_REDUCTION,
    C1_DELAY,
    C1_INITIAL_STACKS,
    C1_INTERVAL,
    C2_CD_PER_GEO,
    C2_ENERGY_PER_GEO,
    C2_MAX_GEO,
    C4_ATK_BONUS,
    C4_DEF_BONUS,
    C4_DURATION,
    C6_CRIT_DAMAGE,
    C6_PRESERVE_CHANCE,
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    MAX_STACKS,
    SKILL_COOLDOWN,
    STACKS_DURATION,
    TALENT_NAMES,
    TERMS,
    USHI_DURATION,
    USHI_HIT_ICD,
)


def _assert(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f'Arataki Itto data validation failed: {message}')


def _constant(values: list[float], label: str, expected: float) -> None:
    _assert(len(values) == 15 and all(abs(v - expected) < 1e-6 for v in values),
            f'{label}: expected constant {expected}, got {values[:3]}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    stats = read_json('stats/talents.json', directory)['aratakiitto']
    validate_skill_arrays({
        f'{c}.{k}': v for c in ('combat1', 'combat2', 'combat3')
        for k, v in stats[c].items()
    })
    validate_character_names(
        'aratakiitto', directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    talents = read_json('ChineseSimplified/talents/aratakiitto.json', directory)
    cons = read_json('ChineseSimplified/constellations/aratakiitto.json', directory)

    _constant(stats['combat1']['param12'], 'stacks duration', STACKS_DURATION)
    _constant(stats['combat2']['param3'], 'ushi duration', USHI_DURATION)
    _constant(stats['combat2']['param4'], 'ushi hit icd', USHI_HIT_ICD)
    _constant(stats['combat2']['param5'], 'skill cooldown', SKILL_COOLDOWN)
    _constant(stats['combat3']['param1'], 'burst attack speed', BURST_ATTACK_SPEED)
    _constant(stats['combat3']['param3'], 'burst res reduction', BURST_RES_REDUCTION / 100)
    _constant(stats['combat3']['param4'], 'burst duration', BURST_DURATION)
    _constant(stats['combat3']['param5'], 'burst cooldown', BURST_COOLDOWN)
    _constant(stats['combat3']['param6'], 'burst energy', ENERGY_MAX)

    def_conv = stats['combat3']['param2']
    _assert(len(def_conv) == 15 and all(a < b for a, b in zip(def_conv, def_conv[1:])),
            'burst def-to-atk conversion must strictly increase with talent level')

    c1_desc = talents['combat1']['description']
    _assert(f'最多拥有{MAX_STACKS}层' in c1_desc, 'combat1 max stacks changed')
    _assert('第二段与第四段' in c1_desc and '1层与2层' in c1_desc, 'combat1 normal stack gain changed')
    p1_desc = talents['passive1']['description']
    _assert(f'{int(A1_STEP_SPEED * 100)}%' in p1_desc and f'{int(A1_STEP_SPEED * A1_MAX_STACKS * 100)}%' in p1_desc,
            'passive1 attack speed values changed')
    p2_desc = talents['passive2']['description']
    _assert(f'{int(A4_DEF_RATIO * 100)}%' in p2_desc, 'passive2 defense ratio changed')

    _assert(f'{C1_INITIAL_STACKS}层' in cons['c1']['description']
            and f'{int(C1_DELAY)}秒后' in cons['c1']['description']
            and f'{C1_INTERVAL:g}秒' in cons['c1']['description'],
            'c1 description changed')
    _assert(f'{C2_CD_PER_GEO:g}秒' in cons['c2']['description']
            and f'{int(C2_ENERGY_PER_GEO)}点' in cons['c2']['description']
            and f'{C2_CD_PER_GEO * C2_MAX_GEO:g}秒' in cons['c2']['description']
            and f'{int(C2_ENERGY_PER_GEO * C2_MAX_GEO)}点' in cons['c2']['description'],
            'c2 description changed')
    _assert(f'{int(C4_DEF_BONUS)}%' in cons['c4']['description']
            and f'{int(C4_ATK_BONUS)}%' in cons['c4']['description']
            and f'{int(C4_DURATION)}秒' in cons['c4']['description'],
            'c4 description changed')
    _assert(f'{int(C6_CRIT_DAMAGE)}%' in cons['c6']['description']
            and f'{int(C6_PRESERVE_CHANCE * 100)}%' in cons['c6']['description'],
            'c6 description changed')
