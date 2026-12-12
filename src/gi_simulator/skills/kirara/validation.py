"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names
from .definition import CONSTELLATION_NAMES, DEFINITION, TALENT_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'kirara', directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    for name in (
        'charged_stamina',
        'shield_hp_percent', 'shield_flat',
        'shield_max_hp_percent', 'shield_max_flat',
        'shield_duration', 'parcel_max_duration',
        'skill_min_cooldown', 'skill_max_cooldown',
        'cardamom_duration', 'burst_cooldown', 'burst_energy',
    ):
        value = DEFINITION.named_parameter(name, 10, directory=directory)
        if value <= 0:
            raise ValueError(f'kirara.{name} must be positive, got {value!r}')

    talents = read_json('ChineseSimplified/talents/kirara.json', directory)
    p1_desc = talents['passive1']['description']
    if '3层' not in p1_desc or '20%' not in p1_desc:
        raise ValueError('kirara passive1 description changed')
    p2_desc = talents['passive2']['description']
    if '0.4%' not in p2_desc or '0.3%' not in p2_desc:
        raise ValueError('kirara passive2 description changed')

    cons = read_json('ChineseSimplified/constellations/kirara.json', directory)
    if '8000' not in cons['c1']['description'] or '4枚' not in cons['c1']['description']:
        raise ValueError('kirara c1 description changed')
    if '40%' not in cons['c2']['description'] or '12秒' not in cons['c2']['description']:
        raise ValueError('kirara c2 description changed')
    if '200%' not in cons['c4']['description'] or '3.8秒' not in cons['c4']['description']:
        raise ValueError('kirara c4 description changed')
    if '12%' not in cons['c6']['description'] or '15秒' not in cons['c6']['description']:
        raise ValueError('kirara c6 description changed')
