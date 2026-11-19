"""Artifact metadata validation and builds without set effects."""
import json
from pathlib import Path

import pytest

from gi_simulator import artifacts_from_stats
from gi_simulator.data import artifacts as artifact_data

ARTIFACT_PATH = 'ChineseSimplified/artifacts/goldentroupe.json'
FIXTURE = Path(__file__).with_name('fixtures') / 'goldentroupe.json'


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
    for path in (FIXTURE.parent / 'artifacts/ChineseSimplified/artifacts').glob('*.json'):
        (tmp_path / 'ChineseSimplified/artifacts' / path.name).write_bytes(path.read_bytes())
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
