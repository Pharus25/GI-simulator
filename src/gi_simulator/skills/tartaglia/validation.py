"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, FLASH_HITS, FLASH_ICD,
                         SLASH_ICD, A1_EXTENSION, PASSIVE_NORMAL_LEVEL, C1_COOLDOWN_REDUCTION, C4_INTERVAL)

KEY = 'tartaglia'


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'{KEY} {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'{KEY} {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'{KEY} {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)[KEY]
    normal, skill, burst = values['combat1'], values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    _constant(normal['param14'], 'riptide duration', 10)
    _constant(skill['param13'], 'melee stance duration', 30)
    # 冷却按 gcsim 的分段表结算（definition.COOLDOWN_TABLE），这里只确认上游范围与到期冷却未变。
    _constant(skill['param14'], 'minimum skill cooldown', 6)
    _constant(skill['param15'], 'maximum skill cooldown', 36)
    _constant(skill['param16'], 'timeout skill cooldown', 45)
    _constant(burst['param4'], 'ranged burst refund', 20)
    _constant(burst['param5'], 'burst cooldown', 15)
    _constant(burst['param6'], 'burst energy', ENERGY_MAX)
    validate_character_names(KEY, directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json(f'ChineseSimplified/talents/{KEY}.json', directory)
    labels = talents['combat1']['attributes']['labels']
    if f'断流·闪 伤害|{{param9:F1P}}*{FLASH_HITS}' not in labels:
        raise ValueError(f'{KEY} Riptide Flash hit count changed')
    if '六段伤害|{param7:F1P}+{param8:F1P}' not in talents['combat2']['attributes']['labels']:
        raise ValueError(f'{KEY} melee normal attack 6 hit count changed')
    _mentions(talents, 'combat1', ('聚满了激流的箭矢会在命中敌人时造成水元素伤害，并施加断流效果',
                                   '这些效果造成的伤害视为普通攻击伤害', f'断流·闪每{FLASH_ICD}秒至多触发一次'))
    _mentions(talents, 'combat2', ('无法被附魔覆盖的水元素伤害', '断流·斩造成的伤害视为元素战技伤害',
                                   f'每{SLASH_ICD}秒至多触发一次', '30秒后或再次施放时效果将会解除'))
    _mentions(talents, 'combat3', ('并施加断流效果', '返还部分元素能量', '会消耗断流效果并引发水爆',
                                   '断流·爆造成的伤害视为元素爆发伤害'))
    _mentions(talents, 'passive1', (f'断流效果的持续时间延长{A1_EXTENSION}秒',))
    _mentions(talents, 'passive2', ('普通攻击与重击在造成暴击时，会为命中的敌人施加断流效果',))
    _mentions(talents, 'passive3', (f'普通攻击等级提高{PASSIVE_NORMAL_LEVEL}级',))
    cons = read_json(f'ChineseSimplified/constellations/{KEY}.json', directory)
    _mentions(cons, 'c1', (f'冷却时间降低{C1_COOLDOWN_REDUCTION}%',))
    _mentions(cons, 'c4', (f'每{C4_INTERVAL}秒', '则触发断流·斩；否则，触发断流·闪', '不受这两种断流各自的触发间隔限制'))
    _mentions(cons, 'c6', ('在近战状态下施放极恶技·尽灭闪时，清除魔王武装·狂澜的冷却时间', '该效果会在回到远程状态后触发'))
