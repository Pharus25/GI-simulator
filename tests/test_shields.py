"""护盾系统：登记、覆盖、到期、受击吸收（gcsim shield.Tmpl / Handler.OnDamage）、击破事件与角色的护盾反应。"""
import pytest

from gi_simulator import (ActionCommand, BattleRequest, PartyMember, Rotation, ShieldEvent, Swap, Wait, load_character,
                          simulate_battle)
from gi_simulator.models.battle import ScheduledEvent

NICOLE, XINGQIU, ZHONGLI, BAIZHU, CITLALI, BENNETT = 10000131, 10000025, 10000030, 10000082, 10000107, 10000032


def battle(names, steps, *, cons=None, events=(), resonance=True):
    cons = cons or {}
    party = [PartyMember(character=load_character(n), constellation=cons.get(n, 0)) for n in names]
    r = BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full', damage_mode='expected',
                      external_events=list(events), elemental_resonance=resonance)
    out = simulate_battle(r)
    assert out.completed, out.error
    return out


def act(action, **kwargs):
    return ActionCommand(action=action, **kwargs)


def logs(out, kind):
    return [e for e in out.logs if e.kind == kind]


def hit(damage, element=None):
    return act('normal', incoming_damage=damage, incoming_element=element)


def test_nicole_shield_absorbs_with_element_multiplier_and_breaks():
    out = battle(['nicole', 'xingqiu'], [act('skill'), hit(100), hit(100, 'pyro'), Wait(frames=10)])
    shield, = logs(out, 'shield')
    assert shield.details['element'] == 'pyro' and shield.details['protects'] == 'active'
    hp = shield.details['absorption']
    first, second = logs(out, 'shield_damage')
    # 物理伤害按 100% 抵挡；火元素伤害按 250% 抵挡。护盾按伤害占可抵挡量的比例减少。
    assert first.details['current_hp'] == pytest.approx(hp - hp * 100 / hp)
    left = first.details['current_hp']
    assert second.details['current_hp'] == pytest.approx(left - left * 100 / (left * 2.5))
    assert not logs(out, 'shield_end')
    # 未溢出的伤害不扣血。
    assert not [e for e in logs(out, 'health') if e.details.get('reason') == 'damage']


def test_overflow_damage_breaks_shield_and_reports_end():
    out = battle(['nicole', 'xingqiu'], [act('skill'), hit(1e6), Wait(frames=10)])
    hp = logs(out, 'shield')[0].details['absorption']
    damage, = logs(out, 'shield_damage')
    assert damage.details['current_hp'] == 0
    assert damage.details['damage_after_shield'] == pytest.approx(1e6 - hp)
    end, = logs(out, 'shield_end')
    assert end.details['reason'] == 'broken' and end.details['key'] == f'character:{NICOLE}'
    health, = [e for e in logs(out, 'health') if e.details.get('reason') == 'damage']
    assert health.details['theoretical'] == pytest.approx(1e6 - hp)
    assert any(e.kind == 'reaction_event' and e.details['event']['kind'] == 'shield_end' for e in out.logs)


def test_recast_overwrites_without_end_event_and_expiry_ends_shield():
    out = battle(['nicole', 'xingqiu'], [act('skill'), Wait(frames=1000), act('skill'), Wait(frames=1300)])
    first, second = logs(out, 'shield')
    assert not first.details['overwrite'] and second.details['overwrite']
    end, = logs(out, 'shield_end')
    assert end.details['reason'] == 'expired' and end.frame == second.details['expires']


def test_active_shield_follows_swaps_and_target_shield_protects_only_its_target():
    target = ShieldEvent(source_id=XINGQIU, target_id=XINGQIU, protects='target', element='hydro',
                         absorption=1000, duration=10, key='test.target')
    out = battle(['nicole', 'xingqiu'], [Wait(frames=5), hit(10), Swap(actor='xingqiu'), hit(10), Wait(frames=5)],
                 events=[ScheduledEvent(frame=1, event=target)])
    # 尼可受击时护盾不保护她；切到行秋后受击被吸收。
    damage, = logs(out, 'shield_damage')
    assert damage.details['key'] == 'test.target'
    assert [e.actor for e in logs(out, 'health') if e.details.get('reason') == 'damage'] == [NICOLE]


def test_shield_strength_and_geo_absorption_multiplier():
    # 钟离 + 三名岩元素以外的角色：无坚定之岩；玉璋护盾为岩元素护盾，对物理伤害也按 150% 抵挡。
    out = battle(['zhongli', 'xingqiu'], [act('skill_hold'), hit(100), Wait(frames=10)])
    shield, = logs(out, 'shield')
    damage, = logs(out, 'shield_damage')
    hp = shield.details['absorption']
    assert damage.details['current_hp'] == pytest.approx(hp - 100 / 1.5)
    assert damage.details['shield_strength'] == 0


def test_multiple_shields_all_take_damage_and_least_overflow_is_taken():
    weak = ShieldEvent(source_id=XINGQIU, absorption=10, duration=10, key='test.weak')
    strong = ShieldEvent(source_id=XINGQIU, absorption=50, duration=10, key='test.strong')
    out = battle(['nicole', 'xingqiu'], [Wait(frames=5), hit(30), Wait(frames=5)],
                 events=[ScheduledEvent(frame=1, event=weak), ScheduledEvent(frame=1, event=strong)])
    assert {e.details['key']: e.details['current_hp'] for e in logs(out, 'shield_damage')} == pytest.approx(
        {'test.weak': 0, 'test.strong': 50 - 30})
    assert [e.details['key'] for e in logs(out, 'shield_end')] == ['test.weak']
    assert not [e for e in logs(out, 'health') if e.details.get('reason') == 'damage']


def test_zhongli_fortify_stacks_c6_heal_and_shred_ends_after_break():
    out = battle(['zhongli', 'xingqiu'], [act('skill_hold'), *[hit(100) for _ in range(6)], Wait(frames=10)],
                 cons={'zhongli': 6})
    strengths = [e.details['shield_strength'] for e in logs(out, 'shield_damage')]
    assert strengths == pytest.approx([0, .05, .1, .15, .2, .25])
    heals = [e for e in logs(out, 'healing') if e.actor == ZHONGLI]
    assert len(heals) == 6
    # 击破：坚璧清零，减抗在最后一次施加 60 帧后结束。
    out = battle(['zhongli', 'xingqiu'], [act('skill_hold'), Wait(frames=25), hit(1e7), Wait(frames=120)])
    shield, = logs(out, 'shield')
    end, = logs(out, 'shield_end')
    created = shield.frame
    last = created + (end.frame - created) // 18 * 18
    expiry = [e.frame for e in logs(out, 'buff') if e.details['effect'] == 'zhongli.shield'
              and e.details['operation'] == 'expire']
    assert expiry == [last + 60]


def test_citlali_shield_state_ends_when_broken():
    out = battle(['citlali', 'xingqiu'], [act('skill'), Wait(frames=30), hit(1e7), Wait(frames=10)])
    assert [e.details['reason'] for e in logs(out, 'shield_end')] == ['broken']
    assert out.final_state['characters'][str(CITLALI)]['shield_active'] is False


def test_baizhu_break_heals_and_releases_spiritvein_once():
    steps = [act('burst'), Wait(frames=200), hit(1e7), Wait(frames=400)]
    out = battle(['baizhu', 'xingqiu'], steps)
    broken = next(e.frame for e in logs(out, 'shield_end') if e.details['reason'] == 'broken')
    heals = [e.frame for e in logs(out, 'healing') if e.actor == BAIZHU]
    assert broken in heals
    baseline = battle(['baizhu', 'xingqiu'], [act('burst'), Wait(frames=600)])
    # 被击破时提前一次治疗，下一次刷新不再治疗：总次数不变。
    assert len(heals) == len([e for e in logs(baseline, 'healing') if e.actor == BAIZHU])


def test_crystallize_shield_carries_mastery_as_its_own_strength():
    from gi_simulator.engine.reactions import crystallize_shield, crystallize_shield_parts
    base, bonus = crystallize_shield_parts(90, 200)
    assert crystallize_shield(90, 200) == pytest.approx(base * (1 + bonus / 100))
    assert bonus == pytest.approx(100 * 40 / 9 * 200 / 1600)
