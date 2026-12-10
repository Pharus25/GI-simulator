"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, MODE_DURATION,
                         SKILL_COOLDOWN, BLADE_3_HITS, A1_MAX_STACKS,
                         A1_DURATION, A1_BLADE_PER_STACK, A4_ATTACK_PER_MEMBER, A4_MASTERY_PER_MEMBER,
                         C1_STELLAR_BONUS, C2_ATTACK, C6_WINDOW, C6_ELEVATION)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'vesna {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'vesna {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases, field='description'):
    text = record[part][field] if field == 'description' else '\n'.join(record[part]['attributes']['labels'])
    missing = [p for p in phrases if p not in text]
    if missing:
        raise ValueError(f'vesna {part} no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['vesna']
    validate_skill_arrays({f'{c}.{k}': v for c in ('combat1', 'combat2', 'combat3') for k, v in values[c].items()})
    _constant(values['combat2']['param12'], 'mode duration', MODE_DURATION)
    _constant(values['combat2']['param14'], 'skill cooldown', SKILL_COOLDOWN)
    _constant(values['combat3']['param3'], 'burst cooldown')
    _constant(values['combat3']['param4'], 'burst energy', ENERGY_MAX)
    validate_character_names('vesna', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/vesna.json', directory)
    _mentions(talents, 'combat1', ('三段伤害|{param3:F1P}*2',), field='labels')
    _mentions(talents, 'combat2', (f'{{param6:F1P}}*{BLADE_3_HITS}',), field='labels')
    _mentions(talents, 'combat2', ('两层', '至多提升至三阶', '三次最高境界', '清除所有剑气'))
    _mentions(talents, 'combat3', ('一层',))
    _mentions(talents, 'passive1', (f'{A1_DURATION}秒', f'{A1_MAX_STACKS}层', f'{A1_BLADE_PER_STACK}%'))
    _mentions(talents, 'passive2', (f'{A4_ATTACK_PER_MEMBER}%', f'{A4_MASTERY_PER_MEMBER}点'))
    _mentions(talents, 'passive3', ('0.7%', '14%', '8秒'))
    cons = read_json('ChineseSimplified/constellations/vesna.json', directory)
    _mentions(cons, 'c1', ('四次', '三次', f'{C1_STELLAR_BONUS}%'))
    _mentions(cons, 'c2', ('最大层数', f'{C2_ATTACK}%'))
    _mentions(cons, 'c4', ('三倍',))
    _mentions(cons, 'c6', (f'{C6_WINDOW}秒', '150%', '200%', f'{C6_ELEVATION}%'))
