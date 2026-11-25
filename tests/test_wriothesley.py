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
    assert wr.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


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
