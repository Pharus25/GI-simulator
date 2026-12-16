"""The scaffold generator yields importable packages that fail loudly until their rules exist."""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


# 上游角色、武器与套装迟早全部实现：在临时副本里删掉它们的包和注册，再由脚手架重新生成。
KEY = 'candace'
WEAPON = 'rainslasher'
ARTIFACT = 'adventurer'


def _remove_character(package: Path, key: str):
    shutil.rmtree(package / 'skills' / key)
    name = key.upper()
    catalog = package / 'catalog' / 'characters.py'
    text = re.sub(rf'^{name} = .*\n', '', catalog.read_text(encoding='utf-8'), flags=re.M)
    catalog.write_text(re.sub(rf', {name}\b', '', text), encoding='utf-8')
    builtins = package / 'extensions' / 'builtins.py'
    text = re.sub(rf'    register_character\(CharacterRegistration\.for_character\(\n        {name},\n.*?\n    \)\)\n', '',
                  builtins.read_text(encoding='utf-8'), flags=re.S)
    builtins.write_text(re.sub(rf', {name}\b', '', text), encoding='utf-8')
    assert name not in catalog.read_text(encoding='utf-8') + builtins.read_text(encoding='utf-8')


def _remove_equipment(package: Path, kind: str, key: str):
    # 共用机制包的武器没有同名目录，只删注册。
    shutil.rmtree(package / 'equipment' / f'{kind}s' / key, ignore_errors=True)
    builtins = package / 'extensions' / 'builtins.py'
    text, count = re.subn(rf"    register_equipment\(EquipmentRegistration\(\n        kind='{kind}', key='{key}',.*?\n    \)\)\n", '',
                          builtins.read_text(encoding='utf-8'), flags=re.S)
    assert count == 1
    builtins.write_text(text, encoding='utf-8')


GENERATE = [
    ['character', KEY, '--stateful', '--battle', '--register'],
    ['weapon', WEAPON, '--package', WEAPON, '--register'],
    ['artifact', 'adventurer', '--package', 'adventurer', '--register'],
]

PROBE = r'''
import json, sys
import gi_simulator
assert gi_simulator.__file__.startswith(sys.argv[1]), gi_simulator.__file__
from gi_simulator import ActionRequest, PartyMember, calculate_action, load_character, load_weapon
from gi_simulator.data.artifacts import read_artifact_set
from gi_simulator.data.paths import genshindb_directory
from gi_simulator.extensions.registry import character_registration, equipment_registration, resolve
from gi_simulator.skills.KEY.definition import DEFINITION
from gi_simulator.skills.KEY.mechanics import BASIC_ATTACKS

out = {}
registration = character_registration('KEY')
DEFINITION.validate_components(genshindb_directory())  # Every drafted component exists upstream.
out['components'] = sorted(DEFINITION.components)
out['basic_attacks'] = sorted(BASIC_ATTACKS)
out['energy_max'] = registration.energy_max
out['constellation_id'] = registration.constellation_id

def outcome(call):
    try:
        call()
        return 'ok'
    except NotImplementedError:
        return 'todo'

out['character_validation'] = outcome(lambda: resolve(registration.validate_data)(genshindb_directory()))
party = [PartyMember(character=load_character('KEY'))]
normal = calculate_action(ActionRequest(party=party, action=DEFINITION.action('normal_attack_1')))
out['normal_damage'] = normal.damages[0].non_critical
out['skill'] = outcome(lambda: calculate_action(ActionRequest(party=party, action=DEFINITION.action('skill'))))

out['weapon_loads'] = [load_weapon('rainslasher', refinement=r).refinement for r in range(1, 6)]
out['weapon_passive'] = outcome(lambda: resolve(equipment_registration('weapon:rainslasher').effect_loader)()
                                .collect_buffs(type('Context', (), {'weapon': load_weapon('rainslasher')})()))
out['artifact'] = outcome(lambda: read_artifact_set('adventurer'))
print(json.dumps(out, ensure_ascii=False))
'''


@pytest.fixture(scope='module')
def scaffold(tmp_path_factory):
    from gi_simulator.data.paths import assets_directory
    work = tmp_path_factory.mktemp('scaffold')
    shutil.copytree(ROOT / 'src', work / 'src', ignore=shutil.ignore_patterns('__pycache__', '*.egg-info'))
    _remove_character(work / 'src' / 'gi_simulator', KEY)
    _remove_equipment(work / 'src' / 'gi_simulator', 'weapon', WEAPON)
    _remove_equipment(work / 'src' / 'gi_simulator', 'artifact', ARTIFACT)
    (work / 'scripts').mkdir()
    shutil.copy(ROOT / 'scripts' / 'new_extension.py', work / 'scripts')
    (work / 'tests').mkdir()
    env = {**os.environ, 'GI_SIMULATOR_ASSETS': str(assets_directory()), 'PYTHONPATH': str(work / 'src')}
    outputs = [subprocess.run([sys.executable, str(work / 'scripts' / 'new_extension.py'), *args], cwd=work,
                              env=env, check=True, capture_output=True, text=True).stdout for args in GENERATE]
    probe = subprocess.run([sys.executable, '-c', PROBE.replace('KEY', KEY), str(work / 'src')], cwd=work, env=env,
                           capture_output=True, text=True)
    assert probe.returncode == 0, probe.stderr
    return work, outputs, json.loads(probe.stdout.strip().splitlines()[-1])


def test_generated_files_and_registration(scaffold):
    work, outputs, _ = scaffold
    package = work / 'src' / 'gi_simulator'
    assert {p.name for p in (package / 'skills' / KEY).glob('*.py')} == {
        '__init__.py', 'definition.py', 'actions.py', 'mechanics.py', 'hooks.py', 'validation.py',
        'models.py', 'battle.py'}
    # Relaxed layout: equipment without --stateful/--battle has no models.py, battle.py, hooks.py or buffs.py.
    assert {p.name for p in (package / 'equipment' / 'weapons' / 'rainslasher').glob('*.py')} == {
        '__init__.py', 'definition.py', 'validation.py', 'mechanics.py'}
    builtins = (package / 'extensions' / 'builtins.py').read_text(encoding='utf-8')
    assert "key='rainslasher'" in builtins and "key='adventurer'" in builtins
    assert f"{KEY.upper()} = CharacterIdentity('{KEY}'" in (package / 'catalog' / 'characters.py').read_text(encoding='utf-8')
    assert all((work / 'tests' / f'test_{key}.py').is_file() for key in (KEY, 'rainslasher',
                                                                         'adventurer'))
    assert '描述模板已生成' in outputs[1]


def test_upstream_data_is_prefilled(scaffold):
    _, _, probe = scaffold
    assert probe['energy_max'] in (40, 50, 60, 70, 80, 90) and probe['constellation_id'] > 0
    assert {'normal_attack_1', 'charged_attack', 'low_plunge', 'high_plunge'} <= set(probe['components'])
    # Only standard basic attacks are wired automatically; special attacks are left as TODO.
    assert all(key.startswith(('normal_attack_', 'charged_attack', 'plunge', 'low_', 'high_'))
               for key in probe['basic_attacks'])
    assert probe['normal_damage'] > 0
    assert probe['weapon_loads'] == [1, 2, 3, 4, 5]


def test_unfinished_rules_fail_loudly(scaffold):
    _, _, probe = scaffold
    assert probe['character_validation'] == 'todo'
    assert probe['skill'] == 'todo'
    assert probe['weapon_passive'] == 'todo'
    assert probe['artifact'] == 'todo'


def test_existing_package_is_not_overwritten(tmp_path):
    work = tmp_path
    shutil.copytree(ROOT / 'src', work / 'src', ignore=shutil.ignore_patterns('__pycache__', '*.egg-info'))
    (work / 'scripts').mkdir()
    shutil.copy(ROOT / 'scripts' / 'new_extension.py', work / 'scripts')
    run = subprocess.run([sys.executable, str(work / 'scripts' / 'new_extension.py'), 'character', 'skirk'],
                         cwd=work, capture_output=True, text=True)
    assert run.returncode != 0 and 'already exists' in run.stderr
