"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, A1_RATIO, A1_CAP, A1_STACKS,
                         A1_DURATION, A4_CRIT_RATE, A4_STACKS, A4_DURATION, C1_INTERVAL, C2_RATIO, C2_CAP,
                         C4_PER_PERCENT, C4_CAP, C6_CRIT_RATE, C6_CRIT_DAMAGE, C6_DURATION, C6_SHADES)

KEY = 'clorinde'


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
    _constant(skill['param3'], 'swift hunt bond', .35)
    _constant(skill['param9'], 'healing to bond', .8)
    _constant(skill['param11'], 'surging blade interval', 10)
    _constant(skill['param12'], 'night vigil duration', 7.5)
    _constant(skill['param13'], 'skill cooldown', 16)
    _constant(burst['param3'], 'burst cooldown', 15)
    _constant(burst['param4'], 'burst energy', ENERGY_MAX)
    validate_character_names(KEY, directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json(f'ChineseSimplified/talents/{KEY}.json', directory)
    labels = talents['combat2']['attributes']['labels']
    if '贯夜伤害|{param4:F1P}/{param5:F1P}/{param7:F1P}*3' not in labels:
        raise ValueError(f'{KEY} Impale the Night hit counts changed')
    if '技能伤害|{param1:F1P}*5' not in talents['combat3']['attributes']['labels']:
        raise ValueError(f'{KEY} burst hit count changed')
    _mentions(talents, 'combat2', ('无法被附魔覆盖的雷元素伤害', '无法进行重击', '上述方式造成的伤害视为普通攻击造成的伤害',
                                   '生命之契大于或等于生命值上限的100%时：进行铳枪射击', '贯夜以外的治疗效果将不会生效',
                                   '「夜巡」状态将在克洛琳德退场时解除'))
    _mentions(talents, 'passive1', ('雷元素相关反应', f'攻击力的{A1_RATIO}%', f'持续{A1_DURATION}秒',
                                    f'至多叠加{A1_STACKS}层，每层独立计时', f'提升{A1_CAP}'))
    _mentions(talents, 'passive2', ('大于或等于生命值上限的100%', f'暴击率提升{A4_CRIT_RATE}%', f'持续{A4_DURATION}秒',
                                    f'至多叠加{A4_STACKS}层，每层独立计时', '比例提升至100%'))
    cons = read_json(f'ChineseSimplified/constellations/{KEY}.json', directory)
    _mentions(cons, 'c1', ('两次协同攻击', '30%攻击力', f'每{C1_INTERVAL}秒至多触发一次', '视为普通攻击伤害'))
    _mentions(cons, 'c2', (f'攻击力的{C2_RATIO}%', f'提升{C2_CAP}'))
    _mentions(cons, 'c4', (f'提升{C4_PER_PERCENT}%', f'至多使残光将终造成的伤害提升{C4_CAP}%'))
    _mentions(cons, 'c6', (f'{C6_DURATION}秒内', f'暴击率提升{C6_CRIT_RATE}%', f'暴击伤害提升{C6_CRIT_DAMAGE}%',
                           '200%攻击力', '克洛琳德进行贯夜·契令时', f'至多唤出{C6_SHADES}次明烛之影'))
