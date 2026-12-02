"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS,
                         HERALD_DURATION, SKILL_COOLDOWN, TALISMAN_DURATION, BURST_COOLDOWN, ENERGY_MAX,
                         A1_INCOMING_HEALING, A1_DURATION, A4_CHANCE, A4_DURATION, A4_COOLDOWN,
                         C1_ENERGY, C2_BONUS, COORDINATED_INTERVAL, REVELATION_SKILL_COOLDOWN)


def _constant(values, name, expected):
    if len(set(values)) != 1:
        raise ValueError(f'qiqi {name} now varies by talent level; review mechanics')
    if values[0] != expected:
        raise ValueError(f'qiqi {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'qiqi {part} no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['qiqi']
    validate_skill_arrays({f'{c}.{k}': v for c in ('combat1', 'combat2', 'combat3') for k, v in values[c].items()})
    _constant(values['combat2']['param6'], 'skill duration', HERALD_DURATION)
    _constant(values['combat2']['param7'], 'skill cooldown', SKILL_COOLDOWN)
    # 启示版数值表列（本地中文描述仍为原版技能）：协同攻击间隔与缩短后的战技冷却。
    _constant(values['combat2']['param10'], 'coordinated attack interval', COORDINATED_INTERVAL)
    _constant(values['combat2']['param11'], 'revelation skill cooldown', REVELATION_SKILL_COOLDOWN)
    _constant(values['combat3']['param4'], 'burst duration', TALISMAN_DURATION)
    _constant(values['combat3']['param5'], 'burst cooldown', BURST_COOLDOWN)
    _constant(values['combat3']['param6'], 'burst energy', ENERGY_MAX)
    validate_character_names('qiqi', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/qiqi.json', directory)
    _mentions(talents, 'combat2', ('寒病鬼差', '恢复生命值', '冰元素伤害'))
    _mentions(talents, 'combat3', ('度厄真符', '冰元素伤害', '恢复生命值'))
    _mentions(talents, 'passive1', (f'{A1_INCOMING_HEALING}%', f'{A1_DURATION}秒'))
    _mentions(talents, 'passive2', (f'{int(A4_CHANCE * 100)}%', f'{A4_DURATION}秒', f'{A4_COOLDOWN}秒'))
    cons = read_json('ChineseSimplified/constellations/qiqi.json', directory)
    _mentions(cons, 'c1', ('寒病鬼差', '度厄真符', f'{C1_ENERGY}点元素能量'))
    _mentions(cons, 'c2', ('冰元素', f'{C2_BONUS}%'))
    _mentions(cons, 'c4', ('度厄真符', '20%'))
    _mentions(cons, 'c6', ('50%', '15分钟'))
