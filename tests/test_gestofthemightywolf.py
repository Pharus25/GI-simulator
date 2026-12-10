"""狼的武功歌：精炼参数、普攻命中/战技/重击叠层（1/2/2，至多 4 层）、魔导·秘仪暴伤加成、普攻攻速与到期。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.gest_of_the_mighty_wolf.mechanics import expire_gest
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.varka import actions as varka

VARKA = 10000128
SOURCE = 'weapon:gestofthemightywolf'


def request(refinement=1, *, with_rite=False):
    party = [
        PartyMember(character=load_character('varka'), weapon=load_weapon('gestofthemightywolf', refinement=refinement)),
        PartyMember(character=load_character('sucrose')),  # 魔导角色：与法尔伽同队满足魔导·秘仪（2名魔导角色）
    ]
    if not with_rite:
        party[1] = PartyMember(character=load_character('bennett'))
    return ActionRequest(action=varka.cast_normal_attack(1), party=party)


def step(r, action):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.equipment_states.get(VARKA, EquipmentState()).effect(SOURCE)


def ready(r):
    return expire_gest(r, 'varka', 'icd')


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 12515
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_tiers_stacks_and_secret_rite(refinement):
    per = (5.5 + 2.0 * refinement) / 100
    # 战技 +2 层，重击 +2 层，满 4 层。
    r, _ = step(request(refinement, with_rite=False), varka.cast_skill())
    assert state(r).stacks == 2
    r, _ = step(ready(r), varka.cast_charged_attack())
    assert state(r).stacks == 4

    buffs = resolve_member_snapshot(r, 0).buffs
    assert any(b.damage_bonus == pytest.approx(4 * per) for b in buffs if '四风诗系' in b.name)
    assert not any(b.crit_damage for b in buffs if '魔导·秘仪' in b.name)

    # 满足魔导·秘仪时，每层额外提升暴击伤害。
    r_rite, _ = step(request(refinement, with_rite=True), varka.cast_skill())
    r_rite, _ = step(ready(r_rite), varka.cast_normal_attack(1))
    assert state(r_rite).stacks == 3
    rite_buffs = resolve_member_snapshot(r_rite, 0).buffs
    assert any(b.damage_bonus == pytest.approx(3 * per) for b in rite_buffs if '四风诗系' in b.name)
    assert any(b.crit_damage == pytest.approx(3 * per) for b in rite_buffs if '魔导·秘仪' in b.name)

    r_exp = expire_gest(r_rite, 'varka', 'stacks')
    assert state(r_exp).stacks == 0


def test_battle_attack_speed_and_expiry():
    party = [
        PartyMember(character=load_character('varka'), weapon=load_weapon('gestofthemightywolf')),
        PartyMember(character=load_character('sucrose')),
    ]
    steps = [ActionCommand(action='skill'), ActionCommand(action='normal'), ActionCommand(action='normal'),
             Wait(frames=300)]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert out.completed, out.error
    expiries = [e for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'gestofthemightywolf.stacks']
    assert len(expiries) == 1


def test_battle_attack_speed_only_during_normal_attack_state():
    # gcsim 只在普通攻击状态中计入攻速：战技后的首段普攻不加速，在首段动画内开始的第二段起加速（与 gcsim 帧对照一致）。
    def normal_starts(weapon):
        party = [PartyMember(character=load_character('varka'), weapon=load_weapon(weapon)),
                 PartyMember(character=load_character('sucrose'))]
        steps = [ActionCommand(action='skill')] + [ActionCommand(action='normal')] * 3 + [Wait(frames=60)]
        out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
        assert out.completed, out.error
        return [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'].startswith('normal_attack_')]
    gest, plain = normal_starts('gestofthemightywolf'), normal_starts('theunforged')
    assert gest[1] - gest[0] == plain[1] - plain[0]
    assert gest[2] - gest[1] < plain[2] - plain[1]
