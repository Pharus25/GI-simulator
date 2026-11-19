"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX,
                         A4_PRESS_DURATION, A4_HOLD_DURATION, A4_DAMAGE_BONUS, A1_CRYO_BONUS)
from .models import MAX_QUILL_STACKS


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'shenhe {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'shenhe {name} changed upstream: {values[0]!r} (expected {expected!r})')
    return values[0]


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['shenhe']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    # 冰翎次数与持续时间、战技冷却、爆发持续时间与能量在各等级一致，实现按常量处理。
    _constant(skill['param4'], 'press quill duration')
    _constant(skill['param5'], 'hold quill duration')
    _constant(skill['param6'], 'press quill stacks')
    _constant(skill['param7'], 'hold quill stacks', MAX_QUILL_STACKS)
    _constant(skill['param8'], 'press cooldown')
    _constant(skill['param9'], 'hold cooldown')
    _constant(burst['param4'], 'burst duration')
    _constant(burst['param5'], 'burst cooldown')
    _constant(burst['param6'], 'burst energy', ENERGY_MAX)
    validate_character_names('shenhe', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/shenhe.json', directory)
    for part, phrases in (('passive1', (f'{A1_CRYO_BONUS}%',)),
                          ('passive2', (f'{A4_DAMAGE_BONUS}%', f'{A4_PRESS_DURATION}秒', f'{A4_HOLD_DURATION}秒'))):
        missing = [p for p in phrases if p not in talents[part]['description']]
        if missing:
            raise ValueError(f'shenhe {part} description no longer mentions {missing}')
    constellations = read_json('ChineseSimplified/constellations/shenhe.json', directory)
    for part, phrases in (('c1', ('1次',)), ('c2', ('6秒', '15%')), ('c4', ('5%', '50', '60秒'))):
        missing = [p for p in phrases if p not in constellations[part]['description']]
        if missing:
            raise ValueError(f'shenhe {part} description no longer mentions {missing}')
