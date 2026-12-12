"""「渔获」、不灭月华、天空之刃：精炼参数、触发条件、窗口、到期与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot, resolve_member_stats
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.bennett import actions as bennett
from gi_simulator.skills.kokomi import actions as kokomi
from gi_simulator.skills.xiangling import actions as xiangling

BENNETT, KOKOMI, XIANGLING = 10000032, 10000054, 10000023


@pytest.mark.parametrize('key,identity', [('thecatch', 13415), ('everlastingmoonglow', 14506),
                                          ('skywardblade', 11502)])
def test_registration_and_mechanisms(key, identity):
    registration = equipment_registration(f'weapon:{key}')
    assert registration.identity == identity
    for refinement in range(1, 6):
        load_weapon(key, refinement=refinement)
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


DEFAULT_ACTIONS = {'xiangling': xiangling.cast_skill, 'sangonomiyakokomi': kokomi.cast_skill, 'bennett': bennett.cast_skill}
MAX_ENERGY = {'xiangling': 80, 'sangonomiyakokomi': 70, 'bennett': 60}


def request(char, key, refinement=1, energy=None, action=None):
    energy = MAX_ENERGY[char] if energy is None else energy
    r = ActionRequest(action=action or DEFAULT_ACTIONS[char](), party=[
        PartyMember(character=load_character(char), weapon=load_weapon(key, refinement=refinement)),
        PartyMember(character=load_character('xingqiu'))])
    r.equipment_states[r.party[0].character.id] = EquipmentState(energy=energy)
    return r


def step(r, action, **update):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **update})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def buffs(r, prefix, damage_type=None):
    return {b.name: b for b in resolve_member_snapshot(r, 0, damage_type=damage_type).buffs if b.name.startswith(prefix)}


# ---- 「渔获」 ------------------------------------------------------------------------------

@pytest.mark.parametrize('refinement', range(1, 6))
def test_the_catch_burst_only(refinement):
    r = request('xiangling', 'thecatch', refinement, action=xiangling.cast_burst())
    buff = buffs(r, '「渔获」', 'burst')['「渔获」·元素爆发']
    assert buff.damage_bonus == pytest.approx((12 + 4 * refinement) / 100)
    assert buff.crit_rate == pytest.approx((4.5 + 1.5 * refinement) / 100)
    assert buff.damage_types == ['burst']
    _, burst = step(r, xiangling.cast_burst())
    _, normal = step(r, xiangling.cast_normal_attack(1))
    assert all(d.effective_crit_rate == pytest.approx(0.05 + buff.crit_rate) for d in burst.damages)
    assert normal.damages[0].effective_crit_rate == pytest.approx(0.05)


# ---- 不灭月华 -------------------------------------------------------------------------------

@pytest.mark.parametrize('refinement', range(1, 6))
def test_moonglow_healing_and_normal_flat_damage(refinement):
    r = request('sangonomiyakokomi', 'everlastingmoonglow', refinement, action=kokomi.cast_skill())
    assert buffs(r, '不灭月华')['不灭月华'].healing_bonus == pytest.approx((7.5 + 2.5 * refinement) / 100)
    hp = resolve_member_stats(r, 0)['hp']
    _, n1 = step(r, kokomi.cast_normal_attack(1))
    assert n1.damages[0].breakdown.additive_base_damage == pytest.approx((0.5 + 0.5 * refinement) / 100 * hp)
    _, ca = step(r, kokomi.cast_charged_attack())
    assert ca.damages[0].breakdown.additive_base_damage == 0


def test_moonglow_energy_window_and_interval():
    from gi_simulator.equipment.weapons.everlasting_moonglow.mechanics import expire_moonglow
    source = 'weapon:everlastingmoonglow'
    r = request('sangonomiyakokomi', 'everlastingmoonglow', energy=0, action=kokomi.cast_skill())
    _, before = step(r, kokomi.cast_normal_attack(1))
    assert not before.energy_events
    r, burst = step(r, kokomi.cast_burst())
    assert r.equipment_states[KOKOMI].effect(source).window
    assert ('everlastingmoonglow.window', 12) in {(e.key, e.duration) for e in burst.state_events}
    r, n1 = step(r, kokomi.cast_normal_attack(1))
    assert [e.amount for e in n1.energy_events if e.reason.startswith('不灭月华')] == [0.6]
    _, blocked = step(r, kokomi.cast_normal_attack(2))
    assert not [e for e in blocked.energy_events if e.reason.startswith('不灭月华')]
    r = expire_moonglow(r, 'sangonomiyakokomi', 'icd')
    _, again = step(r, kokomi.cast_normal_attack(2))
    assert [e for e in again.energy_events if e.reason.startswith('不灭月华')]
    closed = expire_moonglow(r, 'sangonomiyakokomi', 'window')
    assert not closed.equipment_states[KOKOMI].effect(source).window


def test_moonglow_battle_energy_every_hit_after_interval():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('sangonomiyakokomi'), weapon=load_weapon('everlastingmoonglow')),
               PartyMember(character=load_character('xingqiu'))],
        equipment_states={'sangonomiyakokomi': {'energy': 70}}, damage_mode='expected', log_mode='full',
        rotations=[Rotation(steps=[ActionCommand(action=a) for a in ('burst', 'normal', 'normal', 'normal')])]))
    assert out.completed, out.error
    energy = [e.frame for e in out.logs if e.kind == 'energy' and e.details.get('reason', '').startswith('不灭月华')]
    normals = [e.frame for e in out.logs if e.kind == 'damage' and '水有常形' in e.details['skill']]
    assert energy == normals and len(energy) == 3


# ---- 天空之刃 -------------------------------------------------------------------------------

@pytest.mark.parametrize('refinement', range(1, 6))
def test_skyward_blade_crit_and_window(refinement):
    from gi_simulator.equipment.weapons.skyward_blade.mechanics import expire_skyward_blade, extra_damage
    r = request('bennett', 'skywardblade', refinement, energy=60, action=bennett.cast_burst())
    assert buffs(r, '天空之刃')['天空之刃'].crit_rate == pytest.approx((3 + refinement) / 100)
    source = 'weapon:skywardblade'
    _, skill = step(r, bennett.cast_skill())
    assert not skill.state_events
    r, _ = step(r, bennett.cast_burst())
    assert r.equipment_states[BENNETT].effect(source).window
    assert extra_damage(r.party[0].weapon).multiplier == pytest.approx((15 + 5 * refinement) / 100)
    assert not expire_skyward_blade(r, 'bennett').equipment_states[BENNETT].effect(source).window
    # 不在场时施放（后台）不获得破空之势。
    _, off = step(request('bennett', 'skywardblade', energy=60), bennett.cast_burst(), active_index=1)
    assert not off.state_events


def test_skyward_blade_battle_procs_on_normal_and_charged_hits():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('bennett'), weapon=load_weapon('skywardblade')),
               PartyMember(character=load_character('xingqiu'))],
        equipment_states={'bennett': {'energy': 60}}, damage_mode='expected', log_mode='full',
        rotations=[Rotation(steps=[ActionCommand(action=a) for a in ('normal', 'burst', 'normal', 'charged_attack')]
                            + [Wait(frames=720), ActionCommand(action='normal')])]))
    assert out.completed, out.error
    damage = [(e.frame, e.details['skill'], e.details['element']) for e in out.logs if e.kind == 'damage']
    procs = [f for f, name, _ in damage if name == '天空之刃·破空之势']
    attacks = [f for f, name, _ in damage if name.startswith('好运剑')]
    # 爆发前的第一段普攻与 12 秒后的普攻不触发；其余每次普攻、重击命中一帧后各一次。
    assert procs == [f + 1 for f in attacks[1:-1]]
    assert all(element == 'none' for _, name, element in damage if name == '天空之刃·破空之势')


def test_skyward_blade_window_speeds_up_normal_attacks():
    """破空之势期间普通攻击速度 +10%（gcsim AtkSpd）：爆发后的普攻起手间隔变短。"""
    def normal_starts(weapon):
        out = simulate_battle(BattleRequest(
            party=[PartyMember(character=load_character('bennett'), weapon=load_weapon(weapon)),
                   PartyMember(character=load_character('xingqiu'))],
            equipment_states={'bennett': {'energy': 60}}, damage_mode='expected', log_mode='full',
            rotations=[Rotation(steps=[ActionCommand(action=a) for a in ('burst', 'normal', 'normal', 'normal')])]))
        assert out.completed, out.error
        return [e.frame for e in out.logs if e.kind == 'action_start' and e.details.get('action', '').startswith('normal_attack')]
    fast, slow = normal_starts('skywardblade'), normal_starts('favoniussword')
    assert fast[0] == slow[0]
    assert [b - a for a, b in zip(fast, fast[1:])] == [18, 16]
    assert [b - a for a, b in zip(slow, slow[1:])] == [20, 17]
