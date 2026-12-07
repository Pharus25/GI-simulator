"""Constellation records expose descriptions and reject malformed data."""
from copy import deepcopy
import json
from pathlib import Path

import pytest

from gi_simulator import load_constellations
from gi_simulator.data.constellations import CONSTELLATION_PATHS

FIXTURES = Path(__file__).with_name('fixtures')
PATH = CONSTELLATION_PATHS[0]


def test_read_constellations():
    record = load_constellations('escoffier', directory=FIXTURES / 'constellations')
    assert record['name'] == '爱可菲'
    assert all(record[f'c{i}']['description'] for i in range(1, 7))
    assert load_constellations(10000112, directory=FIXTURES / 'constellations') == record
    with pytest.raises(KeyError, match='Unsupported'):
        load_constellations('aether')


def test_missing_data_explains_update(tmp_path):
    with pytest.raises(FileNotFoundError, match='update_game_data.py'):
        load_constellations('escoffier', directory=tmp_path)


@pytest.mark.parametrize('mutation', ['id', 'name', 'description', 'raw', 'missing', 'type'])
def test_invalid_constellation_records(tmp_path, mutation):
    data = deepcopy(load_constellations('escoffier', directory=FIXTURES / 'constellations'))
    if mutation == 'id': data['id'] = '11201'
    if mutation == 'name': data['c1']['name'] = ''
    if mutation == 'description': data['c2']['description'] = None
    if mutation == 'raw': data['c3']['descriptionRaw'] = []
    if mutation == 'missing': del data['c6']
    if mutation == 'type': data = []
    target = tmp_path / PATH
    target.parent.mkdir(parents=True)
    target.write_text(json.dumps(data), encoding='utf-8')
    with pytest.raises(ValueError, match='Invalid genshin-db constellation record'):
        load_constellations('escoffier', directory=tmp_path)
