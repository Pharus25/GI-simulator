"""User configuration compiles to the same scheduler as explicit battle commands."""
import json

import pytest

from gi_simulator import (
    ActionCommand, BattleRequest, BattleResult, Rotation, Swap, Wait,
    artifacts_from_stats, load_battle_config, run_battle_config, simulate_battle,
)
from gi_simulator.models.battle_config import SequenceConfig
from gi_simulator.battle.timing import load_battle_timings


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding='utf-8')


def config_files(tmp_path, steps=None, *, party=None, rotations=None, team_options=None, **run_options):
    folder = tmp_path / 'inputs'
    team = {'party': party or [{'character': 'escoffier'}], **(team_options or {})}
    sequence = {'rotations': rotations or [{'steps': steps or [
        {'actor': 'escoffier', 'actions': ['normal']}
    ]}]}
    write_json(folder / 'team.json', team)
    write_json(folder / 'sequence.json', sequence)
    run = tmp_path / 'run' / 'settings.json'
    write_json(run, {'team': '../inputs/team.json', 'sequence': '../inputs/sequence.json', **run_options})
    return run


def test_paths_defaults_and_input_units(tmp_path, monkeypatch):
    run = config_files(tmp_path, team_options={'enemy': {'level': 100, 'resistance': 25}},
                       party=[{'character': {'id': 'escoffier', 'level': 80, 'ascension': 6},
                               'buffs': [{'name': 'test', 'crit_rate': 20}]}])
    monkeypatch.chdir(tmp_path.parent)
    request = load_battle_config(run)
    assert request.enemy.resistance == .25
    assert request.party[0].buffs[0].crit_rate == .2
    assert request.party[0].character.level == 80
    assert request.seed == 0 and request.detailed_log
    assert len(request.rotations[0].steps) == 1  # No opening swap to the active member.
    assert request.rotations[0].steps[0].level == 10
    assert str((tmp_path / 'inputs/sequence.json').resolve()) in next(iter(request.source_paths.values()))


def test_team_file_passes_explicit_reaction_context(tmp_path):
    run = config_files(tmp_path, team_options={'reaction_context': {
        'enabled_variants': ['lunar_charged'], 'moonsign_level': 2, 'verdant_dew': 1}})
    request = load_battle_config(run)
    assert {r.value for r in request.reaction_context.enabled_variants} == {'lunar_charged'}
    assert request.reaction_context.moonsign_level == 2
    assert request.reaction_context.verdant_dew == 1


def test_artifact_input_modes_produce_the_same_battle_and_roundtrip(tmp_path):
    mains = {'sands': 'attack_percent', 'goblet': 'cryo_damage_bonus', 'circlet': 'crit_damage'}
    subs = {'attack_percent': 49.55, 'crit_rate': 33.05, 'crit_damage': 66.05}
    manual = artifacts_from_stats(main_stats=mains, substats=subs, sets={'goldentroupe': 4})
    inputs = [
        {'mode': 'rolls', 'main_stats': mains, 'total_rolls': 30,
         'effective_stats': list(subs), 'weights': {'crit_rate': 1}},
        {'mode': 'totals', 'total_stats': {
            'flat_hp': 4780, 'flat_attack': 311, 'attack_percent': 96.15,
            'cryo_damage_bonus': 46.6, 'crit_rate': 33.05, 'crit_damage': 128.25}},
        {'mode': 'manual', 'main_stats': mains, 'substats': subs},
        manual.model_dump(),
    ]
    results = []
    for artifacts in inputs:
        run = config_files(tmp_path, [{'actor': 'escoffier', 'actions': ['skill', 'burst']}],
                           party=[{'character': 'escoffier', 'weapon': 'symphonistofscents',
                                   'artifacts': {**artifacts, 'sets': {'goldentroupe': 4}}}])
        request = load_battle_config(run)
        restored = BattleRequest.model_validate_json(request.model_dump_json())
        assert restored.party[0].artifacts == request.party[0].artifacts
        result = simulate_battle(restored)
        assert result.completed, result.error
        results.append(result)
    assert all(result.model_dump() == results[0].model_dump() for result in results)


@pytest.mark.parametrize('artifacts', [
    {'mode': 'rolls', 'main_stats': {}, 'total_rolls': 30},
    {'mode': 'rolls', 'main_stats': {}, 'effective_stats': ['crit_rate'], 'total_rolls': 30, 'typo': 1},
    {'mode': 'totals', 'total_stats': {'crit_rate': 30}, 'main_stats': {}},
    {'mode': 'totals', 'total_stats': {'crit_rate': 30}, 'substats': {'crit_rate': 10}},
    {'mode': 'pieces', 'pieces': []},
    {'mode': 'pieces', 'pieces': [{'slot': 'flower', 'main_stat': 'flat_hp', 'main_value': 4780,
                                  'substats': {'crit_rate': 3.9}}], 'substats': {'crit_rate': 30}},
])
def test_invalid_artifact_input_reports_team_filename(tmp_path, artifacts):
    run = config_files(tmp_path, party=[{'character': 'escoffier', 'artifacts': artifacts}])
    with pytest.raises(ValueError, match='team.json'):
        load_battle_config(run)


def test_talent_mapping_and_wait_rounding(tmp_path):
    run = config_files(tmp_path, [
        {'actor': 'skirk', 'actions': ['normal', 'normal_attack_2', 'charged_attack', 'high_plunge',
                                     'skill', 'skill_hold', 'burst', 'burst_extinction', 'dash']},
        {'wait_seconds': .025},
    ], party=[{'character': 'skirk', 'constellation': 6,
               'talents': {'normal': 6, 'skill': 7, 'burst': 8}}])
    steps = load_battle_config(run).rotations[0].steps
    assert [step.level for step in steps[:-1]] == [6, 6, 6, 6, 7, 7, 8, 8, 6]
    assert steps[-1].frames == 2


def test_pick_up_crystallize_step_and_team_option(tmp_path):
    from gi_simulator import PickUpCrystallize
    run = config_files(tmp_path, [{'actor': 'escoffier', 'actions': ['normal']}, {'pick_up_crystallize': 'hydro'}],
                       team_options={'auto_crystallize_pickup': True})
    request = load_battle_config(run)
    assert request.auto_crystallize_pickup
    assert request.rotations[0].steps[1] == PickUpCrystallize(element='hydro')
    assert simulate_battle(request).completed


def test_simple_schema_serializes_only_authoring_fields():
    raw = {'rotations': [{'steps': [{'actor': 'furina', 'actions': ['skill']}]}]}
    data = SequenceConfig.model_validate(raw).model_dump_json()
    for field in ('timing', 'hit_frames', 'start_frame', 'total_frames', 'level'):
        assert field not in data


@pytest.mark.parametrize('step', [
    {'actor': 'escoffier', 'actions': ['normal'], 'timing': {}},
    {'actor': 'escoffier', 'actions': []},
    {'wait_seconds': -1},
    {'repeat': 0, 'steps': [{'wait_seconds': 1}]},
])
def test_invalid_sequence_fields_include_filename(tmp_path, step):
    run = config_files(tmp_path, [step])
    with pytest.raises(ValueError, match='sequence.json'):
        load_battle_config(run)


def test_missing_file_and_unknown_run_field(tmp_path):
    run = config_files(tmp_path, unexpected=True)
    with pytest.raises(ValueError, match='unexpected'):
        load_battle_config(run)
    run = config_files(tmp_path)
    (tmp_path / 'inputs/team.json').unlink()
    with pytest.raises(ValueError, match='team.json'):
        load_battle_config(run)


@pytest.mark.parametrize(('step', 'message'), [
    ({'actor': 'furina', 'actions': ['skill']}, 'does not belong'),
    ({'actor': 'escoffier', 'actions': ['invalid']}, 'Unsupported action'),
])
def test_bad_actor_or_action_locates_original_step(tmp_path, step, message):
    with pytest.raises(ValueError, match=message) as error:
        load_battle_config(config_files(tmp_path, [step]))
    assert '/rotations/0/repeat[0]/steps/0' in str(error.value)


def test_expansion_is_bounded(tmp_path):
    run = config_files(tmp_path, [{'repeat': 10000, 'steps': [{'wait_seconds': 0}]}], max_events=8)
    with pytest.raises(ValueError, match='expanded sequence exceeds max_events'):
        load_battle_config(run)


def test_auto_swaps_match_explicit_across_repeats_and_rounds(tmp_path):
    artifacts = artifacts_from_stats(
        main_stats={'sands': 'attack_percent', 'goblet': 'cryo_damage_bonus', 'circlet': 'crit_rate'},
        substats={}, sets={'goldentroupe': 4},
    )
    party = [{'character': 'furina', 'weapon': 'favoniussword'},
             {'character': 'escoffier', 'artifacts': artifacts.model_dump()}]
    rotations = [
        {'name': 'normals', 'repeat': 2, 'steps': [
            {'repeat': 2, 'steps': [
                {'actor': 'furina', 'actions': ['normal']},
                {'actor': 'escoffier', 'actions': ['normal']},
            ]},
        ]},
        {'name': 'background', 'steps': [
            {'actor': 'furina', 'actions': ['skill']},
            {'actor': 'escoffier', 'actions': ['skill']},
            {'wait_seconds': 5},
        ]},
    ]
    compiled = load_battle_config(config_files(tmp_path, party=party, rotations=rotations, seed=42))
    furina, escoffier = [member.character.id for member in compiled.party]
    normal_steps = [ActionCommand(action='normal'), Swap(actor=escoffier), ActionCommand(action='normal'),
                    Swap(actor=furina), ActionCommand(action='normal'), Swap(actor=escoffier), ActionCommand(action='normal')]
    manual = BattleRequest(party=compiled.party, seed=42, rotations=[
        Rotation(name='normals', steps=normal_steps),
        Rotation(name='normals', steps=[Swap(actor=furina), *normal_steps]),
        Rotation(name='background', steps=[Swap(actor=furina), ActionCommand(action='skill'),
                 Swap(actor=escoffier), ActionCommand(action='skill'), Wait(frames=300)]),
    ])
    before = compiled.model_dump_json()
    actual, expected = simulate_battle(compiled), simulate_battle(manual)
    assert actual.completed and expected.completed, (actual.error, expected.error)
    assert actual.total_damage == expected.total_damage
    assert actual.duration_frames == expected.duration_frames
    assert actual.final_state == expected.final_state
    assert actual.rotations == expected.rotations
    assert [(log.frame, log.actor, log.details) for log in actual.logs if log.kind == 'damage'] == [
        (log.frame, log.actor, log.details) for log in expected.logs if log.kind == 'damage'
    ]
    assert compiled.model_dump_json() == before
    assert Swap(actor=furina).frames == load_battle_timings().default_swap_frames
    # Source locations survive request serialization and replay too.
    replay = simulate_battle(BattleRequest.model_validate_json(before))
    assert replay.model_dump() == actual.model_dump()


def test_resource_failure_preserves_damage_and_source_location(tmp_path):
    run = config_files(tmp_path, [{'repeat': 2, 'steps': [
        {'actor': 'escoffier', 'actions': ['skill']}
    ]}])
    result = simulate_battle(load_battle_config(run))
    assert not result.completed and 'cooldown' in result.error
    assert result.total_damage > 0
    assert result.error_path.endswith('/steps/0/repeat[1]/steps/0/actions/0')
    run = config_files(tmp_path, [{'actor': 'escoffier', 'actions': ['burst']}],
                       team_options={'equipment_states': {'escoffier': {'energy': 0}}})
    result = simulate_battle(load_battle_config(run))
    assert not result.completed and 'energy' in result.error
    assert result.error_path.endswith('/steps/0/actions/0')


def test_missing_timing_points_to_maintained_data(tmp_path, monkeypatch):
    monkeypatch.delitem(load_battle_timings().actions, 'escoffier.skill')
    run = config_files(tmp_path, [{'actor': 'escoffier', 'actions': ['skill']}])
    result = simulate_battle(load_battle_config(run))
    assert not result.completed
    assert 'escoffier.skill' in result.error and 'gi_simulator/skills/escoffier/timings.json' in result.error
    assert result.error_path.endswith('/steps/0/actions/0')


def test_initial_active_member_and_special_resource_failure(tmp_path):
    run = config_files(tmp_path, [{'actor': 'skirk', 'actions': ['burst']}],
                       party=[{'character': 'escoffier'}, {'character': 'skirk'}],
                       team_options={'active_index': 1, 'character_states': {'skirk': {'subtlety': 0}}},
                       output='../results/failed.json')
    request = load_battle_config(run)
    assert isinstance(request.rotations[0].steps[0], ActionCommand)
    result = run_battle_config(run)
    assert not result.completed and '50' in result.error
    assert result.error_path.endswith('/steps/0/actions/0')
    output = (tmp_path / 'results/failed.json').read_text(encoding='utf-8')
    saved = BattleResult.model_validate_json(output)
    assert saved.model_dump() == result.model_dump()
    assert saved.error == result.error and saved.error_path is None
    assert 'error_path' not in json.loads(output)
    assert 'sequence.json' not in output and '/steps/' not in output


@pytest.mark.parametrize('constellation', [0, 6])
def test_configured_talents_use_existing_constellation_progression(tmp_path, constellation):
    run = config_files(tmp_path, [{'actor': 'escoffier', 'actions': ['skill']}],
                       party=[{'character': 'escoffier', 'constellation': constellation,
                               'talents': {'skill': 7}}])
    compiled = load_battle_config(run)
    manual = BattleRequest(party=compiled.party,
                           rotations=[Rotation(steps=[ActionCommand(action='skill', level=7)])])
    actual, expected = simulate_battle(compiled), simulate_battle(manual)
    assert actual.completed and expected.completed
    assert actual.total_damage == expected.total_damage
    assert actual.final_state == expected.final_state


def test_outputs_seed_logging_and_validation_only(tmp_path, capsys):
    run = config_files(tmp_path, output='../results/result.json', seed=123)
    result = run_battle_config(run)
    assert result.completed
    output = (tmp_path / 'results/result.json').read_text(encoding='utf-8')
    assert BattleResult.model_validate_json(output).model_dump() == result.model_dump()
    assert 'error_path' not in json.loads(output)
    assert all('path' not in entry for entry in json.loads(output)['logs'])
    assert 'sequence.json' not in output and '/steps/' not in output
    output_before = (tmp_path / 'results/result.json').read_bytes()
    settings = json.loads(run.read_text())
    settings.update(validate_only=True, detailed_log=False)
    write_json(run, settings)
    validated = run_battle_config(run)
    assert validated.completed and not validated.logs
    assert validated.total_damage == result.total_damage
    assert validated.final_state == result.final_state
    assert (tmp_path / 'results/result.json').read_bytes() == output_before
    assert 'valid=True' in capsys.readouterr().out


def test_output_cannot_overwrite_inputs(tmp_path):
    run = config_files(tmp_path, output='../inputs/sequence.json')
    with pytest.raises(ValueError, match='output paths'):
        run_battle_config(run)


def test_attack_json_text_and_validate_only(tmp_path, capsys):
    run = config_files(tmp_path, output='../results/result.json',
                       text='../results/attacks.txt', log_mode='attacks', detailed_log=False,
                       party=[{'character': 'escoffier', 'buffs': [{'name': 'test attack', 'attack_percent': 20}]}])
    result = run_battle_config(run)
    assert result.completed and all(e.kind == 'damage' for e in result.logs)
    folder = tmp_path / 'results'
    paths = [folder / name for name in ('result.json', 'attacks.txt')]
    assert paths[1].read_text(encoding='utf-8') == result.format_attacks() + '\n'
    assert 'test attack' in paths[1].read_text(encoding='utf-8')
    assert '+20%' in result.format_attacks()
    assert BattleResult.model_validate_json(paths[0].read_text(encoding='utf-8')).model_dump() == result.model_dump()
    before = [path.read_bytes() for path in paths]
    settings = json.loads(run.read_text())
    settings['validate_only'] = True
    write_json(run, settings)
    validated = run_battle_config(run)
    assert validated.total_damage == result.total_damage
    assert [path.read_bytes() for path in paths] == before
    assert 'completed=True' in capsys.readouterr().out


@pytest.mark.parametrize('target', ['../inputs/team.json', '../inputs/sequence.json', 'settings.json', '../results/result.json'])
def test_text_output_obeys_existing_path_conflict_checks(tmp_path, target):
    run = config_files(tmp_path, output='../results/result.json', text=target)
    with pytest.raises(ValueError, match='output paths'):
        run_battle_config(run)


def test_script_main_without_arguments_and_failed_validation(tmp_path, monkeypatch, capsys):
    from scripts import run_battle
    run = config_files(tmp_path)
    monkeypatch.setattr(run_battle, 'CONFIG_PATH', run)
    monkeypatch.chdir(tmp_path)
    assert run_battle.main() == 0
    config_files(tmp_path, [{'actor': 'escoffier', 'actions': ['skill', 'skill']}], validate_only=True,
                 output='../results/unused.json')
    assert run_battle.main() == 1
    assert not (tmp_path / 'results/unused.json').exists()
    assert 'actions/1' in capsys.readouterr().out
    run.unlink()
    assert run_battle.main() == 2


SKILL_SCALED_HITS = [
    ('skirk', ['skill', 'normal', 'normal', 'normal', 'charged_attack'], None, '极恶技·闪'),
    ('mualani', ['skill', 'normal'], None, '鲨鲨撕咬'),
    ('mavuika', ['skill_hold', 'normal', 'normal'], None, '驰轮车普通攻击'),
    ('mavuika', ['burst', 'normal', 'normal'], {'mavuika': {'spirit': 100}}, '驰轮车普通攻击'),  # 未施放战技进入驰轮车
    ('varka', ['skill', 'normal', 'normal', 'charged_attack'], None, '狂飙突进'),
    ('alhaitham', ['skill', 'normal', 'normal', 'normal'], None, '光幕攻击'),  # 后台追加的光幕攻击
]


@pytest.mark.parametrize('character, actions, states, label', SKILL_SCALED_HITS)
def test_skill_scaled_hits_use_skill_talent_whatever_issues_them(tmp_path, character, actions, states, label):
    """普攻键位打出、或后台追加的战技倍率伤害按 ``talents.skill`` 取等级，与普攻等级无关。"""
    def hits(name, **talents):
        run = config_files(tmp_path / name, [{'actor': character, 'actions': actions}],
                           party=[{'character': character, 'talents': talents}],
                           team_options={'character_states': states} if states else None, damage_mode='expected')
        result = simulate_battle(load_battle_config(run))
        assert result.completed, result.error
        found = {key: value for key, value in result.damage_by_skill.items() if label in key}
        assert found
        return found

    reference = hits('reference', normal=10, skill=7)
    assert hits('low_normal', normal=1, skill=7) == reference
    assert all(hits('low_skill', normal=10, skill=6)[key] < value for key, value in reference.items())


def test_start_panels_saved_printed_and_roundtrip(tmp_path, capsys):
    run = config_files(tmp_path, output='result.json', party=[
        {'character': 'escoffier', 'buffs': [{'name': 'test', 'crit_rate': 20}]}])
    result = run_battle_config(run)
    panel = result.panels[10000112]
    # 基础暴击 5% + 突破 19.2% + 外部 20%；本元素伤害加成总是列出。
    assert panel['crit_rate'] == pytest.approx(.442)
    assert panel['cryo_damage_bonus'] == 0
    assert {'hp', 'attack', 'defense', 'elemental_mastery', 'energy_recharge', 'crit_damage'} <= panel.keys()
    assert '爱可菲：生命' in capsys.readouterr().out
    saved = BattleResult.model_validate_json((run.parent / 'result.json').read_text(encoding='utf-8'))
    assert saved.panels == result.panels
