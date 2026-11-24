"""夏沃蕾：固定数据、点按 / 长按与超量装药弹头、治疗、协同战法、突破、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, ReactionEvent, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, record_combat_events, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.skills.chevreuse import actions as cv
from gi_simulator.skills.chevreuse import mechanics
from gi_simulator.skills.chevreuse.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.chevreuse.models import ChevreuseState
from gi_simulator.skills.chevreuse.validation import validate_data

ID = 10000090
RAIDEN = 10000052
FIXTURES = Path(__file__).with_name('fixtures') / 'chevreuse'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['chevreuse']
OVERLOAD = ('raidenshogun', 'xiangling', 'bennett')
MIXED = ('raidenshogun', 'xiangling', 'xingqiu')


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, party=OVERLOAD, active=0):
    r = ActionRequest(action=cv.cast_skill(), active_index=active, party=[
        PartyMember(character=load_character('chevreuse'), constellation=cons),
        *(PartyMember(character=load_character(k)) for k in party)])
    mechanics.initialize_state(r)
    return r


def step(r, action):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'hit': True})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def overload(r, source='raidenshogun'):
    return apply_action_result(r, record_combat_events(r, [ReactionEvent(source_id=source, reaction='overloaded',
                                                                         elements=['pyro', 'electro'])]))


def state(r):
    return r.character_states[ID]


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('chevreuse')
    assert registration.energy_max == 60 and registration.constellation_id == 9001
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, c in DEFINITION.components.items() if c.fixed_multiplier is None])
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert cv.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/chevreuse.json'
    data = json.loads(path.read_text())
    data['passive1']['description'] = data['passive1']['description'].replace('40%', '30%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive1'):
        validate_data(tmp_path)


def test_press_hold_ball_and_heal():
    r, press = step(request(), cv.cast_skill())
    assert press.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1'))
    heal = press.periodic_effects[0]
    assert heal.effect_id == 'chevreuse.heal' and heal.target == 'active'
    assert heal.duration == pytest.approx((18 + 12 * 60 + 1) / 60)
    _, hold = step(r, cv.cast_skill(hold=True))
    assert hold.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param2'))
    r = overload(r)
    assert state(r).ball
    r, shot = step(r, cv.cast_skill(hold=True))
    assert shot.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param3')) and not state(r).ball
    # 突破四：火、雷元素角色（不含其他元素）攻击力按生命值上限提升，至多 40%。
    hp = resolve_member_stats(r, 0)['hp']
    a4 = {e.target_index: e.buff.attack_percent for e in shot.applied_effects if e.effect_id == 'chevreuse.a4'}
    assert a4 == {i: pytest.approx(min(.4, hp / 1000 * .01)) for i in range(4)}
    r = request(party=MIXED)
    r = overload(r)
    _, shot = step(r, cv.cast_skill(hold=True))
    assert sorted(e.target_index for e in shot.applied_effects if e.effect_id == 'chevreuse.a4') == [0, 1, 2]
    _, tick = step(request(), cv.cast_heal_tick())
    assert len(tick.healings) == 1


def test_a1_tactics_and_c1():
    effects = ActionEffects()

    class Event:
        class result:
            class breakdown:
                class reaction:
                    value = 'overloaded'
    mechanics.on_reaction_damage(request(), Event, effects)
    assert {e.effect_id for e in effects.applied_effects} == {'chevreuse.a1_pyro', 'chevreuse.a1_electro'}
    assert effects.applied_effects[0].buff.elemental_resistance_shred[Element.PYRO] == pytest.approx(.4)
    effects = ActionEffects()
    mechanics.on_reaction_damage(request(party=MIXED), Event, effects)
    assert not effects.applied_effects
    # 一命：当前场上的其他角色触发超载恢复 6 点能量，10 秒一次。
    r = request(1, active=1)
    effects = ActionEffects()
    mechanics.on_event(r, ReactionEvent(source_id=RAIDEN, reaction='overloaded', elements=['pyro', 'electro']), effects)
    assert [(e.target_id, e.amount) for e in effects.energy_events] == [(RAIDEN, 6)] and not state(r).c1_ready
    effects = ActionEffects()
    mechanics.on_event(r, ReactionEvent(source_id=RAIDEN, reaction='overloaded', elements=['pyro', 'electro']), effects)
    assert not effects.energy_events


def test_burst_c4_and_c6():
    r, burst = step(request(4), cv.cast_burst())
    assert len(burst.damages) == 9 and state(r).c4_shots == 2
    assert burst.damages[1].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param2'))
    r, _ = step(r, cv.cast_skill(hold=True))
    r, hold = step(r, cv.cast_skill(hold=True))
    assert state(r).c4_shots == 0 and [(e.key, e.operation) for e in hold.state_events] == [('chevreuse.c4', 'clear')]
    r = request(6, active=2)
    r, tick = step(r, cv.cast_heal_tick())
    stacks = [e for e in tick.applied_effects if e.effect_id.startswith('chevreuse.c6')]
    assert [(e.effect_id, e.target_index) for e in stacks] == [('chevreuse.c6_0', 2)]
    assert stacks[0].buff.elemental_damage_bonus == {Element.PYRO: pytest.approx(.2), Element.ELECTRO: pytest.approx(.2)}
    r, team = step(r, cv.cast_c6_heal())
    assert sorted((e.effect_id, e.target_index) for e in team.applied_effects) == [
        ('chevreuse.c6_0', 0), ('chevreuse.c6_0', 1), ('chevreuse.c6_0', 3), ('chevreuse.c6_1', 2)]
    assert team.healings and state(r).c6_slots == [1, 1, 2, 1]


def test_state_roundtrip():
    s = ChevreuseState(ball=True, heal_level=13, c1_ready=False, c4_shots=1, c6_slots=[0, 1, 2, 0])
    assert ChevreuseState.model_validate_json(s.model_dump_json()) == s


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(steps, cons=0):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('chevreuse'), constellation=cons),
               *(PartyMember(character=load_character(k)) for k in OVERLOAD)],
        rotations=[Rotation(steps=steps)], log_mode='full', seed=1))


def starts(out, actor=ID):
    return [(e.frame, e.details['action']) for e in out.logs if e.kind == 'action_start' and e.actor == actor]


def test_battle_skill_arkhe_particles_and_heals():
    out = battle([ActionCommand(action='skill'), Wait(frames=800)])
    assert out.completed, out.error
    actions = starts(out)
    # 流涌之刃在命中（第 25 帧）后 34 帧；治疗自第 18 帧起 2 秒一次，共 6 次。
    assert (59, 'arkhe') in actions
    assert [f for f, a in actions if a == 'heal_tick'] == [138, 258, 378, 498, 618, 738]
    particles = [e for e in out.logs if e.kind == 'particles_spawn' and e.actor == ID]
    assert len(particles) == 1 and particles[0].details['count'] == 4


def test_battle_c4_hold_without_cooldown_and_c2():
    out = battle([ActionCommand(action='burst'), ActionCommand(action='skill_hold'), ActionCommand(action='skill_hold'),
                  Wait(frames=120)], cons=6)
    assert out.completed, out.error
    actions = [a for _, a in starts(out)]
    assert actions.count('skill_hold') == 2 and actions.count('c2_explosion') == 2
    out = battle([ActionCommand(action='skill_hold'), ActionCommand(action='skill_hold')])
    assert not out.completed and 'cooldown' in out.error
