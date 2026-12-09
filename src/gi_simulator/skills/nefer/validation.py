"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names
from .definition import DEFINITION, ENERGY_MAX, TALENT_NAMES, CONSTELLATION_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'nefer',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    params = read_json('stats/talents.json', directory=directory)['nefer']
    assert params['combat2']['param3'][0] == 3
    assert params['combat2']['param4'][0] == 9
    assert params['combat2']['param12'][0] == 9
    assert params['combat3']['param7'][0] == ENERGY_MAX
    talents = read_json('ChineseSimplified/talents/nefer.json', directory=directory)
    assert '15秒' in talents['passive1']['description']
    assert '100点' in talents['passive1']['description']
    assert '8秒' in talents['passive1']['description']
    assert '500' in talents['passive2']['description']
    assert '0.0175%' in talents['passive3']['description']
    assert '14%' in talents['passive3']['description']
    cons = read_json('ChineseSimplified/constellations/nefer.json', directory=directory)
    assert '60%' in cons['c1']['description']
    assert '140%' in cons['c2']['description']
    assert '20%' in cons['c4']['description']
    assert '85%' in cons['c6']['description']
    assert '120%' in cons['c6']['description']
    assert '15%' in cons['c6']['description']
