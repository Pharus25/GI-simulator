import importlib
import json
from pathlib import Path

import pytest

from gi_simulator.skills import escoffier


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'assets'
RECORDS = [
    ('escoffier', 'normal_attack_1', ('combat1', 'param1', 'none', 'attack')),
    ('escoffier', 'normal_attack_2', ('combat1', 'param2', 'none', 'attack')),
    ('escoffier', 'normal_attack_3_hit_1', ('combat1', 'param3', 'none', 'attack')),
    ('escoffier', 'normal_attack_3_hit_2', ('combat1', 'param4', 'none', 'attack')),
    ('escoffier', 'charged_attack', ('combat1', 'param5', 'none', 'attack')),
    ('escoffier', 'plunge_collision', ('combat1', 'param7', 'none', 'attack')),
    ('escoffier', 'low_plunge', ('combat1', 'param8', 'none', 'attack')),
    ('escoffier', 'high_plunge', ('combat1', 'param9', 'none', 'attack')),
    ('escoffier', 'skill_initial', ('combat2', 'param1', 'ice', 'attack')),
    ('escoffier', 'skill_tick', ('combat2', 'param2', 'ice', 'attack')),
    ('escoffier', 'arkhe', ('combat2', 'param4', 'ice', 'attack')),
    ('escoffier', 'burst', ('combat3', 'param1', 'ice', 'attack')),
]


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


def test_damage_and_cast_interfaces_share_one_character_module():
    from gi_simulator import Skill, SkillAction
    assert isinstance(escoffier.burst(), Skill)
    assert isinstance(escoffier.skill_tick(), Skill)
    assert isinstance(escoffier.cast_burst(), SkillAction)
    assert isinstance(escoffier.cast_skill(), SkillAction)
    assert isinstance(escoffier.cast_skill_tick(), SkillAction)
    assert isinstance(escoffier.recovery_tick(), SkillAction)


def test_handwritten_character_validates_downloaded_data():
    from gi_simulator.asset_paths import genshindb_directory
    escoffier.validate_data(genshindb_directory())


def test_data_reader_handles_another_character_and_rejects_missing_label(tmp_path):
    from gi_simulator.data.skill_data import read_damage_skill

    (tmp_path / 'stats').mkdir()
    (tmp_path / 'ChineseSimplified/talents').mkdir(parents=True)
    (tmp_path / 'stats/talents.json').write_text(json.dumps({
        'test_character': {'combat3': {'param1': [2.5] * 15}},
    }), encoding='utf-8')
    (tmp_path / 'ChineseSimplified/talents/test_character.json').write_text(json.dumps({
        'combat3': {'name': 'Upstream Burst', 'attributes': {'labels': ['Damage|{param1:F1P}']}},
    }), encoding='utf-8')
    skill = read_damage_skill('test_character', ('combat3', 'param1', 'ice', 'attack'), directory=tmp_path)
    assert skill.name == 'Upstream Burst · Damage'
    assert skill.multiplier == 2.5
    with pytest.raises(ValueError, match='Expected one upstream label'):
        read_damage_skill('test_character', ('combat3', 'param2', 'ice', 'attack'), directory=tmp_path)
