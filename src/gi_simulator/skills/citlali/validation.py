"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, OPAL_FIRE_THRESHOLD,
                         A1_RESISTANCE_SHRED, A1_DURATION, A1_NIGHTSOUL, REACTION_GATE, A4_NIGHTSOUL,
                         C1_BLADES, C1_REACTION_BLADES, C2_SELF_EM, C2_OTHER_EM, C4_NIGHTSOUL, C4_ENERGY,
                         C6_MAX_STACKS, C6_PYRO_HYDRO_PER_STACK, C6_SELF_DAMAGE_PER_STACK)
from .models import NIGHTSOUL_MAX


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'citlali {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'citlali {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'citlali {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['citlali']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    for name, values_, expected in (('itzpapa duration', skill['param4'], None),
                                    ('skill nightsoul', skill['param6'], None),
                                    ('opal drain', skill['param7'], None),
                                    ('skill cooldown', skill['param8'], None),
                                    ('nightsoul max', skill['param9'], NIGHTSOUL_MAX),
                                    ('ice storm nightsoul', burst['param3'], None),
                                    ('skull nightsoul', burst['param4'], None),
                                    ('burst cooldown', burst['param5'], None),
                                    ('burst energy', burst['param6'], ENERGY_MAX)):
        _constant(values_, name, expected)
    validate_character_names('citlali', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/citlali.json', directory)
    _mentions(talents, 'combat2', (f'{OPAL_FIRE_THRESHOLD}点',))
    _mentions(talents, 'passive1', (f'{A1_RESISTANCE_SHRED}%', f'{A1_DURATION}秒', f'{A1_NIGHTSOUL}点',
                                    f'{REACTION_GATE}秒', '冻结', '融化'))
    _mentions(talents, 'passive2', ('90%', '1200%', f'{A4_NIGHTSOUL}点'))
    cons = read_json('ChineseSimplified/constellations/citlali.json', directory)
    _mentions(cons, 'c1', (f'{C1_BLADES}层', f'{C1_REACTION_BLADES}层', '200%', f'{REACTION_GATE}秒'))
    _mentions(cons, 'c2', (f'{C2_SELF_EM}点', f'{C2_OTHER_EM}点', '20%'))
    _mentions(cons, 'c4', ('1800%', f'{C4_NIGHTSOUL}点', f'{C4_ENERGY}点', f'{REACTION_GATE}秒'))
    _mentions(cons, 'c6', (f'{C6_MAX_STACKS}点', f'{C6_PYRO_HYDRO_PER_STACK}%', f'{C6_SELF_DAMAGE_PER_STACK}%'))
