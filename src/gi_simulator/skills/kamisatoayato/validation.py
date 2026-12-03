"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (
    A1_INITIAL_STACKS,
    A4_ENERGY_GAIN,
    A4_ENERGY_THRESHOLD,
    A4_INTERVAL,
    BURST_COOLDOWN,
    BURST_DURATION,
    C1_DAMAGE_BONUS,
    C1_HP_THRESHOLD,
    C2_HP_BONUS,
    C2_MAX_STACKS,
    C2_MIN_STACKS,
    C4_ATTACK_SPEED,
    C4_DURATION,
    C6_ATK_RATIO,
    C6_EXTRA_STRIKES,
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    ILLUSION_DURATION,
    NAMISEN_BASE_MAX,
    NAMISEN_STACK_ICD,
    SKILL_COOLDOWN,
    SKILL_DURATION,
    TALENT_NAMES,
    TERMS,
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f'Kamisato Ayato upstream validation failed: {message}')


def _constant(values: list[float], label: str, expected: float) -> None:
    _require(len(values) == 15 and all(abs(v - expected) < 1e-6 for v in values),
             f'{label}: expected constant {expected}, got {values[:3]}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    stats = read_json('stats/talents.json', directory)['kamisatoayato']
    validate_skill_arrays({
        f'{c}.{k}': v for c in ('combat1', 'combat2', 'combat3')
        for k, v in stats[c].items()
    })
    validate_character_names(
        'kamisatoayato', directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    talents = read_json('ChineseSimplified/talents/kamisatoayato.json', directory)
    cons = read_json('ChineseSimplified/constellations/kamisatoayato.json', directory)

    _constant(stats['combat2']['param4'], 'skill duration', SKILL_DURATION)
    _constant(stats['combat2']['param7'], 'illusion duration', ILLUSION_DURATION)
    _constant(stats['combat2']['param8'], 'skill cooldown', SKILL_COOLDOWN)
    _constant(stats['combat3']['param3'], 'burst duration', BURST_DURATION)
    _constant(stats['combat3']['param4'], 'burst cooldown', BURST_COOLDOWN)
    _constant(stats['combat3']['param5'], 'burst energy', ENERGY_MAX)

    namisen = stats['combat2']['param5']
    _require(len(namisen) == 15 and all(a < b for a, b in zip(namisen, namisen[1:])),
             'combat2.param5 (namisen_hp_ratio) must strictly increase with talent level')
    burst_bonus = stats['combat3']['param2']
    _require(len(burst_bonus) == 15 and 0.10 < burst_bonus[0] < burst_bonus[9] <= 0.25,
             'combat3.param2 (burst_normal_bonus) out of expected range')

    _require('*2' in talents['combat1']['attributes']['labels'][3], 'combat1 N4 2-hit label changed')
    c2_desc = talents['combat2']['description']
    _require(f'至多叠加{NAMISEN_BASE_MAX}层' in c2_desc and f'每{NAMISEN_STACK_ICD:g}秒' in c2_desc
             and '退场时解除' in c2_desc and '无法施放重击与下落攻击' in c2_desc,
             'combat2 description changed')
    _require('普通攻击伤害' in talents['combat3']['description'], 'combat3 description changed')
    _require(f'{A1_INITIAL_STACKS}层浪闪' in talents['passive1']['description']
             and '叠加上限层数' in talents['passive1']['description'],
             'passive1 description changed')
    _require(f'低于{int(A4_ENERGY_THRESHOLD)}点' in talents['passive2']['description']
             and f'每{int(A4_INTERVAL)}秒' in talents['passive2']['description']
             and f'{int(A4_ENERGY_GAIN)}点元素能量' in talents['passive2']['description'],
             'passive2 description changed')

    _require(f'{C1_HP_THRESHOLD}%' in cons['c1']['description']
             and f'{int(C1_DAMAGE_BONUS)}%' in cons['c1']['description'],
             'c1 description changed')
    _require(f'{C2_MAX_STACKS}层' in cons['c2']['description']
             and f'{C2_MIN_STACKS}层' in cons['c2']['description']
             and f'{int(C2_HP_BONUS)}%' in cons['c2']['description'],
             'c2 description changed')
    _require('神里流·镜花' in cons['c3']['description'] and '3级' in cons['c3']['description'],
             'c3 description changed')
    _require(f'{int(C4_ATTACK_SPEED)}%' in cons['c4']['description']
             and f'{int(C4_DURATION)}秒' in cons['c4']['description'],
             'c4 description changed')
    _require('神里流·水囿' in cons['c5']['description'] and '3级' in cons['c5']['description'],
             'c5 description changed')
    _require(f'{C6_EXTRA_STRIKES}次额外' in cons['c6']['description']
             and f'{int(C6_ATK_RATIO)}%' in cons['c6']['description']
             and '不会受到浪闪的增益' in cons['c6']['description'],
             'c6 description changed')
