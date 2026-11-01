"""Repeated parameter queries share reads without leaking mutations or stale data."""
from collections import Counter
import json
import os
from pathlib import Path

import pytest

from gi_simulator import clear_data_cache
from gi_simulator.data.skill_data import read_damage_skill
from gi_simulator.data.upstream import read_json
from gi_simulator.skills.definitions import CharacterDefinition


def write_talents(directory, value):
    path = directory / 'stats/talents.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'test_role': {'combat2': {
        'param1': [value] * 15, 'param2': [value + 1] * 15,
    }}}), encoding='utf-8')
    return path


def watch_reads(monkeypatch):
    reads = Counter()
    original = Path.read_text

    def read(path, *args, **kwargs):
        reads[path.resolve()] += 1
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, 'read_text', read)
    return reads


def test_parameter_and_damage_queries_share_one_read_per_file(monkeypatch, tmp_path):
    numeric = write_talents(tmp_path, 2.5)
    description = tmp_path / 'ChineseSimplified/talents/test_role.json'
    description.parent.mkdir(parents=True)
    description.write_text(json.dumps({'combat2': {
        'name': 'Test skill', 'attributes': {'labels': ['Damage|{param1:F1P}']},
    }}), encoding='utf-8')
    definition = CharacterDefinition('test_role', 12345, {})
    reads = watch_reads(monkeypatch)
    for _ in range(10):
        assert definition.parameter('combat2', 'param1', 10, directory=tmp_path) == 2.5
        assert definition.parameter('combat2', 'param2', 10, directory=tmp_path) == 3.5
        skill = read_damage_skill('test_role', ('combat2', 'param1', 'cryo', 'attack'),
                                  directory=tmp_path)
        assert skill.multiplier == 2.5
    assert reads[numeric.resolve()] == 1
    assert reads[description.resolve()] == 1


def test_returned_subtrees_and_full_records_are_independent(tmp_path):
    write_talents(tmp_path, 2.5)
    keys = ('test_role', 'combat2', 'param1')
    values = read_json('stats/talents.json', tmp_path, keys=keys)
    values[9] = 999
    values.append(123)
    whole = read_json('stats/talents.json', tmp_path, keys=())
    whole['test_role']['combat2']['param1'].clear()
    whole['test_role']['combat2']['param2'][9] = 999
    assert read_json('stats/talents.json', tmp_path, keys=keys) == [2.5] * 15
    assert read_json('stats/talents.json', tmp_path)['test_role']['combat2']['param2'][9] == 3.5


def test_resource_overrides_and_staging_directories_stay_isolated(monkeypatch, tmp_path):
    first, second, stage = (tmp_path / name for name in ('first', 'second', 'stage'))
    write_talents(first / 'genshindb', 1)
    write_talents(second / 'genshindb', 2)
    write_talents(stage, 3)
    keys = ('test_role', 'combat2', 'param1')
    monkeypatch.setenv('GI_SIMULATOR_ASSETS', str(first))
    assert read_json('stats/talents.json', keys=keys)[9] == 1
    assert read_json('stats/talents.json', stage, keys=keys)[9] == 3
    monkeypatch.setenv('GI_SIMULATOR_ASSETS', str(second))
    assert read_json('stats/talents.json', keys=keys)[9] == 2
    monkeypatch.setenv('GI_SIMULATOR_ASSETS', str(first))
    assert read_json('stats/talents.json', keys=keys)[9] == 1


def test_modified_file_is_reloaded(monkeypatch, tmp_path):
    path = write_talents(tmp_path, 1)
    reads = watch_reads(monkeypatch)
    keys = ('test_role', 'combat2', 'param1')
    assert read_json('stats/talents.json', tmp_path, keys=keys)[9] == 1
    old = path.stat()
    write_talents(tmp_path, 2)
    os.utime(path, ns=(old.st_atime_ns, old.st_mtime_ns + 1_000_000_000))
    assert read_json('stats/talents.json', tmp_path, keys=keys)[9] == 2
    assert reads[path.resolve()] == 2


def test_atomic_replacement_with_same_size_and_mtime_is_reloaded(tmp_path):
    path = tmp_path / 'record.json'
    path.write_text('{"value": 1}', encoding='utf-8')
    old = path.stat()
    assert read_json('record.json', tmp_path, keys=('value',)) == 1
    replacement = tmp_path / 'replacement.json'
    replacement.write_text('{"value": 2}', encoding='utf-8')
    os.utime(replacement, ns=(old.st_atime_ns, old.st_mtime_ns))
    replacement.replace(path)
    assert path.stat().st_size == old.st_size
    assert path.stat().st_mtime_ns == old.st_mtime_ns
    assert read_json('record.json', tmp_path, keys=('value',)) == 2


def test_missing_and_invalid_new_versions_do_not_return_old_values(tmp_path):
    path = tmp_path / 'record.json'
    path.write_text('{"value": 1}', encoding='utf-8')
    assert read_json('record.json', tmp_path, keys=('value',)) == 1
    path.unlink()
    with pytest.raises(FileNotFoundError, match='update_game_data'):
        read_json('record.json', tmp_path, keys=('value',))
    path.write_text('{bad json', encoding='utf-8')
    with pytest.raises(json.JSONDecodeError):
        read_json('record.json', tmp_path, keys=('value',))
    path.write_text('{"value": 3}', encoding='utf-8')
    assert read_json('record.json', tmp_path, keys=('value',)) == 3


def test_explicit_clear_forces_reload(monkeypatch, tmp_path):
    write_talents(tmp_path, 1)
    reads = watch_reads(monkeypatch)
    path = (tmp_path / 'stats/talents.json').resolve()
    read_json('stats/talents.json', tmp_path, keys=())
    read_json('stats/talents.json', tmp_path, keys=())
    assert reads[path] == 1
    clear_data_cache()
    read_json('stats/talents.json', tmp_path, keys=())
    assert reads[path] == 2
