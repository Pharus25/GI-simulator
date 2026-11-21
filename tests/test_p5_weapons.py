"""薙草之稻光、千夜浮梦、圣显之钥、铁蜂刺：精炼参数、常驻与触发效果、到期与按帧战斗。"""
import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs, resolve_member_stats
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve

KEYS = ('engulfinglightning', 'athousandfloatingdreams', 'keyofkhajnisut', 'ironsting')


def party(holder, weapon, refinement=1, others=('xingqiu',)):
    return [PartyMember(character=load_character(holder), weapon=load_weapon(weapon, refinement=refinement)),
            *(PartyMember(character=load_character(k)) for k in others)]


def cast(r, action, caster=0):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster, 'active_index': caster})
    return apply_action_result(r, calculate_action(r))


def names(r, index=0):
    return {b.name: b for b in collect_member_buffs(r, index)}


@pytest.mark.parametrize('key', KEYS)
def test_registration_refinements_and_mechanisms(key):
    registration = equipment_registration(f'weapon:{key}')
    for refinement in range(1, 6):
        load_weapon(key, refinement=refinement)
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement,er,attack', [(1, 1.0, 0), (1, 2.0, .28), (1, 4.0, .8), (5, 2.0, .56)])
def test_engulfing_attack_from_energy_recharge(refinement, er, attack):
    from gi_simulator.skills.raidenshogun import actions as ra
    r = ActionRequest(action=ra.cast_skill(), party=party('raidenshogun', 'engulfinglightning', refinement))
    base = resolve_member_stats(r, 0)['energy_recharge']
    r.party[0].buffs.append(Buff(name='ER', energy_recharge=(er - base) * 100))
    from gi_simulator.engine.member_stats import resolve_member_snapshot
    weapon = next(b for b in resolve_member_snapshot(r, 0).buffs if b.name == '薙草之稻光')
    assert weapon.attack_percent == pytest.approx(attack, abs=1e-9)
    r = cast(r, ra.cast_burst())
    assert names(r)['薙草之稻光·充能'].energy_recharge == pytest.approx((25 + 5 * refinement) / 100)


def test_thousand_floating_dreams_party_composition():
    from gi_simulator.skills.nahida import actions as na
    r = ActionRequest(action=na.cast_skill(), party=party('nahida', 'athousandfloatingdreams', 1,
                                                          ('lauma', 'xingqiu', 'raidenshogun')))
    own = names(r)
    assert own['千夜浮梦·同元素'].elemental_mastery == 32
    assert own['千夜浮梦·异元素'].elemental_damage_bonus == {Element.DENDRO: pytest.approx(.2)}
    assert names(r, 1)['千夜浮梦·队伍'].elemental_mastery == 40


def test_key_of_khaj_nisut_stacks_and_party_mastery():
    from gi_simulator.skills.nilou import actions as ni
    r = ActionRequest(action=ni.cast_skill(), party=party('nilou', 'keyofkhajnisut'))
    hp = resolve_member_stats(r, 0)['hp']
    r = cast(r, ni.cast_skill())
    state = r.equipment_states[10000070].effect('weapon:keyofkhajnisut')
    assert state.stacks == 1 and state.stack_mastery == pytest.approx(hp * .0012)
    r.equipment_states[10000070].effects['weapon:keyofkhajnisut'] = state.model_copy(update={'stacks': 2, 'ready': True})
    r = cast(r, ni.cast_whirl(1))
    state = r.equipment_states[10000070].effect('weapon:keyofkhajnisut')
    assert state.stacks == 3 and state.party_mastery > 0
    assert '圣显之钥·宏大诗篇·队伍' in names(r, 1)


def test_iron_sting_stacks_on_elemental_damage():
    from gi_simulator.skills.kukishinobu import actions as ku
    r = ActionRequest(action=ku.cast_skill(), party=party('kukishinobu', 'ironsting', 5))
    r = cast(r, ku.cast_normal(1))
    assert '铁蜂刺' not in names(r)
    r = cast(r, ku.cast_skill())
    assert names(r)['铁蜂刺'].damage_bonus == pytest.approx(.12)


def test_battle_iron_sting_interval_and_expiry():
    out = simulate_battle(BattleRequest(party=party('kukishinobu', 'ironsting'),
                                        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=1300)])],
                                        log_mode='full'))
    assert out.completed, out.error
    expiries = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'ironsting.stacks']
    assert expiries
