"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, SKILL_CHARGES, MAX_SAKURA,
                         A4_BONUS_PER_EM, C1_ENERGY, C4_ELECTRO, C4_DURATION, C6_DEFENSE_IGNORE)

KEY = 'yaemiko'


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
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    _constant(skill['param5'], 'sakura duration', 14)
    _constant(skill['param6'], 'skill cooldown', 4)
    _constant(burst['param3'], 'burst cooldown', 22)
    _constant(burst['param4'], 'burst energy', ENERGY_MAX)
    validate_character_names(KEY, directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json(f'ChineseSimplified/talents/{KEY}.json', directory)
    _mentions(talents, 'combat2', (f'拥有{SKILL_CHARGES}次可使用次数', f'最多同时存在{MAX_SAKURA}株杀生樱',
                                   '附近存在其他的杀生樱时，将提升其位阶'))
    _mentions(talents, 'combat3', ('每通过这种方式摧毁一株杀生樱，就能降下一道天狐霆雷',))
    _mentions(talents, 'passive1', ('每摧毁一株杀生樱，就会重置一次野干役咒·杀生樱的冷却时间',))
    _mentions(talents, 'passive2', (f'能使杀生樱造成的伤害提升{A4_BONUS_PER_EM}%',))
    cons = read_json(f'ChineseSimplified/constellations/{KEY}.json', directory)
    _mentions(cons, 'c1', (f'恢复{C1_ENERGY}点元素能量',))
    _mentions(cons, 'c2', ('初始位阶提升至贰阶，位阶上限提升至肆阶',))
    _mentions(cons, 'c4', (f'获得{C4_ELECTRO}%雷元素伤害加成，持续{C4_DURATION}秒',))
    _mentions(cons, 'c6', (f'无视敌人{C6_DEFENSE_IGNORE}%的防御力',))
