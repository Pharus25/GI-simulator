"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (
    DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX,
    A1_SHRED, A1_GLEAM_SHRED, A4_MASTERY_RATIO, LUNAR_BASE_PER_100, LUNAR_BASE_MAX,
    C1_STACKS, C1_DURATION, C1_MAX_STACKS, C1_DEFENSE_RATIO, C1_MEGATON_MAX_STACKS,
    C1_MEGATON_DEFENSE_RATIO, C2_DURATION, C2_CRIT_DAMAGE, C2_MEGATON_CRIT_DAMAGE,
    C4_DURATION, C4_DEFENSE_PERCENT, C6_BONUS_MULT, C6_GLEAM_ELEVATION,
)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'linnea {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'linnea {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'linnea {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['linnea']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({
        **{f'combat2.{k}': v for k, v in skill.items()},
        **{f'combat3.{k}': v for k, v in burst.items()},
    })
    for name, data, expected in (
        ('lumi duration', skill['param4'], 25),
        ('skill cooldown', skill['param5'], 18),
        ('burst heal duration', burst['param5'], 12),
        ('burst cooldown', burst['param6'], 15),
        ('burst energy', burst['param7'], ENERGY_MAX),
    ):
        _constant(data, name, expected)
    validate_character_names('linnea', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/linnea.json', directory)
    _mentions(talents, 'combat2', ('超厉害形态', '普通厉害形态', '究极厉害形态', '视为月结晶反应伤害'))
    _mentions(talents, 'combat3', ('超厉害形态', '所有角色恢复生命值', '当前场上角色恢复生命值', '重置露米的持续时间'))
    _mentions(talents, 'passive1', (f'降低{A1_SHRED}%', '月兆·满辉', f'进一步降低{A1_GLEAM_SHRED}%'))
    _mentions(talents, 'passive2', (f'{A4_MASTERY_RATIO}%', '月兆角色'))
    _mentions(talents, 'passive3', ('转为触发月结晶反应', f'{LUNAR_BASE_PER_100:g}%', f'{LUNAR_BASE_MAX}%', '月兆将会上升一级'))
    cons = read_json('ChineseSimplified/constellations/linnea.json', directory)
    _mentions(cons, 'c1', (f'{C1_STACKS}层', f'{C1_DURATION}秒', f'{C1_MAX_STACKS}层', f'{C1_DEFENSE_RATIO}%',
                           f'{C1_MEGATON_MAX_STACKS}层', f'{C1_MEGATON_DEFENSE_RATIO}%'))
    _mentions(cons, 'c2', (f'{C2_DURATION}秒内', f'{C2_CRIT_DAMAGE}%', f'{C2_MEGATON_CRIT_DAMAGE}%', '月兆·满辉'))
    _mentions(cons, 'c4', (f'{C4_DURATION}秒内', f'{C4_DEFENSE_PERCENT}%'))
    _mentions(cons, 'c6', ('2倍', f'{int(C6_BONUS_MULT * 100)}%', f'{C6_GLEAM_ELEVATION}%'))
