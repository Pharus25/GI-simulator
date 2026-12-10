"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, SPRITE_HITS,
                         A1_HEALING_BONUS, A1_DENDRO_BONUS, A4_HP_CAP, A4_BLOOM_PER_1000, A4_CATALYZE_PER_1000,
                         A4_LUNAR_PER_1000, A4_DURATION, C2_DAMAGE, C2_HEAL_RATIO, C2_INTERVAL, C4_MASTERY,
                         C4_DURATION, C6_FLAT_HP)


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'baizhu {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['baizhu']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    if set(values['combat3']['param10']) != {ENERGY_MAX}:
        raise ValueError('baizhu burst energy changed upstream')
    validate_character_names('baizhu', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/baizhu.json', directory)
    _mentions(talents, 'combat2', (f'至多{SPRITE_HITS}次攻击',))
    _mentions(talents, 'combat3', ('每2.5秒将产生新的无郤气护盾',))
    _mentions(talents, 'passive1', (f'{A1_HEALING_BONUS}%治疗加成', f'{A1_DENDRO_BONUS}%草元素伤害加成'))
    _mentions(talents, 'passive2', (f'{A4_HP_CAP}', f'{A4_BLOOM_PER_1000}%', f'{A4_CATALYZE_PER_1000}%',
                                    f'{A4_LUNAR_PER_1000}%', f'{A4_DURATION}秒'))
    cons = read_json('ChineseSimplified/constellations/baizhu.json', directory)
    _mentions(cons, 'c2', (f'攻击力{C2_DAMAGE}%', f'{C2_HEAL_RATIO}%回复量', f'每{C2_INTERVAL}秒至多触发一次'))
    _mentions(cons, 'c4', (f'{C4_MASTERY}点', f'{C4_DURATION}秒'))
    _mentions(cons, 'c6', (f'生命值上限的{C6_FLAT_HP}%',))
