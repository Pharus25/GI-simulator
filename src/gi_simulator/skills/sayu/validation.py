"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names
from .definition import (A1_EM_RATIO, A1_FLAT_HEAL, A1_ICD_SECONDS, BURST_DURATION_SECONDS,
                         C2_MAX_STACKS, C2_STACK_BONUS, C4_ENERGY, C4_ICD_SECONDS,
                         C6_ATK_RATIO_PER_EM, C6_HEAL_PER_EM, C6_MAX_ATK_RATIO, C6_MAX_HEAL,
                         CONSTELLATION_NAMES, DEFINITION, ENERGY_MAX, SKILL_MAX_HOLD_FRAMES,
                         TALENT_NAMES, TERMS)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names('sayu', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    for name in (
        'charged_stamina', 'charged_max_duration',
        'skill_max_duration', 'skill_cooldown_min', 'skill_cooldown_max',
        'burst_heal_flat', 'burst_heal_percent',
        'daruma_heal_flat', 'daruma_heal_percent',
        'burst_duration', 'burst_cooldown', 'burst_energy',
    ):
        value = DEFINITION.named_parameter(name, 10, directory=directory)
        if value <= 0:
            raise ValueError(f'sayu.{name} must be positive, got {value!r}')
    if DEFINITION.named_parameter('skill_max_duration', 10, directory=directory) != SKILL_MAX_HOLD_FRAMES / 60:
        raise ValueError('sayu skill_max_duration mismatch')
    if DEFINITION.named_parameter('burst_duration', 10, directory=directory) != BURST_DURATION_SECONDS:
        raise ValueError('sayu burst_duration mismatch')
    if DEFINITION.named_parameter('burst_energy', 10, directory=directory) != ENERGY_MAX:
        raise ValueError('sayu burst_energy mismatch')

    talents = read_json('ChineseSimplified/talents/sayu.json', directory)
    a1_desc = talents['passive1']['description']
    if f'{int(A1_FLAT_HEAL)}点生命值' not in a1_desc or f'{A1_EM_RATIO / 100:.1f}点生命值' not in a1_desc:
        raise ValueError('sayu passive1 healing numbers mismatch')
    if f'{int(A1_ICD_SECONDS)}秒' not in a1_desc:
        raise ValueError('sayu passive1 ICD mismatch')

    cons = read_json('ChineseSimplified/constellations/sayu.json', directory)
    c2_desc = cons['c2']['description']
    if f'{C2_STACK_BONUS:.1f}%' not in c2_desc or f'{int(C2_STACK_BONUS * C2_MAX_STACKS)}%' not in c2_desc:
        raise ValueError('sayu c2 bonus mismatch')
    c4_desc = cons['c4']['description']
    if f'{C4_ENERGY:.1f}点元素能量' not in c4_desc or f'{int(C4_ICD_SECONDS)}秒' not in c4_desc:
        raise ValueError('sayu c4 energy mismatch')
    c6_desc = cons['c6']['description']
    if (f'{C6_ATK_RATIO_PER_EM * 100:.1f}%' not in c6_desc
            or f'{int(C6_MAX_ATK_RATIO * 100)}%' not in c6_desc
            or f'{int(C6_HEAL_PER_EM)}点' not in c6_desc
            or f'{int(C6_MAX_HEAL)}点' not in c6_desc):
        raise ValueError('sayu c6 bonus mismatch')
