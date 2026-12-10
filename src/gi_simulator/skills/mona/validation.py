"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, SKILL_COOLDOWN,
                         BURST_COOLDOWN, BUBBLE_DURATION, A1_DELAY_SECONDS, C1_REACTION_BONUS, C1_DURATION,
                         C2_ICD, C4_CRIT_RATE, C6_BONUS_PER_STACK, C6_MAX_STACKS, C6_DURATION)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'mona {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'mona {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'mona {part} no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['mona']
    # combat3.param3 在上游数据中为负值（-param10），其余天赋参数均非负。
    validate_skill_arrays({f'{c}.{k}': v for c in ('combat1', 'combat2', 'combat3')
                           for k, v in values[c].items() if not (c == 'combat3' and k == 'param3')})
    _constant(values['combat2']['param5'], 'skill cooldown', SKILL_COOLDOWN)
    _constant(values['combat3']['param1'], 'bubble duration', BUBBLE_DURATION)
    _constant(values['combat3']['param5'], 'burst cooldown', BURST_COOLDOWN)
    _constant(values['combat3']['param6'], 'burst energy', ENERGY_MAX)
    validate_character_names('mona', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/mona.json', directory)
    _mentions(talents, 'combat2', ('虚影', '水元素伤害'))
    _mentions(talents, 'combat3', ('泡影', '星异'))
    _mentions(talents, 'passive1', (f'{A1_DELAY_SECONDS}秒后', '50%'))
    _mentions(talents, 'passive2', ('水元素伤害加成', '元素充能效率的20%'))
    cons = read_json('ChineseSimplified/constellations/mona.json', directory)
    _mentions(cons, 'c1', (f'{C1_DURATION}秒内', f'提升{C1_REACTION_BONUS}%', '蒸发', '感电', '月感电', '水元素扩散',
                           '月结晶'))
    _mentions(cons, 'c2', ('20%的几率', f'每{C2_ICD}秒'))
    _mentions(cons, 'c4', ('星异', f'暴击率提升{C4_CRIT_RATE}%'))
    _mentions(cons, 'c6', (f'增加{C6_BONUS_PER_STACK}%', f'{C6_BONUS_PER_STACK * C6_MAX_STACKS}%',
                           f'持续{C6_DURATION}秒'))
