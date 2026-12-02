"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, SKILL_CASTS, SKILL_COOLDOWN,
                         BURST_COOLDOWN, INFUSION_SECONDS, A4_EXTRA_SECONDS, A4_PYRO_BONUS, C1_HP_THRESHOLD,
                         C1_DAMAGE_BONUS, C2_ATTACK, C2_ATTACK_SPEED, C2_DURATION, C2_MAX_STACKS, C2_INTERVAL, C4_DELAY,
                         C4_DAMAGE_BONUS, C4_DURATION, C6_DURATION, C6_HITS, C6_ATTACK_SPEED, C6_DAMAGE_BONUS)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'diluc {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'diluc {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'diluc {part} no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['diluc']
    validate_skill_arrays({f'{c}.{k}': v for c in ('combat1', 'combat2', 'combat3') for k, v in values[c].items()})
    _constant(values['combat2']['param4'], 'skill cooldown', SKILL_COOLDOWN)
    _constant(values['combat3']['param4'], 'burst cooldown', BURST_COOLDOWN)
    _constant(values['combat3']['param5'], 'infusion duration', INFUSION_SECONDS)
    _constant(values['combat3']['param6'], 'burst energy', ENERGY_MAX)
    validate_character_names('diluc', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/diluc.json', directory)
    _mentions(talents, 'combat2', (f'连续施放{SKILL_CASTS}次',))
    _mentions(talents, 'combat3', ('火元素附魔', '爆裂'))
    _mentions(talents, 'passive2', (f'延长{A4_EXTRA_SECONDS}秒', f'{A4_PYRO_BONUS}%火元素伤害加成'))
    cons = read_json('ChineseSimplified/constellations/diluc.json', directory)
    _mentions(cons, 'c1', (f'生命值高于{C1_HP_THRESHOLD}%', f'{C1_DAMAGE_BONUS}%'))
    _mentions(cons, 'c2', (f'攻击力提高{C2_ATTACK}%', f'攻击速度提高{C2_ATTACK_SPEED}%', f'持续{C2_DURATION}秒',
                           f'至多叠加{C2_MAX_STACKS}次', f'每{C2_INTERVAL:g}秒'))
    _mentions(cons, 'c4', (f'{C4_DELAY}秒后', f'{C4_DAMAGE_BONUS}%', f'持续{C4_DURATION}秒'))
    _mentions(cons, 'c6', (f'{C6_DURATION}秒内的{C6_HITS}次普通攻击', f'速度提升{C6_ATTACK_SPEED}%',
                           f'伤害提高{C6_DAMAGE_BONUS}%', '不再重置普通攻击连击段数'))
