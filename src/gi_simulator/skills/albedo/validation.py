"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS,
                         SKILL_DURATION, SKILL_COOLDOWN, BLOSSOM_ICD, BURST_COOLDOWN, ENERGY_MAX,
                         FATAL_BLOSSOM_COUNT, A1_DAMAGE_BONUS, A4_EM, A4_DURATION,
                         C1_ENERGY, C2_DEF_RATIO, C2_DURATION, C2_MAX_STACKS, C4_PLUNGE_BONUS, C6_DAMAGE_BONUS)


def _constant(values, name, expected):
    if len(set(values)) != 1:
        raise ValueError(f'albedo {name} now varies by talent level; review mechanics')
    if values[0] != expected:
        raise ValueError(f'albedo {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'albedo {part} no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['albedo']
    validate_skill_arrays({
        f'{c}.{k}': v for c in ('combat1', 'combat2', 'combat3')
        for k, v in values[c].items()
    })
    _constant(values['combat2']['param3'], 'skill duration', SKILL_DURATION)
    _constant(values['combat2']['param4'], 'skill cooldown', SKILL_COOLDOWN)
    _constant(values['combat3']['param3'], 'burst cooldown', BURST_COOLDOWN)
    _constant(values['combat3']['param4'], 'burst energy', ENERGY_MAX)
    validate_character_names('albedo', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/albedo.json', directory)
    _mentions(talents, 'combat2', ('岩元素范围伤害', '刹那之花', '防御力', f'每{BLOSSOM_ICD}秒'))
    _mentions(talents, 'combat3', ('岩元素范围伤害', f'{FATAL_BLOSSOM_COUNT}朵生灭之花', '不会生成刹那之花'))
    _mentions(talents, 'passive1', ('刹那之花', '50%', f'{A1_DAMAGE_BONUS}%'))
    _mentions(talents, 'passive2', (f'{A4_EM}点', f'{A4_DURATION}秒'))
    cons = read_json('ChineseSimplified/constellations/albedo.json', directory)
    _mentions(cons, 'c1', ('刹那之花', f'{C1_ENERGY}点元素能量'))
    _mentions(cons, 'c2', ('生灭计数', f'{C2_DURATION}秒', f'{int(round(C2_DEF_RATIO * 100))}%', f'至多叠加{C2_MAX_STACKS}次'))
    _mentions(cons, 'c4', ('下落攻击伤害提高', f'{C4_PLUNGE_BONUS}%'))
    _mentions(cons, 'c6', ('结晶反应产生的护盾', '月笼', f'{C6_DAMAGE_BONUS}%'))
