"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, HP_FLOOR, A1_HEALING_BONUS,
                         A4_HEAL_EM, A4_DAMAGE_EM, C2_EXTENSION, C4_INTERVAL, C6_THRESHOLD, C6_MASTERY, C6_DURATION,
                         C6_INTERVAL)


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'kukishinobu {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['kukishinobu']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    if set(values['combat3']['param7']) != {ENERGY_MAX}:
        raise ValueError('kukishinobu burst energy changed upstream')
    validate_character_names('kukishinobu', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES,
                             terms=TERMS)
    talents = read_json('ChineseSimplified/talents/kukishinobu.json', directory)
    _mentions(talents, 'combat2', (f'至多使久岐忍的生命值降低至{HP_FLOOR}%', '每1.5秒'))
    _mentions(talents, 'combat3', ('低于或等于50%',))
    _mentions(talents, 'passive1', (f'{A1_HEALING_BONUS}%',))
    _mentions(talents, 'passive2', (f'元素精通的{A4_HEAL_EM}%', f'元素精通的{A4_DAMAGE_EM}%'))
    cons = read_json('ChineseSimplified/constellations/kukishinobu.json', directory)
    _mentions(cons, 'c2', (f'{C2_EXTENSION}秒',))
    _mentions(cons, 'c4', ('9.7%', f'每{C4_INTERVAL}秒至多触发一次'))
    _mentions(cons, 'c6', (f'{C6_THRESHOLD}%', f'{C6_MASTERY}点', f'{C6_DURATION}秒', f'每{C6_INTERVAL}秒'))
