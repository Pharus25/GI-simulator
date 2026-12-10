"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, MAX_MIRRORS, BURST_MIRRORS,
                         A1_INTERVAL, A4_BONUS_PER_MASTERY, A4_BONUS_MAX, C1_REDUCTION, C1_INTERVAL, C2_MASTERY,
                         C2_DURATION, C2_STACKS, C4_MASTERY, C4_DENDRO_BONUS, C4_DURATION, C6_CRIT_RATE,
                         C6_CRIT_DAMAGE, C6_DURATION)

KEY = 'alhaitham'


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
    # 1～3 枚光幕的单次倍率相同（标签为“×2”“×3”），按每枚一次伤害结算。
    if not (skill['param4'] == skill['param6'] == skill['param8'] and skill['param5'] == skill['param7'] == skill['param9']):
        raise ValueError(f'{KEY} projection multipliers now differ by mirror count; review components')
    for param, name in (('param3', 'projection interval'), ('param10', 'mirror decay'), ('param11', 'skill cooldown')):
        _constant(skill[param], name)
    for consumed, param in enumerate(('param3', 'param4', 'param5', 'param6')):
        _constant(burst[param], f'burst hits with {consumed} mirrors', 4 + 2 * consumed)
    _constant(burst['param7'], 'burst cooldown')
    _constant(burst['param8'], 'burst energy', ENERGY_MAX)
    validate_character_names(KEY, directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json(f'ChineseSimplified/talents/{KEY}.json', directory)
    labels = talents['combat2']['attributes']['labels']
    if not any(label.startswith('3枚光幕攻击伤害|') and label.endswith(')*3') for label in labels):
        raise ValueError(f'{KEY} projection hit counts changed')
    _mentions(talents, 'combat2', ('产生1枚琢光镜', '额外产生1枚', f'至多持有{MAX_MIRRORS}枚', '无法被附魔覆盖的草元素伤害',
                                   '退场时全部消失'))
    _mentions(talents, 'combat3', ('消耗所有的琢光镜', '施放完成2秒后', f'{BURST_MIRRORS}/2/1/0个琢光镜'))
    _mentions(talents, 'passive1', ('重击或下落攻击命中敌人', f'每{A1_INTERVAL}秒至多触发一次'))
    _mentions(talents, 'passive2', (f'提升{A4_BONUS_PER_MASTERY}%', f'提升{A4_BONUS_MAX}%'))
    cons = read_json(f'ChineseSimplified/constellations/{KEY}.json', directory)
    _mentions(cons, 'c1', (f'减少{C1_REDUCTION}秒', f'每{C1_INTERVAL}秒至多触发一次'))
    _mentions(cons, 'c2', (f'提升{C2_MASTERY}点', f'持续{C2_DURATION}秒', f'最多叠加{C2_STACKS}层', '数量达到上限时依然能触发'))
    _mentions(cons, 'c4', (f'提升{C4_MASTERY}点', f'获得{C4_DENDRO_BONUS}%草元素伤害加成', f'持续{C4_DURATION}秒',
                           '将先移除原有的效果'))
    _mentions(cons, 'c6', (f'固定产生{BURST_MIRRORS}枚', f'暴击率提升{C6_CRIT_RATE}%', f'暴击伤害提升{C6_CRIT_DAMAGE}%',
                           f'持续{C6_DURATION}秒', f'剩余持续时间将增加{C6_DURATION}秒'))
