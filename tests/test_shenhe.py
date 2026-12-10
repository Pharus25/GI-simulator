"""申鹤：固定数据、冰翎、突破天赋、命座、领域与按帧战斗的验收用例。"""
import json
from collections import Counter
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.shenhe import actions as s
from gi_simulator.skills.shenhe.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.shenhe.mechanics import expire_shenhe
from gi_simulator.skills.shenhe.models import ShenheState
from gi_simulator.skills.shenhe.validation import validate_data

ID = 10000063
KAEYA = 10000015
SKIRK = 10000114
FIXTURES = Path(__file__).with_name('fixtures') / 'shenhe'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['shenhe']


def param(combat, name, level):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, attack=3000, partner='kaeya', level=None):
    level = level or {6: 90, 4: 70, 3: 60, 0: 20}[ascension]
    shenhe = load_character('shenhe', level=level, ascension=ascension)
    r = ActionRequest(action=s.cast_skill(), party=[
        PartyMember(character=shenhe, constellation=cons),
        PartyMember(character=load_character(partner))])
    # 固定申鹤攻击力，冰翎追加值可用独立算式核对。
    r.party[0].buffs.append(Buff(name='test ATK', flat_attack=attack - resolve_member_stats(r, 0)['attack']))
    return r


def step(r, action, *, caster=0, active=None, **kwargs):
    update = {'action': action, 'caster_index': caster, 'active_index': caster if active is None else active, 'hit': True}
    r = r.model_copy(deep=True, update={**update, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def quill_usage(result, hit=0):
    usages = result.damages[hit].buff_usages or []
    return sum(u.values.get('additive_base_damage', 0) for u in usages if u.origin and u.origin.source == 'character:shenhe')


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('shenhe')
    assert registration.energy_max == 80 and registration.constellation_id == 6301
    resolve(registration.validate_data)(None)


@pytest.mark.parametrize('key', list(DEFINITION.components))
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, element, _ = component.rule
    skill = s.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.damage_type == component.damage_type
    assert skill.element == (Element.CRYO if combat in ('combat2', 'combat3') else Element.NONE)


def test_validation_rejects_changed_assumptions(tmp_path):
    import shutil
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'stats/talents.json'
    data = json.loads(path.read_text())
    data['shenhe']['combat2']['param7'] = [8] * 15
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match='hold quill stacks'):
        validate_data(tmp_path)


def test_mechanism_ids_unique_and_resolvable():
    ids = [m['id'] for m in MECHANISMS]
    assert len(ids) == len(set(ids))
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


# ---- 元素战技：冰翎与突破四 ------------------------------------------------------------

@pytest.mark.parametrize('key,stacks,duration', [('skill', 5, 10), ('skill_hold', 7, 15)])
def test_skill_grants_party_quill_and_consumes_own(key, stacks, duration):
    r, result = step(request(), s.cast_skill() if key == 'skill' else s.cast_skill_hold())
    state = r.character_states[ID]
    # 申鹤自己的战技命中是冰元素战技伤害，消耗自己的一次冰翎。
    assert state.quill == {ID: stacks - 1, KAEYA: stacks}
    assert {(e.key, e.duration) for e in result.state_events} == {('shenhe.quill', duration)}
    ratio = param('combat2', 'param3', 10)
    assert quill_usage(result) == pytest.approx(ratio * 3000)
    multiplier = param('combat2', 'param1' if key == 'skill' else 'param2', 10)
    breakdown = result.damages[0].breakdown
    assert breakdown.skill_multiplier == pytest.approx(multiplier)
    assert breakdown.scaling_stat_value == pytest.approx(3000)
    assert breakdown.additive_base_damage == pytest.approx(ratio * 3000)
    # 未暴击伤害 = (倍率×攻击 + 冰翎) × 增伤区 × 防御区 × 抗性区。
    zones = breakdown.damage_bonus_multiplier * breakdown.defense_multiplier * breakdown.resistance_multiplier
    assert result.damages[0].non_critical == pytest.approx((multiplier * 3000 + ratio * 3000) * zones)


def test_quill_level_follows_skill_constellation():
    r, _ = step(request(3), s.cast_skill())
    assert r.character_states[ID].quill_level == 13
    _, result = step(r, s.cast_burst())
    assert quill_usage(result) == pytest.approx(param('combat2', 'param3', 13) * 3000)


def test_quill_only_applies_to_cryo_damage_types():
    r, _ = step(request(partner='kaeya'), s.cast_skill())
    # 物理普攻不触发、不消耗。
    r, result = step(r, s.cast_normal_attack(1))
    assert quill_usage(result) == 0 and r.character_states[ID].quill[ID] == 4
    # 失手不触发。
    r, result = step(r, s.cast_burst(), hit=False)
    assert r.character_states[ID].quill[ID] == 4
    r, result = step(r, s.cast_burst())
    assert quill_usage(result) > 0 and r.character_states[ID].quill[ID] == 3


def test_each_member_spends_own_quill_with_shenhe_attack():
    from gi_simulator.models.skill import Skill
    r, _ = step(request(partner='skirk'), s.cast_skill())
    cryo_hit = Skill(name='test cryo', multiplier=100, element='cryo', damage_type='normal')
    physical = Skill(name='test physical', multiplier=100, element='none', damage_type='normal')
    r, phys = step(r, physical, caster=1)
    assert quill_usage(phys) == 0 and r.character_states[ID].quill[SKIRK] == 5
    for remaining in (4, 3, 2, 1, 0):
        r, result = step(r, cryo_hit, caster=1)
        assert quill_usage(result) == pytest.approx(param('combat2', 'param3', 10) * 3000)
        assert r.character_states[ID].quill[SKIRK] == remaining
    r, result = step(r, cryo_hit, caster=1)
    assert quill_usage(result) == 0
    # 申鹤自己的次数单独计算。
    assert r.character_states[ID].quill[ID] == 4


def test_new_cast_overwrites_quill_and_expiry_clears():
    r, _ = step(request(), s.cast_skill_hold())
    r, _ = step(r, s.cast_skill())
    assert r.character_states[ID].quill == {ID: 4, KAEYA: 5}
    expired = expire_shenhe(r, 'quill')
    assert expired.character_states[ID].quill == {} and r.character_states[ID].quill
    with pytest.raises(ValueError):
        expire_shenhe(r, 'unknown')


@pytest.mark.parametrize('key,rule,types,duration', [
    ('skill', 'a4_press', ['skill', 'burst'], 10),
    ('skill_hold', 'a4_hold', ['normal', 'charged', 'plunge'], 15)])
def test_a4_party_damage_bonus(key, rule, types, duration):
    action = s.cast_skill() if key == 'skill' else s.cast_skill_hold()
    _, result = step(request(), action)
    effects = [e for e in result.applied_effects if e.effect_id == f'shenhe.{rule}']
    assert [e.target_index for e in effects] == [0, 1]
    assert all(e.duration == duration and e.buff.damage_bonus == pytest.approx(.15)
               and e.buff.damage_types == types for e in effects)
    _, low = step(request(ascension=3), action)
    assert not [e for e in low.applied_effects if e.effect_id.startswith('shenhe.a4')]


def test_a4_press_applies_to_own_skill_hit():
    # 同为 60 级，仅突破阶段不同；攻击力由测试 Buff 固定。
    _, with_a4 = step(request(ascension=4, level=60), s.cast_skill())
    _, without = step(request(ascension=3, level=60), s.cast_skill())
    assert with_a4.damages[0].expected == pytest.approx(without.damages[0].expected * 1.15)


# ---- 元素爆发：领域、突破一与二命 ----------------------------------------------------------

@pytest.mark.parametrize('cons,duration', [(0, 12), (2, 18)])
def test_burst_field_shred_and_periodic(cons, duration):
    r, result = step(request(cons), s.cast_burst())
    shred = next(e for e in result.applied_effects if e.effect_id == 'shenhe.burst_field')
    level = 13 if cons >= 5 else 10
    amount = param('combat3', 'param2', level)
    assert shred.target == 'enemy' and shred.duration == duration
    assert shred.buff.elemental_resistance_shred == {Element.CRYO: pytest.approx(amount), Element.NONE: pytest.approx(amount)}
    period = result.periodic_effects[0]
    assert period.duration == duration and period.action.key == 'field_tick' and period.action.level == 10
    assert r.character_states[ID].field_active
    r, tick = step(r, period.action)
    assert tick.damages[0].breakdown.effective_talent_level == level
    with pytest.raises(ValueError, match='field'):
        step(expire_shenhe(r, 'field'), period.action)


@pytest.mark.parametrize('cons', [0, 2])
def test_field_buffs_only_for_active_member(cons):
    from gi_simulator.skills import collect_character_buffs
    r, _ = step(request(cons), s.cast_burst())
    r.active_index = 1
    names = lambda i: {b.name for b in collect_character_buffs(r, i)}
    assert names(0) == set()
    expected = {'大洞弥罗尊法'} | ({'定蒙'} if cons >= 2 else set())
    assert names(1) == expected
    cryo = next(b for b in collect_character_buffs(r, 1) if b.name == '大洞弥罗尊法')
    assert cryo.elemental_damage_bonus == {Element.CRYO: pytest.approx(.15)}
    low = request(cons, ascension=0)
    low, _ = step(low, s.cast_burst())
    assert '大洞弥罗尊法' not in {b.name for b in collect_character_buffs(low, 0)}
    assert names(1) and not {b.name for b in collect_character_buffs(expire_shenhe(r, 'field'), 1)}


# ---- 四命与六命 ---------------------------------------------------------------------------

def test_c4_mantra_stacks_after_damage_and_consumed_by_next_skill():
    from gi_simulator.models.skill import Skill
    r, first = step(request(4), s.cast_skill())
    # 本次战技触发冰翎后才获得层数，不影响本次伤害。
    assert r.character_states[ID].c4_stacks == 1
    assert not any('霜霄诀' in (u.name or '') for u in first.damages[0].buff_usages or [])
    # 其他角色触发冰翎同样为申鹤叠层。
    for _ in range(3):
        r, _ = step(r, Skill(name='test cryo', multiplier=100, element='cryo', damage_type='normal'), caster=1)
    stacks = r.character_states[ID].c4_stacks
    assert stacks == 4
    r, second = step(r, s.cast_skill())
    assert r.character_states[ID].c4_pending == 0
    # 新战技清除旧层数，本次命中再获得一层。
    assert r.character_states[ID].c4_stacks == 1
    _, plain = step(request(4), s.cast_skill())
    ratio = second.damages[0].expected / plain.damages[0].expected
    bonus = 1 + .15 + .05 * stacks  # 突破四点按增伤 + 霜霄诀
    assert ratio == pytest.approx(bonus / 1.15)
    events = [e for e in second.state_events if e.key == 'shenhe.c4']
    assert events and events[0].duration == 60


def test_c4_cap_and_constellation_gate():
    r = request(4)
    r.character_states[ID] = ShenheState(c4_stacks=50, quill={ID: 5})
    r, _ = step(r, s.cast_burst())
    assert r.character_states[ID].c4_stacks == 50
    bad = request(3)
    bad.character_states[ID] = ShenheState(c4_stacks=1)
    with pytest.raises(ValueError, match='constellation 4'):
        calculate_action(bad.model_copy(update={'action': s.cast_burst()}))


def test_c6_normal_and_charged_do_not_consume():
    from gi_simulator.models.skill import Skill
    r, _ = step(request(6), s.cast_skill())
    for damage_type, spent in (('normal', 0), ('charged', 0), ('plunge', 1), ('skill', 1)):
        before = r.character_states[ID].quill[KAEYA]
        r, result = step(r, Skill(name=damage_type, multiplier=100, element='cryo', damage_type=damage_type), caster=1)
        assert quill_usage(result) > 0
        assert before - r.character_states[ID].quill[KAEYA] == spent


def test_state_validation():
    with pytest.raises(ValueError):
        ShenheState(quill={ID: 8})
    r = request()
    r.character_states[ID] = ShenheState(quill={SKIRK: 3})
    with pytest.raises(ValueError, match='party'):
        calculate_action(r)
    assert ShenheState.model_validate_json(ShenheState(quill={ID: 3}).model_dump_json()).quill == {ID: 3}


def test_input_request_not_mutated():
    r = request()
    before = r.model_copy(deep=True)
    calculate_action(r)
    assert r == before


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, **kwargs):
    r = BattleRequest(party=[PartyMember(character=load_character('shenhe'), constellation=cons),
                             PartyMember(character=load_character('skirk'))],
                      rotations=[Rotation(steps=steps)], log_mode='full',
                      equipment_states={ID: {'energy': 80}}, **kwargs)
    return simulate_battle(r)


def act(action, **kwargs):
    return ActionCommand(action=action, **kwargs)


def damage_counts(out):
    return Counter(e.details['skill'] for e in out.logs if e.kind == 'damage')


@pytest.mark.parametrize('cons,ticks,end', [(0, 12, 47 + 720), (2, 18, 47 + 1080)])
def test_battle_burst_ticks_and_expiry(cons, ticks, end):
    out = battle(cons, [act('burst'), Wait(frames=1300)])
    assert out.completed, out.error
    assert damage_counts(out)['神女遣灵真诀 · 持续伤害'] == ticks
    tick_frames = [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'] == '神女遣灵真诀 · 持续伤害']
    # gcsim：首跳在爆发生效（47 帧）后 82 帧；第 12 跳与 gcsim 同为 748 帧。
    assert tick_frames[0] == 129 and all(f < end for f in tick_frames)
    # gcsim burst.go：每 117 帧一对，同对第二跳隔 30/32/34 帧。
    expected = [129 + 117 * pair + (0 if second == 0 else 30 + (0, 2, 4)[pair % 3])
                for pair in range(ticks // 2) for second in (0, 1)]
    assert tick_frames == expected
    if cons == 0:
        assert tick_frames[-1] == 748
    else:
        assert tick_frames[-1] == 1099
    expiry = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'shenhe.field']
    assert expiry == [end]
    assert out.final_state['characters'][str(ID)]['field_active'] is False


def test_battle_quill_expiry_and_hit_frames():
    out = battle(0, [act('skill'), Wait(frames=700)])
    assert out.completed, out.error
    assert [e.frame for e in out.logs if e.kind == 'damage'] == [4]
    assert [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'shenhe.quill'] == [3 + 600]
    assert out.final_state['characters'][str(ID)]['quill'] == {}


@pytest.mark.parametrize('cons,second_ok', [(0, False), (1, True)])
def test_battle_c1_skill_charges(cons, second_ok):
    out = battle(cons, [act('skill'), act('skill')])
    assert out.completed is second_ok
    if not second_ok:
        assert 'cooldown' in out.error
    third = battle(1, [act('skill'), act('skill'), act('skill')])
    assert not third.completed and 'ready at frame 602' in third.error


def test_battle_c1_charges_recover_sequentially():
    # 两次点按冷却依次恢复：第一次 602 帧，第二次在其后再计 600 帧。
    out = battle(1, [act('skill'), act('skill'), Wait(frames=700), act('skill'), act('skill')])
    assert not out.completed and 'ready at frame 1202' in out.error


def test_battle_skirk_flash_attacks_spend_quill():
    steps = [act('skill'), Swap(actor='skirk'), act('skill'), *[act('normal') for _ in range(5)]]
    out = battle(0, steps)
    assert out.completed, out.error
    remaining = out.final_state['characters'][str(ID)]['quill']
    assert int(remaining[str(SKIRK)]) < 5


# ---- 锁面板：元素爆发持续伤害 ---------------------------------------------------------------

def test_burst_dot_snapshots_offense_and_keeps_target_side_live():
    r, result = step(request(), s.cast_burst())
    period = result.periodic_effects[0]
    snapshot = period.stat_snapshot
    assert period.snapshot and snapshot is not None and snapshot.source_id == ID
    assert 'character:shenhe.a1_field' in snapshot.dynamic_mechanisms
    assert all(e.origin.mechanism_id not in snapshot.dynamic_mechanisms for e in snapshot.buffs)

    def tick(req):
        return calculate_action(req.model_copy(deep=True, update={'action': period.action, 'caster_index': 0,
                                                                  'active_index': 1, 'hit': True})).damages[0]
    live = tick(r)
    locked = r.model_copy(deep=True, update={'stat_snapshot': snapshot})
    assert tick(locked).expected == pytest.approx(live.expected)
    # 捕获之后才获得的攻击力增益不进入锁定面板；实时计算会吃到。
    later = Buff(name='later ATK', attack_percent=50)
    r.party[0].buffs.append(later)
    locked.party[0].buffs.append(later)
    assert tick(r).expected > live.expected
    assert tick(locked).expected == pytest.approx(live.expected)
    usages = tick(locked).buff_usages
    assert all(u.timing == 'snapshot' for u in usages if u.origin.source == 'external' and 'ATK' in u.name)
    # 敌人减抗仍按实时状态。
    locked.enemy_buffs.append(Buff(name='late shred', resistance_shred=20))
    assert tick(locked).expected > live.expected


def test_stat_snapshot_is_cleared_between_actions():
    r, result = step(request(), s.cast_burst())
    r.stat_snapshot = result.periodic_effects[0].stat_snapshot
    nxt = apply_action_result(r, calculate_action(r.model_copy(update={'action': result.periodic_effects[0].action})))
    assert nxt.stat_snapshot is None


def test_battle_burst_dot_uses_locked_stats():
    from gi_simulator import load_weapon
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('shenhe'), weapon=load_weapon('calamityqueller')),
               PartyMember(character=load_character('skirk'))],
        rotations=[Rotation(steps=[act('skill'), act('burst'), Wait(frames=12 * 60 + 60)])], log_mode='full',
        equipment_states={ID: {'energy': 80}}))
    assert out.completed, out.error
    assert any(e.kind == 'stat_snapshot' and e.actor == ID for e in out.logs)
    ticks = [e for e in out.logs if e.kind == 'damage' and e.details['skill'] == '神女遣灵真诀 · 持续伤害']
    # 息灾在后台持续叠层；锁面板后、不触发冰翎的各跳伤害保持一致（冰翎首轮按次数消耗）。
    groups = {}
    for e in ticks:
        names = {u['name'] for u in e.details['buff_usages']}
        if any(n.startswith('冰翎') for n in names):
            continue
        # 突破四增伤为实时增益（KQM 直接增益），按是否生效分组；组内伤害应完全一致。
        groups.setdefault(any(n.startswith('缚灵通真法印') for n in names), []).append(e.details['expected'])
    assert sum(map(len, groups.values())) >= 3
    for values in groups.values():
        assert max(values) == pytest.approx(min(values))
    text = out.format_attacks()
    assert '息灾·圆顿 [锁定快照]' in text
    # 领域内的突破一按命中时实时判断，不标记为锁定。
    assert '申鹤 / 大洞弥罗尊法：' in text
