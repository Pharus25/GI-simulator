"""神乐之真意：精炼参数、在场施放战技叠加神乐舞（共用 24 秒、至多三层）、战技 / 星超导增伤、三层元素伤害加成与到期。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.kaguras_verity.mechanics import expire_kagura, stellar_modifiers
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.skills.nahida import actions as nahida

NAHIDA = 10000073
SOURCE = 'weapon:kagurasverity'


def request(refinement=1, *, active=0):
    return ActionRequest(action=nahida.cast_skill(), active_index=active, party=[
        PartyMember(character=load_character('nahida'), weapon=load_weapon('kagurasverity', refinement=refinement)),
        PartyMember(character=load_character('xingqiu'))])


def step(r, action):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def stacks(r):
    return r.equipment_states.get(NAHIDA, EquipmentState()).effect(SOURCE).stacks


def dance(r, damage_type):
    buffs = resolve_member_snapshot(r, 0, damage_type=damage_type).buffs
    return sum(b.damage_bonus for b in buffs if b.name.startswith('神乐之真意·'))


def elemental(r):
    buffs = resolve_member_snapshot(r, 0).buffs
    return sum(b.all_elemental_damage_bonus for b in buffs if b.name.startswith('神乐之真意·'))


def kagura_usage(result):
    return [u.name for d in result.damages for u in d.buff_usages if u.name.startswith('神乐之真意·')]


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 14509
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_tiers_and_stacking(refinement):
    per = (9 + 3 * refinement) / 100
    r, first = step(request(refinement), nahida.cast_skill())
    # 施放即生效：本次战技命中已享受一层。
    assert stacks(r) == 1 and kagura_usage(first) == ['神乐之真意·神乐舞×1']
    assert dance(r, 'skill') == pytest.approx(per) and dance(r, 'normal') == 0 and elemental(r) == 0
    r, _ = step(r, nahida.cast_skill())
    r, _ = step(r, nahida.cast_skill())
    assert stacks(r) == 3 and dance(r, 'skill') == pytest.approx(3 * per)
    assert elemental(r) == pytest.approx(per)
    r, _ = step(r, nahida.cast_skill())
    assert stacks(r) == 3
    r = expire_kagura(r, 'nahida')
    assert stacks(r) == 0 and elemental(r) == 0


def test_non_triggers():
    r, _ = step(request(), nahida.cast_normal(1))
    assert stacks(r) == 0
    r, _ = step(request(), nahida.cast_burst())
    assert stacks(r) == 0
    off, _ = step(request(active=1), nahida.cast_skill())
    assert stacks(off) == 0


def test_stellar_conduct_modifier():
    r, _ = step(request(), nahida.cast_skill())
    r, _ = step(r, nahida.cast_skill())

    class Damage:
        reaction = Reaction.STELLAR_CONDUCT

    class Context:
        character = r.party[0].character
        weapon = r.party[0].weapon
        state = r.equipment_states[NAHIDA]
    assert stellar_modifiers(Context, r, Damage)[NAHIDA][0].damage_bonus == pytest.approx(.24)
    Damage.reaction = Reaction.STELLAR_SWIRL
    assert stellar_modifiers(Context, r, Damage) == {}


def test_battle_shared_duration():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('nahida'), weapon=load_weapon('kagurasverity')),
               PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=300), ActionCommand(action='skill'),
                                   Wait(frames=1500)])], log_mode='full'))
    assert out.completed, out.error
    refreshes = [e.frame for e in out.logs if e.kind == 'state' and e.details['key'] == 'kagura.stacks']
    expiries = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'kagura.stacks']
    assert len(refreshes) == 2 and expiries == [refreshes[-1] + 1440]
    assert out.final_state['equipment'][str(NAHIDA)]['effects'][SOURCE]['stacks'] == 0
