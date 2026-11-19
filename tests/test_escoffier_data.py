"""Escoffier's display names are constants checked against upstream, not read during combat."""
import json
import shutil

import pytest

from gi_simulator.data.paths import genshindb_directory
from gi_simulator.skills.escoffier.validation import validate_data

FILES = ('stats/talents.json', 'ChineseSimplified/talents/escoffier.json',
         'ChineseSimplified/constellations/escoffier.json')


@pytest.fixture
def assets(tmp_path):
    for relative in FILES:
        target = tmp_path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(genshindb_directory() / relative, target)
    return tmp_path


def test_names_match_current_upstream(assets):
    validate_data(assets)


@pytest.mark.parametrize('kind, part', [('talents', 'passive2'), ('constellations', 'c1')])
def test_renamed_upstream_record_fails_validation(assets, kind, part):
    path = assets / f'ChineseSimplified/{kind}/escoffier.json'
    record = json.loads(path.read_text(encoding='utf-8'))
    record[part]['name'] = '改名后的名称'
    path.write_text(json.dumps(record, ensure_ascii=False), encoding='utf-8')
    with pytest.raises(ValueError, match=f'{part} name changed upstream'):
        validate_data(assets)


def test_combat_code_does_not_read_upstream_files():
    from pathlib import Path
    import gi_simulator.skills.escoffier.mechanics as mechanics
    source = Path(mechanics.__file__).read_text(encoding='utf-8')
    assert 'read_json' not in source and 'load_constellations' not in source
