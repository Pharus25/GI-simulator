"""白湖冬羽：精炼参数、战技命中叠层（含后台与 0.1 秒限频）、独立计时、3 层星烁暴伤与回能（3.5 秒限频）、按帧战斗。"""
import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    SimulationRequest,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.engine.actions import HitContext
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.runtime import _member_context
from gi_simulator.equipment.weapons.whitelake_frostfeather.mechanics import (
    WhitelakeFrostfeather,
    expire_whitelake,
)
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.reactions import (
    ReactionContribution,
    ReactionDamageBreakdown,
    ReactionDamageResolvedEvent,
    ReactionDamageResult,
)
from gi_simulator.skills.kazuha import actions as kazuha
from gi_simulator.skills.xingqiu import actions as xingqiu

KAZUHA = 10000047
XINGQIU = 10000025
SOURCE = 'weapon:whitelakefrostfeather'


def _request(refinement=1, *, active=0):
    return ActionRequest(
        action=kazuha.cast_skill(),
        caster_index=0,
        active_index=active,
        party=[
            PartyMember(character=load_character('kaedeharakazuha'),
                        weapon=load_weapon('whitelakefrostfeather', refinement=refinement)),
            PartyMember(character=load_character('xingqiu')),
        ],
    )


def _step(req, action=None, *, caster=0, hit=True):
    if action is None:
        action = kazuha.cast_skill()
    req = req.model_copy(deep=True, update={
        'action': action,
        'caster_index': caster,
        'hit_contexts': None if hit else [HitContext(hit=False)],
    })
    result = calculate_action(req)
    return apply_action_result(req, result), result


def _state(req):
    return req.equipment_states.get(KAZUHA, EquipmentState()).effect(SOURCE)


def _attack_percent(req):
    buffs = resolve_member_snapshot(req, 0).buffs
    return sum(b.attack_percent for b in buffs if b.name.startswith('白湖冬羽·'))


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.key == 'whitelakefrostfeather'
    assert registration.identity == 11520
    assert registration.metadata.weapon_type == 'WEAPON_SWORD_ONE_HAND'
    assert registration.metadata.rarity == 5
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])
    for refinement in range(1, 6):
        load_weapon('whitelakefrostfeather', refinement=refinement)


def _direct_stellar_cd(req, skill):
    return calculate_damage(SimulationRequest(
        character=req.party[0].character,
        weapon=req.party[0].weapon,
        equipment_state=req.equipment_states.get(KAZUHA, EquipmentState()),
        skill=skill,
    )).effective_crit_damage


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_stacking_and_stellar_crit_damage(refinement):
    atk_per_stack = (6 + 2 * refinement) / 100
    stellar_cd = (35 + 15 * refinement) / 100

    req = _request(refinement)
    direct_conduct = Skill(
        name='直伤星超导', element='cryo', damage_type='skill',
        scaling_stat='attack', multiplier=100, reaction_damage=Reaction.STELLAR_CONDUCT,
    )
    direct_swirl = Skill(
        name='直伤星扩散', element='anemo', damage_type='skill',
        scaling_stat='attack', multiplier=100, reaction_damage=Reaction.STELLAR_SWIRL,
    )

    base_cd_conduct = _direct_stellar_cd(req, direct_conduct)
    base_cd_swirl = _direct_stellar_cd(req, direct_swirl)

    # 第 1 层
    req, _ = _step(req)
    assert sum(_state(req).slots) == 1
    assert _state(req).stack_ready is False
    assert _attack_percent(req) == pytest.approx(atk_per_stack)
    # 0.1 秒限频内再次命中不叠层
    req, _ = _step(req)
    assert sum(_state(req).slots) == 1

    # 冷却结束后第 2 层
    req = expire_whitelake(req, 'kaedeharakazuha', 'stack_icd')
    req, _ = _step(req)
    assert sum(_state(req).slots) == 2
    assert _attack_percent(req) == pytest.approx(2 * atk_per_stack)
    # 不足 3 层，星烁暴伤不生效
    assert _direct_stellar_cd(req, direct_conduct) == pytest.approx(base_cd_conduct)
    assert _direct_stellar_cd(req, direct_swirl) == pytest.approx(base_cd_swirl)

    # 第 3 层：星烁暴伤生效
    req = expire_whitelake(req, 'kaedeharakazuha', 'stack_icd')
    req, _ = _step(req)
    assert sum(_state(req).slots) == 3
    assert _state(req).next_slot == 0
    assert _attack_percent(req) == pytest.approx(3 * atk_per_stack)
    assert _direct_stellar_cd(req, direct_conduct) == pytest.approx(base_cd_conduct + stellar_cd)
    assert _direct_stellar_cd(req, direct_swirl) == pytest.approx(base_cd_swirl + stellar_cd)

    # 满层替换最早一层（槽位 0）
    req = expire_whitelake(req, 'kaedeharakazuha', 'stack_icd')
    req, _ = _step(req)
    assert sum(_state(req).slots) == 3
    assert _state(req).next_slot == 1

    # 槽位 0 独立到期 -> 降至 2 层，星烁暴伤失效
    req = expire_whitelake(req, 'kaedeharakazuha', 'stack0')
    assert _state(req).slots == [False, True, True]
    assert _attack_percent(req) == pytest.approx(2 * atk_per_stack)
    assert _direct_stellar_cd(req, direct_conduct) == pytest.approx(base_cd_conduct)


def test_non_triggers_and_off_field():
    # 非战技命中不叠层
    req, _ = _step(_request(), kazuha.cast_normal_attack(1))
    assert sum(_state(req).slots) == 0
    req, _ = _step(req, kazuha.cast_burst())
    assert sum(_state(req).slots) == 0
    # 未命中不叠层
    req, _ = _step(req, kazuha.cast_skill(), hit=False)
    assert sum(_state(req).slots) == 0
    # 他人战技命中不叠层
    req, _ = _step(req, xingqiu.cast_skill(), caster=1)
    assert sum(_state(req).slots) == 0

    # 后台装备者战技命中也能叠层
    off_field_req, _ = _step(_request(active=1), kazuha.cast_skill(), caster=0)
    assert sum(_state(off_field_req).slots) == 1


@pytest.mark.parametrize('refinement', range(1, 6))
def test_energy_refund_requires_three_stacks_and_icd(refinement):
    expected_energy = 3.5 + 0.5 * refinement
    weapon = WhitelakeFrostfeather()
    req = _request(refinement, active=1)

    # 2 层时触发星烁反应不回能
    for _ in range(2):
        req = expire_whitelake(req, 'kaedeharakazuha', 'stack_icd')
        req, _ = _step(req)
    assert sum(_state(req).slots) == 2
    ctx = _member_context(req, 0)
    ev = ReactionEvent(reaction=Reaction.STELLAR_SWIRL, source_id=KAZUHA, elements=('cryo', 'anemo'))
    assert weapon.on_event(ctx, req, ev).energy_events == []

    # 达到 3 层后，后台触发星烁反应回能，并进入 3.5 秒冷却
    req = expire_whitelake(req, 'kaedeharakazuha', 'stack_icd')
    req, _ = _step(req)
    assert sum(_state(req).slots) == 3
    effects = weapon.on_event(_member_context(req, 0), req, ev)
    assert len(effects.energy_events) == 1
    assert effects.energy_events[0].amount == pytest.approx(expected_energy)
    assert effects.energy_events[0].target_id == KAZUHA

    # 他人触发不回能
    other_ev = ReactionEvent(reaction=Reaction.STELLAR_CONDUCT, source_id=XINGQIU, elements=('cryo', 'electro'))
    assert weapon.on_event(_member_context(req, 0), req, other_ev).energy_events == []

    # 冷却未结束时不回能
    req_cd = req.model_copy(deep=True)
    req_cd.equipment_states[KAZUHA].effects[SOURCE] = _state(req).model_copy(update={'energy_ready': False})
    dmg_event = ReactionDamageResolvedEvent(
        source_id=KAZUHA,
        result=ReactionDamageResult(
            non_critical=100, critical=200, expected=150,
            effective_crit_rate=0.5, effective_crit_damage=1.0,
            breakdown=ReactionDamageBreakdown(
                reaction=Reaction.STELLAR_CONDUCT, origin='direct',
                element=Element.CRYO, reaction_multiplier=1.0, weights=[1.0],
            ),
            contributions=[ReactionContribution(
                source_id=KAZUHA, non_critical=100, critical=200,
                crit_rate=0.5, crit_damage=1.0, base_damage=100,
                mastery_bonus=0.0, resistance_multiplier=0.9,
            )],
        ),
    )
    assert weapon.on_reaction_damage(_member_context(req_cd, 0), req_cd, dmg_event).energy_events == []

    # 冷却结束后造成星烁伤害可回能
    req_ready = expire_whitelake(req_cd, 'kaedeharakazuha', 'energy_icd')
    effects2 = weapon.on_reaction_damage(_member_context(req_ready, 0), req_ready, dmg_event)
    assert len(effects2.energy_events) == 1
    assert effects2.energy_events[0].amount == pytest.approx(expected_energy)


def test_battle_independent_stacks_and_stellar_reaction():
    kuki_id = 10000065
    out = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('odette')),
            PartyMember(character=load_character('sandrone')),
            PartyMember(character=load_character('kukishinobu'),
                        weapon=load_weapon('whitelakefrostfeather', refinement=1)),
        ],
        rotations=[Rotation(steps=[
            ActionCommand(actor='odette', action='skill'),
            ActionCommand(actor='odette', action='burst'),
            Swap(actor='kukishinobu'),
            ActionCommand(actor='kukishinobu', action='skill'),
            Swap(actor='odette'),
            Wait(frames=1400),
        ])],
        log_mode='full',
    ))
    assert out.completed, out.error

    stack_events = [
        (e.frame, e.details['key'])
        for e in out.logs
        if e.kind == 'state' and e.details.get('key', '').startswith('whitelakefrostfeather.stack')
        and e.details['key'] != 'whitelakefrostfeather.stack_icd'
    ]
    stack_expiries = [
        (e.frame, e.details['key'])
        for e in out.logs
        if e.kind == 'state_expire' and e.details.get('key', '').startswith('whitelakefrostfeather.stack')
        and e.details['key'] != 'whitelakefrostfeather.stack_icd'
    ]
    # 3 层分别在各自命中帧 + 480 帧后独立到期
    assert len(stack_events) >= 3
    for frame, key in stack_events[-3:]:
        assert (frame + 480, key) in stack_expiries

    icd_events = [e.frame for e in out.logs if e.kind == 'state' and e.details.get('key') == 'whitelakefrostfeather.stack_icd']
    icd_expiries = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details.get('key') == 'whitelakefrostfeather.stack_icd']
    assert icd_events and icd_expiries[0] == icd_events[0] + 6

    energy_events = [e.frame for e in out.logs if e.kind == 'state' and e.details.get('key') == 'whitelakefrostfeather.energy_icd']
    energy_expiries = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details.get('key') == 'whitelakefrostfeather.energy_icd']
    assert energy_events and energy_expiries[0] == energy_events[0] + 210

    assert out.final_state['equipment'][str(kuki_id)]['effects'][SOURCE]['slots'] == [False, False, False]
