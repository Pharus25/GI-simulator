import importlib
import json
from pathlib import Path
import subprocess
import sys

import pytest

from gi_simulator.data.upstream import read_snapshot
from gi_simulator.skills import escoffier


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'src/gi_simulator/data'
RECORDS = [(path.stem, key, record)
           for path in sorted((DATA / 'skills').glob('*.json'))
           for key, record in json.loads(path.read_text(encoding='utf-8')).items()]


@pytest.mark.parametrize('character,key,record', RECORDS)
@pytest.mark.parametrize('level', [None, 1, 10, 15])
def test_character_api_loads_configured_skill(character, key, record, level):
    module = importlib.import_module(f'gi_simulator.skills.{character}')
    function = getattr(module, key.removeprefix(character + '_'))
    skill = function(level=level)
    assert skill.name == record['name']
    if record.get('source_parameter'):
        values = read_snapshot()['skill_parameters']
        for part in record['source_parameter'].split('.'):
            values = values[int(part)] if isinstance(values, list) else values[part]
        selected = record.get('default_level', 10) if level is None else level
        assert skill.multiplier == pytest.approx(values[selected - 1])
    else:
        assert skill.multiplier == pytest.approx(record['multiplier'] / 100)


def test_typed_api_preserves_level_validation():
    with pytest.raises(ValueError, match='Skill level'):
        escoffier.burst(level=16)


def test_string_skill_api_is_not_public():
    import gi_simulator
    from gi_simulator import data

    assert not hasattr(gi_simulator, 'load_skill')
    assert not hasattr(data, 'load_skill')


def test_generated_api_is_current():
    subprocess.run([sys.executable, str(ROOT / 'scripts/generate_skill_api.py'), '--check'],
                   check=True, capture_output=True, text=True)


def test_generator_supports_another_character(tmp_path):
    from scripts.generate_skill_api import render

    folder = tmp_path / 'data/skills'
    folder.mkdir(parents=True)
    (folder / 'test_character.json').write_text(json.dumps({
        'test_character_burst': {'name': 'Burst', 'multiplier': 250, 'element': 'ice'},
    }), encoding='utf-8')
    outputs = render(tmp_path)
    assert set(outputs) == {tmp_path / 'skills/__init__.py',
                            tmp_path / 'skills/test_character.py'}
    source = outputs[tmp_path / 'skills/test_character.py']
    compile(source, '<generated>', 'exec')
    assert 'def burst(*, level: int | None = None) -> Skill:' in source
    assert "_load_skill('test_character', 'test_character_burst', level=level)" in source


def test_generator_rejects_invalid_python_names(tmp_path):
    from scripts.generate_skill_api import render

    folder = tmp_path / 'data/skills'
    folder.mkdir(parents=True)
    (folder / 'test.json').write_text(json.dumps({'test_class': {'name': 'Invalid'}}),
                                    encoding='utf-8')
    with pytest.raises(ValueError, match='Invalid skill key'):
        render(tmp_path)
