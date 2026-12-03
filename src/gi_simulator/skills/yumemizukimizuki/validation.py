"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (
    A1_EXTENSION,
    A1_MAX_EXTENSIONS,
    A4_DURATION,
    A4_MASTERY,
    BURST_COOLDOWN,
    BURST_DURATION,
    C1_DURATION,
    C1_INTERVAL,
    C1_STELLAR_RATIO,
    C1_SWIRL_RATIO,
    C2_BONUS_PER_MASTERY,
    C4_ENERGY,
    C4_TIMES,
    C6_CRIT_DAMAGE,
    C6_CRIT_RATE,
    C6_STELLAR_CRIT_DAMAGE,
    C6_STELLAR_CRIT_RATE,
    CONSTELLATION_NAMES,
    DEFINITION,
    DREAMDRIFTER_DURATION,
    ENERGY_MAX,
    SKILL_COOLDOWN,
    SNACK_HP_THRESHOLD,
    SNACK_SELF_HEAL_BONUS,
    TALENT_NAMES,
    TERMS,
)

KEY = 'yumemizukimizuki'


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f'Yumemizuki Mizuki upstream validation failed: {message}')


def _constant(values, label: str, expected: float) -> None:
    _require(len(values) == 15 and all(abs(v - expected) < 1e-6 for v in values),
             f'{label}: expected constant {expected}, got {values[:3]}')


def _mentions(record, part: str, phrases) -> None:
    missing = [p for p in phrases if p not in record[part]['description']]
    _require(not missing, f'{part} description changed (missing {missing})')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    stats = read_json('stats/talents.json', directory)[KEY]
    validate_skill_arrays({f'{c}.{k}': v for c in ('combat1', 'combat2', 'combat3') for k, v in stats[c].items()})
    validate_character_names(KEY, directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json(f'ChineseSimplified/talents/{KEY}.json', directory)
    cons = read_json(f'ChineseSimplified/constellations/{KEY}.json', directory)

    _constant(stats['combat2']['param3'], 'skill cooldown', SKILL_COOLDOWN)
    _constant(stats['combat2']['param5'], 'dreamdrifter duration', DREAMDRIFTER_DURATION)
    _constant(stats['combat3']['param4'], 'burst cooldown', BURST_COOLDOWN)
    _constant(stats['combat3']['param5'], 'burst energy', ENERGY_MAX)
    _constant(stats['combat3']['param6'], 'burst duration', BURST_DURATION)
    swirl, stellar = stats['combat2']['param2'], stats['combat2']['param6']
    _require(all(a < b for a, b in zip(swirl, swirl[1:])), 'combat2.param2 (swirl bonus) must increase with level')
    _require(all(abs(s - 10 * t) < 1e-9 for s, t in zip(swirl, stellar)),
             'combat2.param6 (stellar swirl bonus) is no longer a tenth of the swirl bonus')
    labels = talents['combat2']['attributes']['labels']
    _require(any(label.startswith('每100点精通提升扩散伤害百分比|{param2') for label in labels)
             and any(label.startswith('每100点精通提升星扩散伤害百分比|{param6') for label in labels),
             'combat2 swirl bonus labels changed')
    _require('{param3:F1P}元素精通+{param7:I}' in ''.join(talents['combat3']['attributes']['labels']),
             'combat3 snack healing label changed')

    _mentions(talents, 'combat2', ('退场时，或是再次施放技能时', '扩散反应与星扩散反应'))
    _mentions(talents, 'combat3', (f'高于{SNACK_HP_THRESHOLD}%', f'治疗量还会提升{SNACK_SELF_HEAL_BONUS}%',
                                   '一段时间后仍未被拾取'))
    _mentions(talents, 'passive1', (f'延长{A1_EXTENSION:g}秒', '每0.3秒至多触发1次', f'至多触发{A1_MAX_EXTENSIONS}次',
                                    '星扩散'))
    _mentions(talents, 'passive2', ('其他角色', '火元素', '水元素', '冰元素', '雷元素', f'提升{A4_MASTERY}点',
                                    f'持续{A4_DURATION:g}秒'))
    _mentions(cons, 'c1', (f'每{C1_INTERVAL:g}秒', f'持续{C1_DURATION:g}秒', '风元素伤害',
                           f'{C1_SWIRL_RATIO}%/{C1_STELLAR_RATIO}%'))
    _mentions(cons, 'c2', ('进入梦浮状态时', f'{C2_BONUS_PER_MASTERY:g}%', '其他角色', '效果持续至梦浮状态结束'))
    _mentions(cons, 'c3', ('秋沙歌枕巡礼', '3级'))
    _mentions(cons, 'c4', ('同时造成伤害与治疗', f'{C4_ENERGY:g}点元素能量', f'{C4_TIMES}次'))
    _mentions(cons, 'c5', ('安乐秘汤疗法', '3级'))
    _mentions(cons, 'c6', (f'暴击率固定为{C6_CRIT_RATE}%', f'暴击伤害固定为{C6_CRIT_DAMAGE}%',
                           f'暴击率提升{C6_STELLAR_CRIT_RATE}%', f'暴击伤害提升{C6_STELLAR_CRIT_DAMAGE}%'))
