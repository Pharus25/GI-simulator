"""帧表锁面板帧（ActionTiming.snapshot_frame / hit_snapshot_frames）：以迪卢克爆发为例。

黎明施放时（effect_frame=0 的施放效果）获得火元素附魔与突破四的火伤加成；帧表默认第 100 帧锁面板（含加成），
改为第 0 帧时在施放效果生效前冻结，各段不含该加成。"""
import pytest

from gi_simulator import ActionCommand, ActionTiming, BattleRequest, PartyMember, Rotation, Wait, simulate_battle
from gi_simulator.battle.timing import load_battle_timings, shift_snapshot
from gi_simulator.data import load_character
from gi_simulator.skills.diluc.definition import CHARACTER_ID as ID


def battle(profile=None):
    r = BattleRequest(party=[PartyMember(character=load_character('diluc')),
                             PartyMember(character=load_character('xingqiu'))],
                      rotations=[Rotation(steps=[ActionCommand(action='burst'), Wait(frames=220)])],
                      log_mode='full', timing_profile=profile or {})
    out = simulate_battle(r)
    assert out.completed, out.error
    return out


def burst_hits(out):
    return [e for e in out.logs if e.kind == 'damage' and e.actor == ID and '黎明' in e.details['skill']]


def bonus(hit):
    return hit.details['breakdown']['damage_bonus_multiplier']


def snapshots(out):
    return [e for e in out.logs if e.kind == 'stat_snapshot' and e.actor == ID]


def test_builtin_snapshot_frame_freezes_once_before_hits():
    out = battle()
    start = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst')
    assert load_battle_timings().actions['diluc.burst'].snapshot_frame == 100
    snaps = snapshots(out)
    assert [e.frame - start for e in snaps] == [100]
    assert snaps[0].details['hits'] == list(range(len(burst_hits(out))))


def test_snapshot_before_cast_effects_excludes_them():
    live = burst_hits(battle())
    early = burst_hits(battle({'diluc.burst': ActionTiming(snapshot_frame=0)}))
    assert len(live) == len(early)
    assert all(bonus(a) - bonus(b) == pytest.approx(.2) for a, b in zip(live, early))


@pytest.mark.parametrize('frame', [0, 20])
def test_snapshot_before_effect_frame_freezes_at_its_own_frame(frame):
    # 锁面板帧早于 effect_frame 时不推迟到 effect_frame（gcsim 在动作函数里直接 Snapshot，如琴的爆发）。
    out = battle({'diluc.burst': ActionTiming(effect_frame=30, snapshot_frame=frame)})
    start = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst')
    snaps = snapshots(out)
    assert [e.frame - start for e in snaps] == [frame]
    assert snaps[0].details['hits'] == list(range(len(burst_hits(out))))
    assert all(bonus(a) - bonus(b) == pytest.approx(.2) for a, b in zip(burst_hits(battle()), burst_hits(out)))


def test_per_hit_snapshot_frames_override_the_default():
    out = battle({'diluc.burst': ActionTiming(hit_snapshot_frames={0: 0})})
    hits = burst_hits(out)
    live = burst_hits(battle())
    assert bonus(live[0]) - bonus(hits[0]) == pytest.approx(.2)
    assert [bonus(h) for h in hits[1:]] == pytest.approx([bonus(h) for h in live[1:]])
    assert [e.details['hits'] for e in snapshots(out)] == [[0], list(range(1, len(hits)))]


def test_snapshot_not_before_hit_reads_live_and_follows_same_frame_hit():
    # 第 101 帧锁面板：首段（第 101 帧）按命中时读取；其余段的冻结排在同帧首段命中之后。
    out = battle({'diluc.burst': ActionTiming(snapshot_frame=101)})
    hits = burst_hits(out)
    snap = snapshots(out)
    assert len(snap) == 1 and snap[0].details['hits'] == list(range(1, len(hits)))
    assert snap[0].frame == hits[0].frame and snap[0].sequence > hits[0].sequence


def test_shift_snapshot_moves_frames_and_clamps_at_zero():
    timing = ActionTiming(snapshot_frame=10, hit_snapshot_frames={1: 3})
    shift_snapshot(timing, -5)
    assert timing.snapshot_frame == 5 and timing.hit_snapshot_frames == {1: 0}


def test_hit_snapshot_index_must_exist():
    from gi_simulator.battle.timing import resolve_timing
    with pytest.raises(ValueError, match='hit_snapshot_frames'):
        resolve_timing('diluc', 'skill', {'diluc.skill': ActionTiming(hit_snapshot_frames={5: 0})})
