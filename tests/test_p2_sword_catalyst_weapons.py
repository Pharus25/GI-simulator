"""雾切之回光、灰河渡手、狼牙、流浪乐章：精炼参数、触发条件、叠层、到期与按帧战斗。"""
import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.sucrose import actions as sucrose
from gi_simulator.skills.vesna import actions as vesna
from gi_simulator.skills.vesna.models import VesnaState

VESNA = 10000143
SUCROSE = 10000043


@pytest.mark.parametrize('key,identity', [('mistsplitterreforged', 11509), ('fleuvecendreferryman', 11426),
                                          ('wolffang', 11424), ('thewidsith', 14402)])
def test_registration_and_mechanisms(key, identity):
    registration = equipment_registration(f'weapon:{key}')
    assert registration.identity == identity
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


def vesna_request(key, refinement=1, energy=60, **state):
    r = ActionRequest(action=vesna.cast_skill(), party=[
        PartyMember(character=load_character('vesna'), weapon=load_weapon(key, refinement=refinement)),
        PartyMember(character=load_character('shenhe'))])
    r.character_states[VESNA] = VesnaState(**state)
    r.equipment_states[VESNA] = EquipmentState(energy=energy)
    return r


def step(r, action, **update):
    r = r.model_copy(deep=True, update={'action': action, **update})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def buffs(r, index=0, prefix=''):
    return {b.name: b for b in collect_member_buffs(r, index) if b.name.startswith(prefix)}


def effect(r, owner, source):
    return r.equipment_states.get(owner, EquipmentState()).effect(source)


# ---- 雾切之回光 -----------------------------------------------------------------------------

def emblem(r):
    return next((b.elemental_damage_bonus[Element.ANEMO] for n, b in buffs(r, prefix='雾切之回光·').items()), 0)


@pytest.mark.parametrize('refinement', range(1, 6))
def test_mistsplitter_tiers(refinement):
    r = vesna_request('mistsplitterreforged', refinement, energy=60, mode=True)
    assert buffs(r)['雾切之回光'].all_elemental_damage_bonus == pytest.approx((9 + 3 * refinement) / 100)
    assert emblem(r) == 0
    tiers = [(6 + 2 * refinement) / 100, (12 + 4 * refinement) / 100, (21 + 7 * refinement) / 100]
    r, _ = step(r, vesna.cast_normal_attack(1))  # 巡风列装中普攻为风元素伤害
    assert emblem(r) == pytest.approx(tiers[0])
    r, _ = step(r, vesna.cast_burst())
    assert emblem(r) == pytest.approx(tiers[1])
    low = r.model_copy(deep=True)
    low.equipment_states[VESNA].energy = 0
    assert emblem(low) == pytest.approx(tiers[2])


def test_mistsplitter_conditions():
    from gi_simulator.equipment.weapons.mistsplitter_reforged.mechanics import expire_mistsplitter
    r, _ = step(vesna_request('mistsplitterreforged'), vesna.cast_normal_attack(1))  # 物理普攻
    assert emblem(r) == 0
    assert emblem(vesna_request('mistsplitterreforged', energy=20)) == pytest.approx(.08)
    r, _ = step(vesna_request('mistsplitterreforged', energy=60), vesna.cast_burst())
    assert effect(r, VESNA, 'weapon:mistsplitterreforged').burst
    assert not effect(expire_mistsplitter(r, 'vesna', 'burst'), VESNA, 'weapon:mistsplitterreforged').burst



def test_mistsplitter_energy_stack_for_characters_without_energy():
    # 丝柯克没有元素能量（能量恒为 0），常驻“能量低于 100%”这一层（gcsim 同）。
    r = ActionRequest(action=vesna.cast_skill(), caster_index=1, active_index=1, party=[
        PartyMember(character=load_character('skirk'), weapon=load_weapon('mistsplitterreforged')),
        PartyMember(character=load_character('vesna'))])
    bonus = next(b.elemental_damage_bonus[Element.CRYO] for b in collect_member_buffs(r, 0)
                 if b.name.startswith('雾切之回光·'))
    assert bonus == pytest.approx(.08)

# ---- 灰河渡手 -------------------------------------------------------------------------------

@pytest.mark.parametrize('refinement', range(1, 6))
def test_fleuve_cendre(refinement):
    from gi_simulator.equipment.weapons.fleuve_cendre_ferryman.mechanics import expire_fleuve_cendre
    base = vesna_request('fleuvecendreferryman', refinement)
    plain = calculate_action(base.model_copy(update={'action': vesna.cast_normal_attack(1)})).damages[0].effective_crit_rate
    r, skill = step(base, vesna.cast_skill())
    assert skill.damages[0].effective_crit_rate - plain == pytest.approx((6 + 2 * refinement) / 100)
    assert buffs(r)['灰河渡手·充能'].energy_recharge == pytest.approx((12 + 4 * refinement) / 100)
    assert '灰河渡手·充能' not in buffs(expire_fleuve_cendre(r, 'vesna'))
    r, _ = step(base, vesna.cast_burst())
    assert '灰河渡手·充能' not in buffs(r)


# ---- 狼牙 -----------------------------------------------------------------------------------

def test_wolf_fang_damage_and_stacks():
    from gi_simulator.equipment.weapons.wolf_fang.mechanics import expire_wolf_fang
    source = 'weapon:wolffang'
    base = vesna_request('wolffang', 1)
    normal = calculate_action(base.model_copy(update={'action': vesna.cast_normal_attack(1)})).damages[0]
    r, skill = step(base, vesna.cast_skill())
    assert skill.damages[0].breakdown.damage_bonus_multiplier - normal.breakdown.damage_bonus_multiplier == pytest.approx(.16)
    assert effect(r, VESNA, source).skill == 1 and not effect(r, VESNA, source).skill_ready
    r, again = step(r, vesna.cast_windborne())
    assert effect(r, VESNA, source).skill == 1  # 0.1 秒间隔内不叠层
    r = expire_wolf_fang(r, 'vesna', 'skill_icd')
    r, third = step(r, vesna.cast_windborne())
    assert effect(r, VESNA, source).skill == 2
    assert third.damages[0].effective_crit_rate - skill.damages[0].effective_crit_rate == pytest.approx(.02)
    r, burst = step(r, vesna.cast_burst())
    assert effect(r, VESNA, source).burst == 1 and effect(r, VESNA, source).skill == 2
    assert effect(expire_wolf_fang(r, 'vesna', 'skill'), VESNA, source).skill == 0
    off, _ = step(vesna_request('wolffang'), vesna.cast_skill(), active_index=1)
    assert effect(off, VESNA, source).skill == 0


# ---- 流浪乐章 -------------------------------------------------------------------------------

@pytest.mark.parametrize('theme,field,value', [('recitative', 'attack_percent', .6), ('aria', 'all_elemental_damage_bonus', .48),
                                               ('interlude', 'elemental_mastery', 240)])
def test_widsith_themes(theme, field, value):
    from gi_simulator.equipment.weapons.the_widsith.mechanics import debut, expire_widsith
    r = ActionRequest(action=sucrose.cast_skill(), party=[
        PartyMember(character=load_character('sucrose'), weapon=load_weapon('thewidsith'))])
    r = debut(r, 'sucrose', theme)
    (buff,) = buffs(r, prefix='流浪乐章').values()
    assert getattr(buff, field) == pytest.approx(value)
    again = debut(expire_widsith(r, 'sucrose', 'theme'), 'sucrose', 'aria')
    assert not buffs(again, prefix='流浪乐章')  # 三十秒冷却中
    assert buffs(debut(expire_widsith(expire_widsith(r, 'sucrose', 'theme'), 'sucrose', 'cooldown'), 'sucrose', 'aria'),
                 prefix='流浪乐章·咏叹调')
    with pytest.raises(ValueError):
        debut(r, 'sucrose', 'unknown')


def test_battle_widsith_on_swap_and_cooldown():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('xingqiu')),
               PartyMember(character=load_character('sucrose'), weapon=load_weapon('thewidsith'))],
        rotations=[Rotation(steps=[Swap(actor='sucrose'), Wait(frames=60), Swap(actor='xingqiu'), Swap(actor='sucrose'),
                                   Wait(frames=60)])], log_mode='full'))
    assert out.completed, out.error
    themes = [e for e in out.logs if e.kind == 'weapon_effect' and e.details.get('effect') == 'widsith.theme']
    assert len(themes) == 1
    final = out.final_state['equipment'][str(SUCROSE)]['effects']['weapon:thewidsith']
    assert final['theme'] is not None and not final['ready']


def test_battle_mistsplitter_emblems():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('vesna'), weapon=load_weapon('mistsplitterreforged')),
               PartyMember(character=load_character('shenhe'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), ActionCommand(action='normal'), Wait(frames=30)])],
        log_mode='full'))
    assert out.completed, out.error
    assert out.final_state['equipment'][str(VESNA)]['effects']['weapon:mistsplitterreforged']['normal']
