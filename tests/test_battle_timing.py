"""Packaged timing data and state-dependent selection."""
import json
from importlib.resources import files
from pathlib import Path

import pytest

from gi_simulator.battle.timing import body_type, load_battle_timings, resolve_timing
from gi_simulator.battle import timing as battle_timings
from gi_simulator import ActionCommand, BattleRequest, Rotation, Wait, simulate_battle
from gi_simulator.models.battle import ActionTiming, Swap
from gi_simulator.skills.furina.models import FurinaState


def copy_timings(tmp_path):
    """把全局参数与全部角色帧表复制到 tmp_path，布局与包内一致（供替换 ``files`` 的测试使用）。"""
    for name in ('battle_timings.json', 'traveler_timings.json'):
        (tmp_path / name).write_text(
            files('gi_simulator.data').joinpath(name).read_text(encoding='utf-8'), encoding='utf-8')
    for label, resource in battle_timings.character_timing_files():
        folder = tmp_path / label.split('/')[2]
        folder.mkdir()
        (folder / 'timings.json').write_text(resource.read_text(encoding='utf-8'), encoding='utf-8')
    return tmp_path


@pytest.fixture(autouse=True)
def isolated_timing_cache():
    load_battle_timings.cache_clear()
    yield
    load_battle_timings.cache_clear()


def test_packaged_timings_load_outside_repository(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    battle_timings.load_battle_timings.cache_clear()
    data = battle_timings.load_battle_timings()
    assert data.fps == 60
    assert Swap(actor='furina').frames == data.default_swap_frames == 12
    assert data.periods['escoffier.cold_storage'] == (148, 58.5)
    assert data.actions['skirk.burst_ruin'].hit_frames == [109, 111, 114, 125, 135, 158]
    assert data.actions['vodyanitsa.skill'].provisional is False
    assert data.actions['vodyanitsa.low_plunge'].provisional
    # 目录名与角色键不同（ayaka → kamisatoayaka）；周期键是完整效果 ID。
    assert data.sources['kamisatoayaka'] == 'gi_simulator/skills/ayaka/timings.json'
    assert 'kamisatoayaka.skill' in data.actions and 'kazuha.field' in data.periods
    assert data.coordinated_delays['tartaglia.melee'] == {'xingqiu': 12}


def test_character_timing_files_match_registrations():
    """每个帧表文件都属于在同一目录实现的已注册角色。"""
    from gi_simulator.extensions.registry import characters
    registered = characters()
    for label, resource in battle_timings.character_timing_files():
        char = json.loads(resource.read_text(encoding='utf-8'))['character']
        assert char in registered, label
        registration = registered[char]
        module = (registration.definition_loader or registration.action_loader).split(':')[0]
        assert module.split('.')[2] == label.split('/')[2], label


def test_duplicate_character_or_period_is_rejected(tmp_path, monkeypatch):
    copy_timings(tmp_path)
    monkeypatch.setattr(battle_timings, 'files', lambda package: tmp_path)
    (tmp_path / 'zzz').mkdir()
    (tmp_path / 'zzz' / 'timings.json').write_text(json.dumps({'character': 'furina'}), encoding='utf-8')
    with pytest.raises(ValueError, match='zzz/timings.json.*furina already has timings in gi_simulator/skills/furina'):
        load_battle_timings()
    (tmp_path / 'zzz' / 'timings.json').write_text(
        json.dumps({'character': 'zzz', 'periods': {'kazuha.field': [1, 1]}}), encoding='utf-8')
    with pytest.raises(ValueError, match='period kazuha.field is defined twice'):
        load_battle_timings()


@pytest.mark.parametrize('field,value', [
    ('hit_frames', [20, 10]),
    ('duration_frames', -1),
    ('periodic_interval_frames', 0),
])
def test_invalid_timing_json_identifies_record(tmp_path, monkeypatch, field, value):
    path = copy_timings(tmp_path) / 'escoffier' / 'timings.json'
    valid = path.read_text(encoding='utf-8')
    raw = json.loads(valid)
    raw['actions']['skill'][field] = value
    path.write_text(json.dumps(raw), encoding='utf-8')
    monkeypatch.setattr(battle_timings, 'files', lambda package: tmp_path)
    with pytest.raises(ValueError, match='gi_simulator/skills/escoffier/timings.json') as error:
        resolve_timing('escoffier', 'skill', {})
    assert 'actions.skill' in str(error.value)
    assert load_battle_timings.cache_info().currsize == 0
    path.write_text(valid, encoding='utf-8')
    assert resolve_timing('escoffier', 'skill', {})[0].duration_frames > 0


def test_movement_variants_and_overrides_are_isolated():
    assert resolve_timing('furina', 'dash', {})[0].duration_frames == 20
    assert resolve_timing('skirk', 'dash', {})[0].duration_frames == 11
    assert resolve_timing('skirk', 'jump', {})[0].duration_frames == 31
    state = FurinaState(alignment='pneuma')
    original = load_battle_timings().actions['furina.skill_pneuma'].model_dump()
    selected, origins = resolve_timing('furina', 'skill', {}, state=state,
                                       instance=ActionTiming(duration_frames=65))
    assert selected.duration_frames == 65
    assert origins['duration_frames'] == 'instance'
    assert selected.hit_frames == [] and selected.cooldown_start_frame == 10
    selected.hit_frames.append(12)
    assert load_battle_timings().actions['furina.skill_pneuma'].model_dump() == original
    assert resolve_timing('furina', 'skill', {}, state=state)[0].duration_frames == 57
    assert resolve_timing('furina', 'skill', {})[0].hit_frames == [18]


# gcsim stam.go：体型 → (冲刺, 冲刺接跳跃, 跳跃, 冲刺后的跳跃)
BODY_MOVEMENT = {
    'xingqiu': ('BODY_BOY', 21, 2, 31, 34),
    'furina': ('BODY_GIRL', 20, 4, 31, 34),
    'neuvillette': ('BODY_MALE', 19, 3, 28, 37),
    'mavuika': ('BODY_LADY', 22, 3, 32, 37),
    'nahida': ('BODY_LOLI', 21, 4, 29, 37),
}


@pytest.mark.parametrize('char', BODY_MOVEMENT)
def test_dash_and_jump_follow_gcsim_body_type(char):
    body, dash, dash_jump, jump, jump_after_dash = BODY_MOVEMENT[char]
    assert body_type(char) == body
    timing = resolve_timing(char, 'dash', {})[0]
    assert timing.duration_frames == dash and timing.transition_frames == {'jump': dash_jump}
    assert resolve_timing(char, 'jump', {})[0].duration_frames == jump
    assert resolve_timing(char, 'jump', {}, after_dash=True)[0].duration_frames == jump_after_dash


def test_character_movement_entries_and_unknown_body_fallback():
    # 塔塔利亚的冲刺按 gcsim 专属帧（19 帧，接战技 3 帧），不按体型。
    timing = resolve_timing('tartaglia', 'dash', {})[0]
    assert timing.duration_frames == 19 and timing.transition_frames == {'skill': 3}
    assert battle_timings.movement_timing('no_such_character', 'dash').duration_frames == 20
    assert battle_timings.movement_timing('no_such_character', 'jump').duration_frames == 30
    assert battle_timings.movement_timing('no_such_character', 'jump', after_dash=True).duration_frames == 37


def test_jump_directly_after_dash_is_longer():
    """gcsim 按 Player.LastAction 判断：冲刺后直接跳跃 34 帧（少女），中间切人则按普通跳跃。"""
    def starts(steps):
        out = simulate_battle(BattleRequest(party=[dict(character='furina'), dict(character='xingqiu')],
                                            rotations=[Rotation(steps=steps + [Wait(frames=1)])]))
        assert out.completed, out.error
        return [(e.details['action'], e.frame) for e in out.logs if e.kind == 'action_start']
    jump = ActionCommand(action='jump')
    assert starts([ActionCommand(action='dash'), jump, jump]) == [('dash', 0), ('jump', 4), ('jump', 38)]
    swapped = starts([ActionCommand(action='dash'), Swap(actor='xingqiu'), Swap(actor='furina'), jump, jump])
    jumps = [frame for action, frame in swapped if action == 'jump']
    assert jumps[1] - jumps[0] == 31


def test_first_use_reads_once_and_reuses_cache(monkeypatch):
    read_text = Path.read_text
    reads = []

    def counted_read(path, *args, **kwargs):
        if path.name == 'battle_timings.json':
            reads.append(path)
        return read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, 'read_text', counted_read)
    assert not reads
    resolve_timing('furina', 'dash', {})
    assert len(reads) == 1
    Swap(actor='furina')
    resolve_timing('skirk', 'jump', {})
    load_battle_timings()
    assert len(reads) == 1


def test_explicit_swap_frames_does_not_load_data(monkeypatch):
    def forbidden_files(package):
        pytest.fail('Explicit swap frames must not load timing data')

    monkeypatch.setattr(battle_timings, 'files', forbidden_files)
    assert Swap(actor='furina', frames=7).frames == 7
    assert load_battle_timings.cache_info().currsize == 0


@pytest.mark.parametrize('contents', [None, '{invalid json'])
def test_unreadable_data_can_be_repaired_without_clearing_cache(tmp_path, monkeypatch, contents):
    path = copy_timings(tmp_path) / 'battle_timings.json'
    valid = path.read_text(encoding='utf-8')
    path.unlink()
    if contents is not None:
        path.write_text(contents, encoding='utf-8')
    monkeypatch.setattr(battle_timings, 'files', lambda package: tmp_path)
    assert Swap(actor='furina', frames=7).frames == 7
    with pytest.raises(ValueError, match='Cannot load gi_simulator/data/battle_timings.json'):
        Swap(actor='furina')
    assert load_battle_timings.cache_info().currsize == 0
    path.write_text(valid, encoding='utf-8')
    assert Swap(actor='furina').frames == 12


def test_cache_clear_refreshes_actions_periods_and_new_swaps(tmp_path, monkeypatch):
    from gi_simulator import ActionCommand, BattleRequest, Rotation, Wait, simulate_battle

    copy_timings(tmp_path)
    settings_path, furina_path, escoffier_path = (tmp_path / 'battle_timings.json', tmp_path / 'furina' / 'timings.json',
                                                  tmp_path / 'escoffier' / 'timings.json')
    settings, furina, escoffier = (json.loads(p.read_text(encoding='utf-8'))
                                   for p in (settings_path, furina_path, escoffier_path))
    monkeypatch.setattr(battle_timings, 'files', lambda package: tmp_path)

    def first_period():
        result = simulate_battle(BattleRequest(
            party=[dict(character='escoffier', constellation=0)],
            rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=300)])],
        ))
        assert result.completed, result.error
        return next(entry.details for entry in result.logs
                    if entry.kind == 'summon' and entry.details['effect'] == 'escoffier.cold_storage')

    old_swap = Swap(actor='furina')
    old_timing, _ = resolve_timing('furina', 'dash', {})
    before = first_period()
    assert (before['first_frame'], before['interval']) == (148, 58.5)
    settings['default_swap_frames'] = 18
    furina['actions']['dash'] = {'duration_frames': 45, 'hit_frames': [], 'persist_hits': True}
    escoffier['periods']['escoffier.cold_storage'] = [200, 70]
    for path, raw in ((settings_path, settings), (furina_path, furina), (escoffier_path, escoffier)):
        path.write_text(json.dumps(raw), encoding='utf-8')

    # Editing the resource does not invalidate the cache automatically.
    assert Swap(actor='furina').frames == 12
    assert resolve_timing('furina', 'dash', {})[0].duration_frames == 20
    assert first_period()['first_frame'] == 148
    load_battle_timings.cache_clear()
    assert Swap(actor='furina').frames == 18
    assert resolve_timing('furina', 'dash', {})[0].duration_frames == 45
    after = first_period()
    assert (after['first_frame'], after['interval']) == (200, 70)
    assert old_swap.frames == 12
    assert old_timing.duration_frames == 20
