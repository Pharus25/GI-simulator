"""莱欧斯利：固定数据、寒烈的惩裁与强化斥逐拳、扣血、检偿之敕、惩戒·凌跃拳、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.health import initialize_health
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import HitContext
from gi_simulator.models.health import HealthEvent
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.wriothesley import actions as wr
from gi_simulator.skills.wriothesley import mechanics
from gi_simulator.skills.wriothesley.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.wriothesley.validation import validate_data

ID = 10000086
FURINA = 10000089
FIXTURES = Path(__file__).with_name('fixtures') / 'wriothesley'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['wriothesley']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, ratio=1.0):
    r = initialize_health(ActionRequest(action=wr.cast('skill'), party=[
        PartyMember(character=load_character('wriothesley'), constellation=cons),
        PartyMember(character=load_character('furina'))]))
    r.health_states[ID].current = r.health_states[ID].maximum * ratio
    return r


def step(r, action, **update):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, **update})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def ratio(result, index=0):
    b = result.damages[index].breakdown
    return b.skill_multiplier * b.talent_multiplier


def usage(result, name, index=0):
    return [u.values for u in result.damages[index].buff_usages if u.name == name]


def hp(r):
    return r.health_states[ID].current / r.health_states[ID].maximum


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('wriothesley')
    assert registration.energy_max == 60 and registration.constellation_id == 8601
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert wr.damage(key, level=10).multiplier == pytest.approx(param(combat, name) * DEFINITION.components[key].ratio)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/wriothesley.json'
    data = json.loads(path.read_text())
    data['c2']['description'] = data['c2']['description'].replace('40%', '45%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c2'):
        validate_data(tmp_path)


def test_chilling_enhances_normals_and_drains():
    r, plain = step(request(), wr.cast('normal_attack_1'))
    assert ratio(plain) == pytest.approx(param('combat1', 'param1'))
    r, _ = step(request(), wr.cast('skill'))
    assert state(r).chilling and state(r).edict_window
    r, hit = step(r, wr.cast('normal_attack_1'))
    assert ratio(hit) == pytest.approx(param('combat1', 'param1') * param('combat2', 'param1'))
    # 命中扣除 4.5% 生命值上限，0.1 秒内不再扣血；突破四获得一层检偿之敕。
    assert hp(r) == pytest.approx(1 - .045) and not state(r).drain_ready and state(r).edict == 1
    r, _ = step(r, wr.cast('normal_attack_2'))
    assert hp(r) == pytest.approx(1 - .045) and state(r).edict == 1
    r = mechanics.expire_wriothesley(r, 'drain_icd')
    r, _ = step(r, wr.cast('normal_attack_2'))
    assert hp(r) == pytest.approx(1 - .09) and state(r).edict == 2
    atk = [b for b in collect_character_buffs(r, 0) if b.name.startswith('检偿之敕')]
    assert atk[0].attack_percent == pytest.approx(.12)
    # 生命值不高于 50% 时不强化、不扣血。
    low, _ = step(request(ratio=.5), wr.cast('skill'))
    low, weak = step(low, wr.cast('normal_attack_1'))
    assert ratio(weak) == pytest.approx(param('combat1', 'param1')) and hp(low) == pytest.approx(.5)


def test_rebuke_vaulting_fist():
    r, plain = step(request(ratio=.7), wr.cast('charged_attack'))
    assert not state(r).vaulting and not usage(plain, '惩戒·凌跃拳')
    r, vault = step(request(ratio=.5), wr.cast('charged_attack'))
    assert usage(vault, '惩戒·凌跃拳')[0]['damage_bonus'] == pytest.approx(.5)
    # 命中后恢复 30% 生命值上限（无治疗加成），进入 5 秒间隔。
    assert hp(r) == pytest.approx(.8) and not state(r).rebuke_ready
    r.health_states[ID].current = r.health_states[ID].maximum * .4
    r, again = step(r, wr.cast('charged_attack'))
    assert not usage(again, '惩戒·凌跃拳')
    r = mechanics.expire_wriothesley(r, 'rebuke_icd')
    r, _ = step(r, wr.cast('charged_attack'))
    assert hp(r) == pytest.approx(.7)
    # 未命中不结算治疗。
    miss, _ = step(request(ratio=.5), wr.cast('charged_attack'), hit_contexts=[HitContext(hit=False)])
    assert hp(miss) == pytest.approx(.5) and miss.character_states[ID].rebuke_ready


def test_c1_fifth_hit_rebuke_and_extension():
    r, _ = step(request(1), wr.cast('skill'))
    r, _ = step(r, wr.cast('normal_attack_5'))
    assert state(r).c1_rebuke
    r, vault = step(r, wr.cast('charged_attack'))
    assert usage(vault, '惩戒·凌跃拳')[0]['damage_bonus'] == pytest.approx(2.0)
    assert [(e.key, e.operation, e.duration) for e in vault.state_events if e.key == 'wriothesley.chilling'] == [
        ('wriothesley.chilling', 'extend', 4)]
    assert not state(r).c1_rebuke and state(r).chilling_extended
    # 0 命：第五段不给予恩典之诫。
    c0, _ = step(request(), wr.cast('skill'))
    c0, _ = step(c0, wr.cast('normal_attack_5'))
    assert not state(c0).c1_rebuke


def test_c2_burst_and_c4_c6():
    r, _ = step(request(2), wr.cast('skill'))
    for key in ('normal_attack_1', 'normal_attack_2', 'normal_attack_3'):
        r = mechanics.expire_wriothesley(r, 'drain_icd')
        r, _ = step(r, wr.cast(key))
    assert state(r).edict == 3
    r, burst = step(r, wr.cast('burst'))
    assert len(burst.damages) == 6 and ratio(burst, 5) == pytest.approx(param('combat3', 'param2'))
    assert all(usage(burst, '予骄暴者以镣锁', i)[0]['damage_bonus'] == pytest.approx(1.2) for i in range(6))
    c4, _ = step(request(4, ratio=.5), wr.cast('charged_attack'))
    assert hp(c4) == pytest.approx(1.0)
    c6, vault = step(request(6, ratio=.5), wr.cast('charged_attack'), hit_contexts=[HitContext(), HitContext()])
    assert len(vault.damages) == 2 and ratio(vault, 1) == pytest.approx(ratio(vault, 0))
    assert usage(vault, '予无罪者以念抚', 1)[0]['crit_rate'] == pytest.approx(.1)
    assert hp(c6) == pytest.approx(1.0)  # 冰锥不重复治疗（四命 50%，已满）


def test_c4_overflow_attack_speed():
    r = request(4)
    mechanics.initialize_state(r)

    def overflow(active):
        q = r.model_copy(deep=True, update={'active_index': 0 if active else 1})
        event = HealthEvent(target_id=ID, source_id=FURINA, reason='healing', before=100, after=100, maximum=100,
                            theoretical=10, effective=0, overflow=10)
        from gi_simulator.models.actions import ActionEffects
        mechanics.on_health_events(q, [event], ActionEffects())
        return state(q)
    on, off = overflow(True), overflow(False)
    assert (on.c4_active, on.c4_party) == (True, False) and (off.c4_active, off.c4_party) == (False, True)


# ---- 按帧战斗 ---------------------------------------------------------------------------------

def battle(steps, cons=0, health=None):
    party = [PartyMember(character=load_character('wriothesley'), constellation=cons),
             PartyMember(character=load_character('furina'))]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full',
                                        damage_mode='expected', **({'health_states': health} if health else {})))
    assert out.completed, out.error
    return out


def actions(out):
    return [(e.frame, e.details['action']) for e in out.logs if e.kind == 'action_start' and not e.details['background']]


def test_battle_combo_continues_after_skill_and_dash():
    out = battle([ActionCommand(action='normal'), ActionCommand(action='normal'), ActionCommand(action='skill'),
                  ActionCommand(action='normal'), ActionCommand(action='dash'), ActionCommand(action='normal'),
                  ActionCommand(action='burst'), ActionCommand(action='normal'), Wait(frames=30)])
    keys = [a for _, a in actions(out)]
    assert keys == ['normal_attack_1', 'normal_attack_2', 'skill', 'normal_attack_3', 'dash', 'normal_attack_4',
                    'burst', 'normal_attack_1']


def test_battle_swap_ends_chilling_and_particles():
    out = battle([ActionCommand(action='skill'), *(ActionCommand(action='normal') for _ in range(5)),
                  Swap(actor='furina'), Wait(frames=30)])
    swap = next(e.frame for e in out.logs if e.kind == 'swap')
    assert out.final_state['characters'][str(ID)]['chilling'] is False
    spawns = [e.frame for e in out.logs if e.kind == 'particles_spawn' and e.actor == ID]
    assert spawns and all(b - a >= 120 for a, b in zip(spawns, spawns[1:]))
    assert all(f <= swap for f in spawns)


def test_battle_c6_icicle_same_frame():
    from gi_simulator.models.health import HealthState
    from gi_simulator.engine.member_stats import resolve_member_stats
    probe = request(6)
    maximum = probe.health_states[ID].maximum
    out = battle([ActionCommand(action='normal'), ActionCommand(action='charged_attack'), Wait(frames=30)], cons=6,
                 health={'wriothesley': {'current': maximum * .5, 'maximum': maximum}})
    hits = [e.frame for e in out.logs if e.kind == 'damage' and e.details['action'] == 'charged_attack']
    start = next(f for f, a in actions(out) if a == 'charged_attack')
    assert hits == [start + 19, start + 19]


# ---- 启示版（revelation） -------------------------------------------------------------------

def rev_request(cons=0, ratio=1.0, radiance='stellar_conduct'):
    from gi_simulator.skills.wriothesley.models import WriothesleyState
    r = initialize_health(ActionRequest(action=wr.cast('skill'), party=[
        PartyMember(character=load_character('wriothesley'), constellation=cons, revelation=True),
        PartyMember(character=load_character('furina'))]))
    r.health_states[ID].current = r.health_states[ID].maximum * ratio
    r.character_states[ID] = WriothesleyState(radiance=radiance)
    return r


def stellar(result, index=0):
    damage = result.damages[index]
    assert damage.breakdown.reaction.value == 'stellar_conduct' and damage.breakdown.origin == 'direct'
    return damage.contributions[0]


def test_revelation_stellar_normals_drain_and_bonus():
    assert character_registration('wriothesley').revelation
    enh = param('combat2', 'param1')
    r3, n3 = step(step(rev_request(), wr.cast('skill'))[0], wr.cast('normal_attack_3'))
    r5, n5 = step(step(rev_request(), wr.cast('skill'))[0], wr.cast('normal_attack_5'))
    c3, c5 = stellar(n3), stellar(n5)
    # 三、五段为原本 60% / 80%（含战技强化倍率）；莱欧斯利的星超导伤害 +30%。
    assert c5.base_damage / c3.base_damage == pytest.approx(param('combat1', 'param6') * .8 / (param('combat1', 'param3') * .6))
    assert c3.modifiers["damage_bonus"] == pytest.approx(.3)
    # 星超导斥逐拳仍扣血并叠加检偿之敕（gcsim 攻击回调照常触发）。
    assert hp(r3) == pytest.approx(1 - .045) and state(r3).edict == 1
    # 第一、二、四段仍为普攻；不处于辉映或原版时第三段为普通强化普攻。
    r1, n1 = step(step(rev_request(), wr.cast('skill'))[0], wr.cast('normal_attack_1'))
    assert ratio(n1) == pytest.approx(param('combat1', 'param1') * enh)
    _, off = step(step(rev_request(radiance='none'), wr.cast('skill'))[0], wr.cast('normal_attack_3'))
    assert ratio(off) == pytest.approx(param('combat1', 'param3') * enh)
    plain = request()
    plain.character_states[ID] = rev_request().character_states[ID]
    _, vanilla = step(step(plain, wr.cast('skill'))[0], wr.cast('normal_attack_3'))
    assert ratio(vanilla) == pytest.approx(param('combat1', 'param3') * enh)
    # 生命值不高于 50%（不强化）时不转为星超导。
    _, weak = step(step(rev_request(ratio=.5), wr.cast('skill'))[0], wr.cast('normal_attack_3'))
    assert ratio(weak) == pytest.approx(param('combat1', 'param3'))


def test_revelation_luster_vaulting_fist_and_c1():
    r, _ = step(rev_request(1, ratio=.55), wr.cast('skill'))
    r, luster = step(r, wr.cast('charged_attack'))
    c = stellar(luster)
    assert luster.damages[0].skill_name == '凌跃拳·星超导' if hasattr(luster.damages[0], 'skill_name') else True
    # 恢复 30% 生命值上限（四命也不提高），进入 2 秒间隔；不消耗恩典之诫的间隔。
    assert hp(r) == pytest.approx(.85) and not state(r).luster_heal_ready and state(r).rebuke_ready
    # 一命：延长寒烈的惩裁并使下一次强化第五段星超导伤害 +50%。
    assert state(r).c1_rev_n5 and state(r).chilling_extended
    assert any(e.key == 'wriothesley.chilling' and e.operation == 'extend' for e in luster.state_events)
    r, n5 = step(r, wr.cast('normal_attack_5'))
    assert stellar(n5).modifiers["damage_bonus"] == pytest.approx(.8)
    assert not state(r).c1_rev_n5 and state(r).c1_rev_ca
    # 第五段命中后下一次凌跃拳 +50%（生命值仍需低于 60%）。
    r.health_states[ID].current = r.health_states[ID].maximum * .55
    r, again = step(r, wr.cast('charged_attack'))
    assert stellar(again).modifiers["damage_bonus"] == pytest.approx(.8) and not state(r).c1_rev_ca
    assert stellar(again).base_damage / c.base_damage > 1  # 两次第五段之间获得了检偿之敕
    # 生命值不低于 60% 或不处于辉映时为普通重击。
    _, plain = step(step(rev_request(ratio=.7), wr.cast('skill'))[0], wr.cast('charged_attack'))
    assert ratio(plain) == pytest.approx(param('combat1', 'param7'))


def test_revelation_c2_multipliers():
    enh = param('combat2', 'param1')
    # 不处于辉映：强化斥逐拳 ×1.25、重击 ×1.3（gcsim 不检查层数）。
    r, _ = step(rev_request(2, radiance='none'), wr.cast('skill'))
    _, n1 = step(r, wr.cast('normal_attack_1'))
    assert ratio(n1) == pytest.approx(param('combat1', 'param1') * enh * 1.25)
    _, ca = step(r.model_copy(deep=True), wr.cast('charged_attack'))
    assert ratio(ca) == pytest.approx(param('combat1', 'param7') * 1.3)
    # 处于辉映且检偿之敕 5 层：星超导斥逐拳倍率 ×1.5（与一命同攻击力比较）。
    def n3(cons):
        r, _ = step(rev_request(cons), wr.cast('skill'))
        r.character_states[ID].edict = 5
        return stellar(step(r, wr.cast('normal_attack_3'))[1]).base_damage
    assert n3(2) / n3(1) == pytest.approx(1.5)


def test_revelation_c6_icicles_and_crit():
    r, _ = step(rev_request(6), wr.cast('skill'))
    r.character_states[ID].edict = 5  # 显式接口逐段读取面板：层数已满时第五段扣血不再改变攻击力
    _, n5 = step(r, wr.cast('normal_attack_5'), hit_contexts=[HitContext(), HitContext()])
    assert len(n5.damages) == 2
    main, icicle = stellar(n5, 0), stellar(n5, 1)
    assert icicle.base_damage / main.base_damage == pytest.approx(.6)
    five, _ = step(rev_request(5), wr.cast('skill'))
    five.character_states[ID].edict = 5
    _, n5c5 = step(five, wr.cast('normal_attack_5'))
    assert main.crit_rate - stellar(n5c5).crit_rate == pytest.approx(.1)
    assert main.crit_damage - stellar(n5c5).crit_damage == pytest.approx(.8)
    # 凌跃拳：生命值低于 50% 时预计凌跃拳治疗后仍会强化，追加冰锥。
    low, _ = step(rev_request(6, ratio=.45), wr.cast('skill'))
    _, luster = step(low, wr.cast('charged_attack'), hit_contexts=[HitContext(), HitContext()])
    assert stellar(luster, 1).base_damage / stellar(luster, 0).base_damage == pytest.approx(.6)


def test_battle_normal_transition_not_before_last_hit():
    """gcsim 普攻的 CanQueueAfter 为最后一次命中：攻击速度不使第五段的下一动作早于命中帧。"""
    party = [PartyMember(character=load_character('wriothesley'))]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=[
        *(ActionCommand(action='normal') for _ in range(5)), ActionCommand(action='charged_attack'), Wait(frames=30)])],
        log_mode='full', damage_mode='expected', attack_speed={ID: .2}))
    assert out.completed, out.error
    starts = dict((a, f) for f, a in actions(out))
    assert starts['charged_attack'] - starts['normal_attack_5'] == 39
    assert starts['normal_attack_2'] - starts['normal_attack_1'] < 14  # 其余衔接仍按攻速缩短


def test_battle_revelation_stellar_team():
    """北极星领域中：三、五段星超导，六命冰锥与第五段同帧、同一面板（60%），四命辉映攻速。"""
    party = [PartyMember(character=load_character('wriothesley'), constellation=6, revelation=True),
             *(PartyMember(character=load_character(k)) for k in ('alyosha', 'odette', 'sandrone'))]
    steps = [Swap(actor='odette'), ActionCommand(actor='odette', action='skill'), ActionCommand(actor='odette', action='burst'),
             ActionCommand(actor='odette', action='skill'), Swap(actor='alyosha'),
             ActionCommand(actor='alyosha', action='skill'), ActionCommand(actor='alyosha', action='burst'),
             Swap(actor='wriothesley'), ActionCommand(action='skill'),
             *(ActionCommand(action='normal') for _ in range(5)), Wait(frames=30)]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full',
                                        damage_mode='expected',
                                        equipment_states={'odette': {'energy': 60}, 'alyosha': {'energy': 70}}))
    assert out.completed, out.error
    hits = [e for e in out.logs if e.kind == 'damage' and e.actor == ID and e.details.get('reaction_damage')]
    names = [e.details['skill'] for e in hits]
    assert any('三段' in n for n in names) and any('冰锥' in n for n in names)
    n5 = next(e for e in hits if '五段' in e.details['skill'] and '冰锥' not in e.details['skill'])
    icicle = next(e for e in hits if '冰锥' in e.details['skill'])
    base = [e.details['reaction_damage']['contributions'][0]['base_damage'] for e in (n5, icicle)]
    assert icicle.frame == n5.frame and base[1] / base[0] == pytest.approx(.6)
