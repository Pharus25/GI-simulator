"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, FIELD_THRESHOLD,
                         A1_COOLDOWN_REDUCTION, A4_COOLDOWN_REDUCTION, C1_EXTRA_RATIO, C2_THRESHOLD,
                         C2_ENERGY_RECHARGE, C4_FOLLOWUP_RATIO, C6_PYRO_BONUS)

KEY = 'bennett'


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
    # 点按、一段蓄力与二段蓄力冷却（帧数据 300 / 450 / 600 帧）、领域持续时间与冷却、能量在各等级一致。
    _constant(skill['param7'], 'press cooldown', 5)
    _constant(skill['param8'], 'hold cooldown', 7.5)
    _constant(skill['param9'], 'hold level 2 cooldown', 10)
    followup = DEFINITION.components['skill_hold_c4_followup']
    if followup.ratio * 100 != C4_FOLLOWUP_RATIO or not followup.name.startswith(TALENT_NAMES['combat2']):
        raise ValueError(f'{KEY} C4 follow-up component differs from C4_FOLLOWUP_RATIO or the skill name')
    _constant(burst['param5'], 'burst duration', 12)
    _constant(burst['param6'], 'burst cooldown')
    _constant(burst['param7'], 'burst energy', ENERGY_MAX)
    validate_character_names(KEY, directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json(f'ChineseSimplified/talents/{KEY}.json', directory)
    _mentions(talents, 'combat3', (f'{FIELD_THRESHOLD}%', '基础攻击力'))
    _mentions(talents, 'passive1', (f'{A1_COOLDOWN_REDUCTION}%',))
    _mentions(talents, 'passive2', (f'{A4_COOLDOWN_REDUCTION}%', '二段蓄力不会将班尼特自身击飞'))
    constellations = read_json(f'ChineseSimplified/constellations/{KEY}.json', directory)
    _mentions(constellations, 'c1', ('不再有生命值限制', f'{C1_EXTRA_RATIO}%'))
    _mentions(constellations, 'c2', (f'{C2_THRESHOLD}%', f'{C2_ENERGY_RECHARGE}%'))
    _mentions(constellations, 'c4', ('一段蓄力', '第二段攻击', f'{C4_FOLLOWUP_RATIO}%'))
    _mentions(constellations, 'c6', (f'{C6_PYRO_BONUS}%', '单手剑、双手剑、长柄武器'))
