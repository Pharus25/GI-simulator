"""Native weapon format validation and safe, versioned data updates."""
import hashlib
import io
import json
from pathlib import Path
import shutil
from urllib.error import URLError

import pytest

from gi_simulator.data import weapons as data
from scripts import update_game_data as updater

FIXTURES = Path(__file__).with_name('fixtures') / 'weapons'
LOCAL_DATA = Path(__file__).resolve().parents[1] / 'assets/genshindb'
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


def mock_downloads(monkeypatch, *, failure=None):
    calls = []
    prefix = 'https://raw.githubusercontent.com/theBowja/genshin-db/' + 'ab' * 20 + '/src/data/'
    def fetch(url, **kwargs):
        assert url.startswith(prefix)
        path = url.removeprefix(prefix)
        calls.append(path)
        constellation_fixture = FIXTURES.parent / 'constellations' / path
        if constellation_fixture.is_file():
            return io.BytesIO(constellation_fixture.read_bytes())
        raw = ((FIXTURES if path in data.WEAPON_PATHS else LOCAL_DATA) / path).read_bytes()
        if path == META:
            if failure == 'network':
                raise URLError('offline')
            if failure == 'validation':
                meta = json.loads(raw)
                meta['r1']['description'] = 'changed passive'
                raw = json.dumps(meta).encode()
        return io.BytesIO(raw)
    monkeypatch.setattr(updater.urllib.request, 'urlopen', fetch)
    return calls


def test_updater_records_same_revision_and_hashes(tmp_path, monkeypatch):
    calls = mock_downloads(monkeypatch)
    monkeypatch.setattr(updater.sys, 'argv', ['update_game_data.py', '--skip-enka', '--genshindb-ref', 'ab' * 20, '--output', str(tmp_path)])
    updater.main()
    manifest = json.loads((tmp_path / 'manifest.json').read_text(encoding='utf-8'))
    for path in data.WEAPON_PATHS:
        assert calls.count(path) == 1
        source = next(s for s in manifest['sources'] if s['path'] == path)
        assert source['url'].split('/')[5] == 'ab' * 20
        assert source['sha256'] == hashlib.sha256((tmp_path / path).read_bytes()).hexdigest()
        assert (tmp_path / path).read_bytes() == (FIXTURES / path).read_bytes()
    data.validate_weapon_data(tmp_path)


@pytest.mark.parametrize('failure', ['network', 'validation'])
def test_failed_update_preserves_all_existing_data(tmp_path, monkeypatch, failure):
    for path in (*data.WEAPON_PATHS, 'manifest.json', 'stats/characters.json'):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b'old installed data')
    before = {str(p.relative_to(tmp_path)): p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}
    mock_downloads(monkeypatch, failure=failure)
    monkeypatch.setattr(updater.sys, 'argv', ['update_game_data.py', '--skip-enka', '--genshindb-ref', 'ab' * 20, '--output', str(tmp_path)])
    with pytest.raises((ValueError, URLError)):
        updater.main()
    after = {str(p.relative_to(tmp_path)): p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}
    assert after == before
