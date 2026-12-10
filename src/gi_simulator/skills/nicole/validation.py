"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, A1_OBSERVE_SECONDS,
                         THEOSIS_ATTACK, A4_SELF_DURATION, PROJECTION_INTERVAL, C1_RATIO, C1_INTERVAL, C2_ATTACK,
                         C2_SHRED, C4_DURATION, C4_INTERVAL, C4_ATTACK_RATIO, C4_STACKS, C6_DEFENSE_IGNORE)
from .models import MAX_PROJECTIONS

KEY = 'nicole'


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'{KEY} {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'{KEY} {name} changed upstream: {values[0]!r} (expected {expected!r})')
    return values[0]


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'{KEY} {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)[KEY]
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    # 护盾与虚己之赐持续 20 秒、冷却 16 秒（帧数据 960 帧）；默观颂祷 20 秒、至多 4 次、冷却 15 秒、能量 60。
    _constant(skill['param4'], 'shield duration', 20)
    _constant(skill['param7'], 'kenosis duration', 20)
    _constant(skill['param8'], 'skill cooldown', 16)
    c1 = DEFINITION.components['c1_projection']
    if c1.fixed_multiplier != C1_RATIO:
        raise ValueError(f'{KEY} C1 projection component differs from C1_RATIO')
    _constant(burst['param3'], 'projection count', MAX_PROJECTIONS)
    _constant(burst['param4'], 'contemplation duration', 20)
    _constant(burst['param5'], 'burst cooldown', 15)
    _constant(burst['param6'], 'burst energy', ENERGY_MAX)
    validate_character_names(KEY, directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json(f'ChineseSimplified/talents/{KEY}.json', directory)
    _mentions(talents, 'combat2', ('队伍中附近的所有角色', '提升这些角色的攻击力'))
    _mentions(talents, 'combat3', ('当前场上角色', '视为由该角色造成', f'每{PROJECTION_INTERVAL}秒至多触发一次'))
    _mentions(talents, 'passive1', (f'{A1_OBSERVE_SECONDS}秒', f'{THEOSIS_ATTACK}点攻击力', '魔导角色', '退场时还原'))
    _mentions(talents, 'passive2', ('元素伤害命中敌人', f'持续{A4_SELF_DURATION}秒'))
    constellations = read_json(f'ChineseSimplified/constellations/{KEY}.json', directory)
    _mentions(constellations, 'c1', (f'{C1_RATIO}%', f'每{C1_INTERVAL}秒至多触发一次'))
    _mentions(constellations, 'c2', (f'{C2_ATTACK}点攻击力', '不计入该效果的攻击力加成上限', f'{C2_SHRED}%',
                                     '不能叠加'))
    _mentions(constellations, 'c4', (f'持续{C4_DURATION}秒', f'每{C4_INTERVAL}秒', f'{C4_ATTACK_RATIO}%',
                                     f'{C4_STACKS}次', '普通攻击、重击、下落攻击、元素战技与元素爆发'))
    _mentions(constellations, 'c6', ('一同升变', '不再会还原', f'{C6_DEFENSE_IGNORE}%'))
