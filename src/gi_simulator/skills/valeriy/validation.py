"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names
from .definition import (
    A1_MOMENTUM_CAP,
    A1_MOMENTUM_GAIN,
    A4_NORMAL_BONUS_PER_MOMENTUM,
    A4_RADIANCE_BONUS_PER_MOMENTUM,
    C1_BASE_ENERGY,
    C1_COOLDOWN,
    C1_FIRST_SKILL_EXTRA_RATIO,
    C1_MAX_ENERGY,
    C1_STEP_ENERGY,
    C1_STEP_MOMENTUM,
    C2_EM,
    C2_EM_DURATION,
    C2_MAX_OVERFLOW_CONVERTED,
    C2_SHIELD_ATK_PER_OVERFLOW,
    C4_A1_MOMENTUM_CAP,
    C4_MAX_BONUS,
    C6_DAMAGE_BONUS,
    C6_DEBUFF_DURATION,
    C6_ELECTRO_CRIT_RATE,
    C6_STELLAR_CRIT_DAMAGE,
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    SKILL_MOMENTUM_GAIN,
    SPECIAL_CA_THRESHOLD,
    TALENT_NAMES,
    TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'valeriy', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS
    )
    talents = read_json('ChineseSimplified/talents/valeriy.json', directory)
    constellations = read_json('ChineseSimplified/constellations/valeriy.json', directory)
    c1_desc = talents['combat1']['description']
    c2_desc = talents['combat2']['description']
    a1_desc = talents['passive1']['description']
    a4_desc = talents['passive2']['description']
    if f'{int(SPECIAL_CA_THRESHOLD)}点' not in c1_desc:
        raise ValueError('Valeriy combat1 description no longer matches 40 momentum threshold')
    if f'{int(SKILL_MOMENTUM_GAIN)}点' not in c2_desc:
        raise ValueError('Valeriy combat2 description no longer matches 40 momentum gain')
    if int(DEFINITION.named_parameter('burst_energy', 1, directory=directory)) != ENERGY_MAX:
        raise ValueError('Valeriy burst energy constant does not match talent data')
    if f'{int(A1_MOMENTUM_GAIN)}点' not in a1_desc or f'{int(A1_MOMENTUM_CAP)}点' not in a1_desc:
        raise ValueError('Valeriy A1 description no longer matches 5/80 momentum')
    if f'{A4_RADIANCE_BONUS_PER_MOMENTUM * 100:.1f}%' not in a4_desc or f'{A4_NORMAL_BONUS_PER_MOMENTUM * 100:.1f}%' not in a4_desc:
        raise ValueError('Valeriy A4 description no longer matches 0.9%/0.3%')
    cons_checks = {
        'c1': (f'{int(C1_BASE_ENERGY)}点', f'{int(C1_STEP_MOMENTUM)}点', f'{C1_STEP_ENERGY:.1f}点',
               f'{int(C1_MAX_ENERGY)}点', f'{int(C1_COOLDOWN)}秒', f'{int(C1_FIRST_SKILL_EXTRA_RATIO * 100)}%'),
        'c2': (f'{int(C2_EM_DURATION)}秒', f'{C2_EM}点', f'{int(C2_SHIELD_ATK_PER_OVERFLOW * 100)}%',
               f'{int(C2_MAX_OVERFLOW_CONVERTED)}点'),
        'c4': (f'{int(C4_MAX_BONUS)}点', '30%', f'{int(C4_A1_MOMENTUM_CAP)}点'),
        'c6': (f'{C6_DAMAGE_BONUS}%', f'{int(C6_DEBUFF_DURATION)}秒',
               f'{C6_ELECTRO_CRIT_RATE}%', f'{C6_STELLAR_CRIT_DAMAGE}%'),
    }
    for key, markers in cons_checks.items():
        text = constellations[key]['description']
        for marker in markers:
            if marker not in text:
                raise ValueError(f'Valeriy {key} description missing expected value {marker!r}')
