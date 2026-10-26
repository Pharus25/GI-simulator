"""Versioned constellation downloads fail before replacing installed files."""
import hashlib
import io
import json
from pathlib import Path
from urllib.error import URLError

import pytest

from gi_simulator import load_constellations
from gi_simulator.data.constellations import CONSTELLATION_PATHS
from scripts import update_game_data as updater

FIXTURES = Path(__file__).with_name('fixtures')
LOCAL_DATA = Path(__file__).resolve().parents[1] / 'assets/genshindb'
PATH = CONSTELLATION_PATHS[0]


def test_read_constellations_and_provenance():
    record = load_constellations('escoffier', directory=FIXTURES / 'constellations')
    assert record['name'] == '爱可菲'
    assert all(record[f'c{i}']['description'] for i in range(1, 7))
    assert load_constellations(10000112, directory=FIXTURES / 'constellations') == record
    with pytest.raises(KeyError, match='Unsupported'):
        load_constellations('kaeya')
    source = json.loads((FIXTURES / 'constellations/provenance.json').read_text())['sources'][0]
    assert source['sha256'] == hashlib.sha256((FIXTURES / 'constellations' / PATH).read_bytes()).hexdigest()


def test_missing_data_explains_update(tmp_path):
    with pytest.raises(FileNotFoundError, match='update_game_data.py'):
        load_constellations('escoffier', directory=tmp_path)


@pytest.mark.parametrize('mutation', ['id', 'name', 'description', 'raw', 'missing', 'type'])
def test_invalid_constellation_records(tmp_path, mutation):
    data = load_constellations('escoffier', directory=FIXTURES / 'constellations')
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


@pytest.mark.parametrize('failure', [None, 'network', 'invalid'])
def test_update_hash_and_failure_preserves_all_files(tmp_path, monkeypatch, failure):
    calls = []
    prefix = 'https://raw.githubusercontent.com/theBowja/genshin-db/' + 'ab' * 20 + '/src/data/'
    raw = (FIXTURES / 'constellations' / PATH).read_bytes()
    def fetch(url, **kwargs):
        assert url.startswith(prefix)
        relative = url.removeprefix(prefix)
        calls.append(relative)
        if relative == PATH:
            if failure == 'network': raise URLError('offline')
            return io.BytesIO(b'{}' if failure == 'invalid' else raw)
        weapon = FIXTURES / 'weapons' / relative
        return io.BytesIO((weapon if weapon.is_file() else LOCAL_DATA / relative).read_bytes())
    monkeypatch.setattr(updater.urllib.request, 'urlopen', fetch)
    monkeypatch.setattr(updater.sys, 'argv', ['update_game_data.py', '--skip-enka',
        '--genshindb-ref', 'ab' * 20, '--output', str(tmp_path)])
    (tmp_path / 'manifest.json').write_bytes(b'previous')
    target = tmp_path / PATH
    target.parent.mkdir(parents=True)
    target.write_bytes(b'previous constellation')
    if failure:
        before = {str(p.relative_to(tmp_path)): p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()}
        with pytest.raises((URLError, ValueError)):
            updater.main()
        assert {str(p.relative_to(tmp_path)): p.read_bytes() for p in tmp_path.rglob('*') if p.is_file()} == before
    else:
        updater.main()
        assert calls.count(PATH) == 1 and target.read_bytes() == raw
        manifest = json.loads((tmp_path / 'manifest.json').read_text())
        source = next(s for s in manifest['sources'] if s['path'] == PATH)
        assert source['sha256'] == hashlib.sha256(raw).hexdigest()
        assert source['url'] == prefix + PATH
        assert manifest['ref'] == 'ab' * 20
