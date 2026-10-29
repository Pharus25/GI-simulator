"""Data updates use the existing versioned genshin-db download path."""
import hashlib
import io
import json
from pathlib import Path
from urllib.error import URLError

import pytest

from gi_simulator import artifacts_from_stats
from gi_simulator.data import artifacts as artifact_data
from scripts import update_game_data as updater

ARTIFACT_PATH = 'ChineseSimplified/artifacts/goldentroupe.json'
FIXTURE = Path(__file__).with_name('fixtures') / 'goldentroupe.json'
LOCAL_DATA = Path(__file__).resolve().parents[1] / 'assets/genshindb'


def test_metadata_and_alias_fields(tmp_path):
    path = tmp_path / ARTIFACT_PATH
    path.parent.mkdir(parents=True)
    path.write_bytes(FIXTURE.read_bytes())
    data = artifact_data.read_artifact_set('goldentroupe', tmp_path)
    assert data['id'] == 15032
    assert data['name'] == '黄金剧团'
    assert data['rarityList'] == [4, 5]
    extra = tmp_path / 'ChineseSimplified/artifacts/finaleofthedeepgalleries.json'
    extra.write_bytes(FIXTURE.parent.joinpath('skirk/ChineseSimplified/artifacts/finaleofthedeepgalleries.json').read_bytes())
    for key in ('tenacityofthemillelith', 'scrolloftheheroofcindercity'):
        relative = f'ChineseSimplified/artifacts/{key}.json'
        (tmp_path / relative).write_bytes((FIXTURE.parent / 'vodyanitsa' / relative).read_bytes())
    artifact_data.validate_artifact_data(tmp_path)


def test_missing_asset_has_update_instruction(tmp_path):
    with pytest.raises(FileNotFoundError, match='update_game_data.py'):
        artifact_data.read_artifact_set('goldentroupe', tmp_path)


@pytest.mark.parametrize('field,value', [
    ('id', 15001), ('id', '15032'), ('rarityList', []), ('rarityList', [True]),
    ('effect2Pc', ''), ('effect4Pc', None), ('flower', {'name': 'x', 'relicType': 'EQUIP_RING'}),
])
def test_changed_data_shape_rejected(tmp_path, field, value):
    data = json.loads(FIXTURE.read_text(encoding='utf-8'))
    data[field] = value
    path = tmp_path / ARTIFACT_PATH
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(data), encoding='utf-8')
    with pytest.raises(ValueError, match='Invalid genshin-db artifact record'):
        artifact_data.read_artifact_set('goldentroupe', tmp_path)


def test_scatter_build_does_not_require_artifact_metadata(monkeypatch):
    monkeypatch.setattr(artifact_data, 'read_json', lambda *a, **k: pytest.fail('Scatter needs only constants'))
    config = artifacts_from_stats(main_stats=dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_damage'), substats={})
    assert config.to_display_dict()['set_effects'] == []


def mock_downloads(monkeypatch, artifact_payload, *, failure=None):
    calls = []
    prefix = 'https://raw.githubusercontent.com/theBowja/genshin-db/' + 'ab' * 20 + '/src/data/'
    def fetch(url, **kwargs):
        assert url.startswith(prefix)
        relative = url.removeprefix(prefix)
        calls.append(relative)
        constellation_fixture = Path(__file__).with_name('fixtures') / 'constellations' / relative
        if constellation_fixture.is_file():
            return io.BytesIO(constellation_fixture.read_bytes())
        if relative == ARTIFACT_PATH:
            if failure:
                raise failure
            return io.BytesIO(artifact_payload)
        weapon_fixture = FIXTURE.parent / 'weapons' / relative
        return io.BytesIO((weapon_fixture if weapon_fixture.is_file() else LOCAL_DATA / relative).read_bytes())
    monkeypatch.setattr(updater.urllib.request, 'urlopen', fetch)
    return calls


def test_updater_downloads_artifact_at_same_revision_and_records_hash(tmp_path, monkeypatch):
    payload = FIXTURE.read_bytes()
    calls = mock_downloads(monkeypatch, payload)
    monkeypatch.setattr(updater.sys, 'argv', ['update_game_data.py', '--skip-enka', '--genshindb-ref', 'ab' * 20, '--output', str(tmp_path)])
    updater.main()
    assert calls.count(ARTIFACT_PATH) == 1
    assert (tmp_path / ARTIFACT_PATH).read_bytes() == payload
    manifest = json.loads((tmp_path / 'manifest.json').read_text(encoding='utf-8'))
    source = next(item for item in manifest['sources'] if item['path'] == ARTIFACT_PATH)
    assert source['sha256'] == hashlib.sha256(payload).hexdigest()
    assert manifest['ref'] == 'ab' * 20
    artifact_data.validate_artifact_data(tmp_path)


@pytest.mark.parametrize('failure_kind', ['network', 'validation'])
def test_failed_update_preserves_previous_data(tmp_path, monkeypatch, failure_kind):
    marker = tmp_path / 'manifest.json'
    marker.write_text('previous manifest')
    path = tmp_path / ARTIFACT_PATH
    path.parent.mkdir(parents=True)
    path.write_bytes(FIXTURE.read_bytes())
    before = path.read_bytes()
    malformed = json.loads(FIXTURE.read_text(encoding='utf-8'))
    malformed['id'] = 1
    mock_downloads(monkeypatch, json.dumps(malformed).encode(),
                   failure=URLError('offline') if failure_kind == 'network' else None)
    monkeypatch.setattr(updater.sys, 'argv', ['update_game_data.py', '--skip-enka', '--genshindb-ref', 'ab' * 20, '--output', str(tmp_path)])
    with pytest.raises((URLError, ValueError)):
        updater.main()
    assert marker.read_text() == 'previous manifest'
    assert path.read_bytes() == before
