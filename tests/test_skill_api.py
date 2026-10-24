import importlib
import json
from pathlib import Path
import subprocess
import sys

import pytest

from gi_simulator.skills import escoffier


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'assets'
from gi_simulator.data.skill_rules import SKILL_RULES
RECORDS = [(character, name, rule) for character, rules in SKILL_RULES.items()
           for name, rule in rules.items()]


@pytest.mark.parametrize('character,name,rule', RECORDS)
@pytest.mark.parametrize('level', [None, 1, 10, 15])
def test_character_api_loads_upstream_skill(character, name, rule, level):
    module = importlib.import_module(f'gi_simulator.skills.{character}')
    skill = getattr(module, name)(level=level)
    combat, param, element, scaling = rule
    upstream = json.loads((DATA / 'genshindb/stats/talents.json').read_text(encoding='utf-8'))
    assert skill.multiplier == pytest.approx(upstream[character][combat][param][(level or 10) - 1])
    assert skill.scaling_stat.value == scaling
    assert skill.name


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

    folder = tmp_path / 'data/genshindb'
    (folder / 'stats').mkdir(parents=True)
    (folder / 'ChineseSimplified/talents').mkdir(parents=True)
    (folder / 'stats/talents.json').write_text(json.dumps({
        'test_character': {'combat3': {'param1': [2.5] * 15}},
    }), encoding='utf-8')
    (folder / 'ChineseSimplified/talents/test_character.json').write_text(json.dumps({
        'combat3': {'name': 'Upstream Burst', 'attributes': {'labels': ['Damage|{param1:F1P}']}},
    }), encoding='utf-8')
    rules = {'test_character': {'burst': ('combat3', 'param1', 'ice', 'attack')}}
    outputs = render(tmp_path, rules, folder)
    source = outputs[tmp_path / 'skills/test_character.py']
    compile(source, '<generated>', 'exec')
    assert 'Upstream Burst' in source
    assert "_load_skill('test_character', 'burst', level=level)" in source
    with pytest.raises(ValueError, match='Invalid skill key'):
        render(tmp_path, {'test_character': {'class': rules['test_character']['burst']}}, folder)
    with pytest.raises(ValueError, match='Expected one upstream label'):
        render(tmp_path, {'test_character': {'burst': ('combat3', 'param2', 'ice', 'attack')}}, folder)
