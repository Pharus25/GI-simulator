"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (
    A1_OVERLOAD_BEACON_WINDOW, A1_STEADY_EM_PER_BEACON, A4_BEACON_DURATION,
    A4_CRIT_DURATION, A4_CRIT_MAX_STACKS, A4_CRIT_RATE, C1_BEACON_MAX, C1_CRIT_DAMAGE,
    C1_ENERGY_ICD, C1_ENERGY_RESTORE, C2_OVERLOAD_EM, C2_SHRED, C2_STEADY_EM,
    C4_CONSUMED_THRESHOLD, C6_ELEVATION, CONSTELLATION_NAMES, CORE_DURATION, DEFINITION,
    ENERGY_MAX, RECAST_INTERVAL, RECAST_WINDOW, STELLAR_BASE_MAX, STELLAR_BASE_PER_EM,
    STELLAR_BEACON_INTERVAL, STELLAR_BEACON_WINDOW, TALENT_NAMES, TERMS,
)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'mitya {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'mitya {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'mitya {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['mitya']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({
        **{f'combat2.{k}': v for k, v in skill.items()},
        **{f'combat3.{k}': v for k, v in burst.items()},
    })
    for name, data, expected in (
        ('core duration', skill['param6'], CORE_DURATION),
        ('skill cooldown', skill['param7'], 18),
        ('burst beacons', burst['param3'], 3),
        ('burst cooldown', burst['param4'], 15),
        ('burst energy', burst['param5'], ENERGY_MAX),
    ):
        _constant(data, name, expected)
    validate_character_names(
        'mitya', directory,
        talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS,
    )
    talents = read_json('ChineseSimplified/talents/mitya.json', directory)
    _mentions(talents, 'combat1', ('侦测炉心·过载', '递变聚爆', '视为星超导反应伤害'))
    _mentions(talents, 'combat2', (f'{RECAST_WINDOW}秒内', f'{RECAST_INTERVAL}秒'))
    _mentions(talents, 'combat3', ('3枚**递变信标**',))
    _mentions(talents, 'passive1', (f'{A1_STEADY_EM_PER_BEACON}点', f'{A1_OVERLOAD_BEACON_WINDOW}秒内'))
    _mentions(talents, 'passive2', (f'{A4_BEACON_DURATION}秒', f'{A4_CRIT_DURATION}秒内', f'{A4_CRIT_RATE}%', f'{A4_CRIT_MAX_STACKS}层'))
    _mentions(talents, 'passive3', ('转为触发星超导反应', f'{STELLAR_BEACON_WINDOW}秒内', f'{STELLAR_BEACON_INTERVAL}秒', f'{STELLAR_BASE_PER_EM}%', f'{STELLAR_BASE_MAX}%'))
    cons = read_json('ChineseSimplified/constellations/mitya.json', directory)
    _mentions(cons, 'c1', (f'{C1_BEACON_MAX}枚', f'{C1_CRIT_DAMAGE}%', f'{C1_ENERGY_RESTORE}点元素能量', f'{C1_ENERGY_ICD}秒'))
    _mentions(cons, 'c2', (f'{C2_SHRED}%', f'{C2_STEADY_EM}点', f'{C2_OVERLOAD_EM}点'))
    _mentions(cons, 'c4', (f'每消耗{C4_CONSUMED_THRESHOLD}枚', '300%', '视为星超导反应伤害'))
    _mentions(cons, 'c6', ('115%', '34%', f'{C6_ELEVATION}%'))
