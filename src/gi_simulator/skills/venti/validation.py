"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS,
                         SKILL_TAP_COOLDOWN, SKILL_HOLD_COOLDOWN, BURST_DURATION, BURST_COOLDOWN, ENERGY_MAX,
                         A4_ENERGY, C1_RATIO, C2_SHRED, C2_DURATION, C4_ANEMO_BONUS, C4_DURATION, C6_SHRED)

# 7.2 飓风箭新增倍率列（本地中文描述仍为原版普攻）：combat1.param12。
_UNUSED_PARAMS = {'combat1': ('param12',)}


def _constant(values, name, expected):
    if len(set(values)) != 1:
        raise ValueError(f'venti {name} now varies by talent level; review mechanics')
    if values[0] != expected:
        raise ValueError(f'venti {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'venti {part} no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['venti']
    validate_skill_arrays({
        f'{c}.{k}': v for c in ('combat1', 'combat2', 'combat3')
        for k, v in values[c].items() if k not in _UNUSED_PARAMS.get(c, ())
    })
    _constant(values['combat2']['param2'], 'skill tap cooldown', SKILL_TAP_COOLDOWN)
    _constant(values['combat2']['param4'], 'skill hold cooldown', SKILL_HOLD_COOLDOWN)
    _constant(values['combat3']['param3'], 'burst duration', BURST_DURATION)
    _constant(values['combat3']['param4'], 'burst cooldown', BURST_COOLDOWN)
    _constant(values['combat3']['param5'], 'burst energy', ENERGY_MAX)
    validate_character_names('venti', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/venti.json', directory)
    _mentions(talents, 'combat2', ('风元素范围伤害', '点按', '长按'))
    _mentions(talents, 'combat3', ('暴风之眼', '元素转化', '附加伤害'))
    _mentions(talents, 'passive1', ('上升气流', '20秒'))
    _mentions(talents, 'passive2', (f'{A4_ENERGY}点元素能量', '元素转化'))
    cons = read_json('ChineseSimplified/constellations/venti.json', directory)
    _mentions(cons, 'c1', ('两枚分裂箭', f'{int(round(C1_RATIO * 100))}%'))
    _mentions(cons, 'c2', ('风元素抗性', '物理抗性', f'{C2_SHRED}%', f'{C2_DURATION}秒'))
    _mentions(cons, 'c4', (f'{C4_ANEMO_BONUS}%', '风元素伤害加成', f'{C4_DURATION}秒'))
    _mentions(cons, 'c6', ('风元素抗性', f'{C6_SHRED}%', '元素转化'))
