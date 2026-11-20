"""按帧战斗与 gcsim 对照后修正的时序：切人耗时、冻霜芭菲飞行、芙宁娜沙龙扣血与气氛值、停不了的圆舞。"""
from gi_simulator import ActionCommand, BattleRequest, PartyMember, Rotation, Swap, Wait, load_character, simulate_battle

FURINA, ESCOFFIER, SKIRK, CITLALI = 10000089, 10000112, 10000114, 10000107


def battle(members, steps, **options):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character(key)) for key in members],
        rotations=[Rotation(steps=steps)], log_mode='full', damage_mode='expected', **options))


def act(action, actor=None):
    return ActionCommand(action=action, actor=actor)


def test_previous_member_stays_active_during_swap_delay():
    out = battle(['furina', 'escoffier'], [act('skill'), Swap(actor='escoffier'), act('skill')])
    assert out.completed, out.error
    swap = next(e for e in out.logs if e.kind == 'swap')
    start = next(e.frame for e in out.logs if e.kind == 'action_start' and e.actor == ESCOFFIER)
    # 切人耗时 12 帧结束时才换人，新角色在同一帧开始行动。
    assert swap.frame == start
    skill_end = next(e.frame for e in out.logs if e.kind == 'action_end' and e.actor == FURINA)
    assert swap.frame - skill_end == 12


def test_frosty_parfait_lands_five_frames_after_each_tick():
    out = battle(['escoffier'], [act('skill'), Wait(frames=300)])
    ticks = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill_tick']
    hits = [e.frame for e in out.logs if e.kind == 'damage' and e.details['action'] == 'skill_tick']
    assert hits == [t + 5 for t in ticks[:len(hits)]] and hits


def salon(out, key):
    return [e.frame for e in out.logs if e.kind == 'action_start' and e.details.get('action') == key]


def test_salon_drains_at_launch_and_skips_bursting_active_member():
    out = battle(['furina', 'escoffier', 'skirk', 'citlali'], [act('skill'), act('burst'), Wait(frames=200)])
    assert out.completed, out.error
    launches = salon(out, 'chevalmarin')
    hits = [e.frame for e in out.logs if e.kind == 'damage' and e.details['action'] == 'chevalmarin']
    assert hits[0] - launches[0] == 20
    drains = [e for e in out.logs if e.kind == 'health' and e.details['reason'] == 'drain']
    first = [e.details['target_id'] for e in drains if e.frame == launches[0]]
    # 首次发动时芙宁娜正在施放元素爆发：她不扣血，其余三人扣血。
    assert sorted(first) == sorted([ESCOFFIER, SKIRK, CITLALI])


def test_fanfare_gains_are_delayed_and_batched():
    out = battle(['furina', 'escoffier', 'skirk', 'citlali'], [act('skill'), act('burst'), Wait(frames=400)])
    drains = sorted({e.frame for e in out.logs if e.kind == 'health' and e.details['reason'] == 'drain'})
    gains = sorted({e.frame for e in out.logs if e.kind == 'mechanism'
                    and e.details['trace']['mechanism_id'] == 'character:furina.fanfare_gain'
                    and e.details['trace']['status'] == 'triggered'})
    window = [f for f in drains if f > 164]  # 普世欢腾在爆发命中（第 164 帧左右）后开启
    assert gains and gains[0] == window[0] + 6
    # 每次结算都在某次扣血的 6 帧之后，或在前一个合并窗口结束时。
    assert all(any(g - d in (6,) or 0 < g - d <= 35 for d in window) for g in gains)


def test_endless_waltz_keeps_two_second_cadence_while_refreshed():
    out = battle(['escoffier', 'furina'], [act('skill'), act('burst'), Swap(actor='furina'), act('skill'),
                                           Swap(actor='escoffier'), Wait(frames=900)])
    assert out.completed, out.error
    starts = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'passive_tick']
    assert len(starts) >= 2 and all(b - a == 120 for a, b in zip(starts, starts[1:]))
