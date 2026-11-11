"""Native weapon data validation and malformed record rejection."""
import json
from pathlib import Path
import shutil

import pytest

from gi_simulator.data import weapons as data

FIXTURES = Path(__file__).with_name('fixtures') / 'weapons'
META = 'ChineseSimplified/weapons/symphonistofscents.json'


def test_real_upstream_fixture_validates():
    data.validate_weapon_data(FIXTURES)


def test_missing_data_suggests_update(tmp_path):
    with pytest.raises(FileNotFoundError, match='update_game_data.py'):
        data.read_weapon_data('symphonistofscents', tmp_path)


@pytest.mark.parametrize('part,change', [
    ('meta', lambda m: m.update(id='13514')),
    ('meta', lambda m: m.update(weaponType='WEAPON_SWORD')),
    ('meta', lambda m: m.update(mainStatType='FIGHT_PROP_CRITICAL')),
    ('meta', lambda m: m['r1'].update(values=['12%', '32%'])),
    ('meta', lambda m: m['r2'].update(values=['NaN%', '15%', '40%'])),
    ('meta', lambda m: m['r5'].update(description=m['r5']['description'].replace('3秒', '4秒'))),
    ('stats', lambda m: m['base'].update(attack=float('inf'))),
    ('stats', lambda m: m['promotion'][6].update(maxlevel=100)),
    ('stats', lambda m: m['promotion'][1].update(attack=-1)),
    ('curve', lambda m: m['90'].pop('GROW_CURVE_ATTACK_301')),
    ('curve', lambda m: m['1'].update(GROW_CURVE_CRITICAL_301=True)),
])
def test_malformed_upstream_rejected(tmp_path, part, change):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / {'meta': META, 'stats': 'stats/weapons.json', 'curve': 'curve/weapons.json'}[part]
    payload = json.loads(path.read_text(encoding='utf-8'))
    change(payload['symphonistofscents'] if part == 'stats' else payload)
    path.write_text(json.dumps(payload), encoding='utf-8')
    with pytest.raises(ValueError, match='Invalid genshin-db weapon record'):
        data.validate_weapon_data(tmp_path)
