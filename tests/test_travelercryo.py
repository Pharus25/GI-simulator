"""旅行者（冰）机制测试：显式动作、天赋、命座、重击·真月、空/荧差异与按帧战斗。"""
from enka.enums.gi import Element
import pytest

from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Skill, Swap, Wait,
    apply_action_result, calculate_action, load_character, simulate_battle,
)
from gi_simulator.catalog.characters import FISCHL, KAEDEHARAKAZUHA, TRAVELERCRYO
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.reactions import (
    ReactionContribution, ReactionDamageBreakdown, ReactionDamageResolvedEvent,
    ReactionDamageResult,
)
from gi_simulator.skills.traveler_cryo.actions import (
    cast_burst, cast_charged_attack, cast_crystal_tick, cast_high_plunge, cast_normal_attack,
    cast_skill,
)
from gi_simulator.skills.traveler_cryo.definition import DEFINITION
from gi_simulator.skills.traveler_cryo.mechanics import expire_traveler_cryo, on_event, on_reaction_damage
from gi_simulator.skills.traveler_cryo.models import TravelerCryoState

ID = TRAVELERCRYO.character_id


def _party(*, cons=0, ascension=6, level=90, variant=None, attack_buff=0.0, extra_buffs=(), state=None,
           extra_members=()):
    traveler = load_character('travelercryo', level=level, ascension=ascension)
    extra = list(extra_buffs)
    if attack_buff:
        extra.append(Buff(name='test_atk', flat_attack=attack_buff))
    members = [PartyMember(character=traveler, constellation=cons, variant=variant, buffs=extra), *extra_members]
    states = {ID: state} if state is not None else {}
    return members, states


def _reaction_event(source_id: int, reaction: Reaction = Reaction.STELLAR_CONDUCT) -> ReactionDamageResolvedEvent:
    breakdown = ReactionDamageBreakdown(
        reaction=reaction,
        origin='direct',
        element=Element.CRYO,
        reaction_multiplier=1.0,
        weights=[1.0],
    )
    contrib = ReactionContribution(
        source_id=source_id,
        non_critical=1000.0,
        critical=1000.0,
        crit_rate=0.0,
        crit_damage=0.5,
        base_damage=1000.0,
        mastery_bonus=0.0,
        resistance_multiplier=0.9,
    )
    res = ReactionDamageResult(
        non_critical=1000.0,
        critical=1000.0,
        expected=1000.0,
        effective_crit_rate=0.0,
        effective_crit_damage=0.5,
        breakdown=breakdown,
        contributions=[contrib],
    )
    return ReactionDamageResolvedEvent(source_id=source_id, result=res)


def test_explicit_actions_and_request_immutability():
    cryo_probe = Buff(name='cryo_probe', elemental_damage_bonus={Element.CRYO: 50.0})
    members, _ = _party(cons=0, ascension=6, extra_buffs=(cryo_probe,))
    req = ActionRequest(party=members, action=cast_skill())
    snapshot = req.model_copy(deep=True)
    res = calculate_action(req)
    assert req == snapshot
    assert res.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.5)
    assert res.damages[0].breakdown.skill_multiplier == pytest.approx(DEFINITION.parameter('combat2', 'param1', 10))
    assert res.character_states[ID].skill_active is True

    req2 = apply_action_result(req, res)
    for _ in range(3):
        tick_res = calculate_action(req2.model_copy(update={'action': cast_crystal_tick()}))
        req2 = apply_action_result(req2, tick_res)
    assert req2.character_states[ID].frostglow == 3

    burst_res = calculate_action(req2.model_copy(update={'action': cast_burst()}))
    assert len(burst_res.damages) == 3
    expected_mult = (DEFINITION.parameter('combat3', 'param1', 10)
                     + 3 * DEFINITION.parameter('combat3', 'param2', 10))
    assert burst_res.damages[0].breakdown.skill_multiplier == pytest.approx(expected_mult)
    assert burst_res.character_states[ID].frostglow == 0

    # 满 8 层寒辉与辉映·星超导
    state8 = TravelerCryoState(frostglow=8, radiance='stellar_conduct')
    req8 = ActionRequest(party=members, action=cast_burst(), character_states={ID: state8})
    burst8 = calculate_action(req8)
    assert len(burst8.damages) == 5
    expected_ssc = (DEFINITION.parameter('combat3', 'param8', 10)
                    + 8 * DEFINITION.parameter('combat3', 'param9', 10))
    assert burst8.contributions[0].base_damage > 0 if hasattr(burst8, 'contributions') else True
    assert burst8.damages[0].breakdown.reaction == Reaction.STELLAR_CONDUCT
    atk = resolve_member_stats(req8, 0)['attack']
    assert burst8.damages[0].contributions[0].base_damage == pytest.approx(atk * expected_ssc)


def test_a1_conversion_and_non_override():
    bennett = PartyMember(character=load_character('bennett'), constellation=6)
    cryo_probe = Buff(name='cryo_probe', elemental_damage_bonus={Element.CRYO: 40.0})
    state = TravelerCryoState(skill_active=True, radiance='stellar_conduct')
    members, states = _party(ascension=6, extra_buffs=(cryo_probe,), state=state, extra_members=(bennett,))
    # 即使有班尼特 6 命，普攻/下落仍为冰伤且倍率 +80%
    for action, base_comp in (
        (cast_normal_attack(1), 'normal_attack_1'),
        (cast_high_plunge(), 'high_plunge'),
    ):
        res = calculate_action(ActionRequest(party=members, action=action, character_states=states))
        assert res.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.4)
        expected_mult = DEFINITION.damage(base_comp, 10, 'final').multiplier + 0.8
        assert res.damages[0].breakdown.skill_multiplier == pytest.approx(expected_mult)

    # 不生效：未突破一 / 寒星不在场 / 非星超导
    members_a0, _ = _party(ascension=0, level=20, extra_buffs=(cryo_probe,), state=state)
    res_a0 = calculate_action(ActionRequest(party=members_a0, action=cast_normal_attack(1), character_states=states))
    assert res_a0.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0)
    assert res_a0.damages[0].breakdown.skill_multiplier == pytest.approx(
        DEFINITION.damage('normal_attack_1', 10, 'final').multiplier
    )

    res_no_star = calculate_action(ActionRequest(
        party=members, action=cast_normal_attack(1),
        character_states={ID: TravelerCryoState(skill_active=False, radiance='stellar_conduct')},
    ))
    assert res_no_star.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0)

    res_swirl = calculate_action(ActionRequest(
        party=members, action=cast_normal_attack(1),
        character_states={ID: TravelerCryoState(skill_active=True, radiance='stellar_swirl')},
    ))
    assert res_swirl.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0)


def test_a4_em_conversion_and_cap():
    members_a0, _ = _party(ascension=0, level=20, attack_buff=500.0)
    req_a0 = ActionRequest(party=members_a0, action=cast_skill())
    assert resolve_member_stats(req_a0, 0)['elemental_mastery'] == pytest.approx(75.0)

    members_a4, _ = _party(ascension=4, level=60, attack_buff=500.0)
    req_a4 = ActionRequest(party=members_a4, action=cast_skill())
    non_extra_atk = resolve_member_stats(req_a4, 0, non_extra=True)['attack']
    expected_em = 75.0 + min(160.0, non_extra_atk * 0.08)
    assert resolve_member_stats(req_a4, 0)['elemental_mastery'] == pytest.approx(expected_em)

    # 封顶 160
    members_cap, _ = _party(ascension=4, level=60, attack_buff=3000.0)
    req_cap = ActionRequest(party=members_cap, action=cast_skill())
    assert resolve_member_stats(req_cap, 0)['elemental_mastery'] == pytest.approx(75.0 + 160.0)


def test_a3_stellar_base_bonus():
    members, _ = _party(ascension=6, attack_buff=1000.0)
    req_probe = ActionRequest(party=members, action=cast_skill())
    atk = resolve_member_stats(req_probe, 0)['attack']
    expected_bonus = min(7.0, atk / 100.0 * 0.35) / 100.0

    res = calculate_action(ActionRequest(
        party=members,
        action=Skill(name='direct_ssc', multiplier=100, element='cryo', reaction_damage=Reaction.STELLAR_CONDUCT),
        character_states={ID: TravelerCryoState()},
    ))
    usage = [u for u in res.damages[0].contributions[0].buff_usages if u.name == '星耀祝礼·幻变冰镜'][0]
    assert usage.values['reaction.base_damage_bonus'] == pytest.approx(expected_bonus)

    # 非星烁反应不加（普通冰伤不吃星耀祝礼）
    res_plain = calculate_action(ActionRequest(
        party=members,
        action=Skill(name='plain_cryo', multiplier=100, element='cryo'),
        character_states={ID: TravelerCryoState()},
    ))
    assert res_plain.damages[0].breakdown.skill_multiplier == pytest.approx(1.0)


def test_c1_energy_and_icd():
    members_c0, _ = _party(cons=0)
    req_c0 = ActionRequest(party=members_c0, action=cast_skill(), character_states={ID: TravelerCryoState()})
    eff_c0 = ActionEffects()
    on_reaction_damage(req_c0, _reaction_event(ID), eff_c0)
    assert eff_c0.energy_events == []

    members_c1, _ = _party(cons=1)
    req_c1 = ActionRequest(party=members_c1, action=cast_skill(), character_states={ID: TravelerCryoState()})
    eff_ally = ActionEffects()
    on_reaction_damage(req_c1, _reaction_event(FISCHL.character_id), eff_ally)
    assert eff_ally.energy_events == []

    eff1 = ActionEffects()
    on_reaction_damage(req_c1, _reaction_event(ID), eff1)
    assert len(eff1.energy_events) == 1 and eff1.energy_events[0].amount == 5.0
    assert req_c1.character_states[ID].c1_ready is False

    # 限频中不触发，到期后恢复
    eff2 = ActionEffects()
    on_reaction_damage(req_c1, _reaction_event(ID), eff2)
    assert eff2.energy_events == []

    req_reset = expire_traveler_cryo(req_c1, 'c1_icd')
    eff3 = ActionEffects()
    on_reaction_damage(req_reset, _reaction_event(ID), eff3)
    assert len(eff3.energy_events) == 1


def test_c2_em_and_upgrade():
    fischl = PartyMember(character=load_character('fischl'))
    members_c1, _ = _party(cons=1, extra_members=(fischl,))
    req_c1_in = ActionRequest(party=members_c1, active_index=1, action=cast_crystal_tick(),
                              character_states={ID: TravelerCryoState(skill_active=True)})
    req_c1 = apply_action_result(req_c1_in, calculate_action(req_c1_in))
    assert req_c1.character_states[ID].c2_targets == {}

    members_c2, _ = _party(cons=2, extra_members=(fischl,))
    req_c2_in = ActionRequest(party=members_c2, active_index=1, action=cast_crystal_tick(),
                              character_states={ID: TravelerCryoState(skill_active=True)})
    req_c2 = apply_action_result(req_c2_in, calculate_action(req_c2_in))
    assert req_c2.character_states[ID].c2_targets[FISCHL.character_id] is False
    assert resolve_member_stats(req_c2, 1)['elemental_mastery'] == pytest.approx(60.0)

    # 触发星烁反应后升为 120
    eff = ActionEffects()
    on_event(req_c2, ReactionEvent(source_id=FISCHL.character_id, reaction=Reaction.STELLAR_CONDUCT,
                                   elements={Element.CRYO, Element.ELECTRO}), eff)
    assert req_c2.character_states[ID].c2_targets[FISCHL.character_id] is True
    assert resolve_member_stats(req_c2, 1)['elemental_mastery'] == pytest.approx(120.0)

    # 到期后清除
    req_expired = expire_traveler_cryo(req_c2, f'c2.{FISCHL.character_id}')
    assert FISCHL.character_id not in req_expired.character_states[ID].c2_targets
    assert resolve_member_stats(req_expired, 1)['elemental_mastery'] == pytest.approx(0.0)


def test_c6_other_members_stellar_bonus():
    kazuha = PartyMember(character=load_character('kaedeharakazuha'))
    state = TravelerCryoState(frostglow=8)
    members_c5, _ = _party(cons=5, state=state, extra_members=(kazuha,))
    req_c5_in = ActionRequest(party=members_c5, action=cast_burst(), character_states={ID: state.model_copy()})
    req_c5 = apply_action_result(req_c5_in, calculate_action(req_c5_in))
    assert req_c5.character_states[ID].c6_bonus == 0.0

    members_c6, _ = _party(cons=6, state=state, extra_members=(kazuha,))
    req_c6_in = ActionRequest(party=members_c6, action=cast_burst(), character_states={ID: state.model_copy()})
    req_c6 = apply_action_result(req_c6_in, calculate_action(req_c6_in))
    assert req_c6.character_states[ID].c6_bonus == pytest.approx(40.0)

    # 其他角色享受 40%，旅行者自身不享受
    res_ally = calculate_action(ActionRequest(
        party=members_c6,
        caster_index=1,
        action=Skill(name='ally_ssc', multiplier=100, element='cryo', reaction_damage=Reaction.STELLAR_SWIRL),
        character_states=req_c6.character_states,
    ))
    assert res_ally.damages[0].contributions[0].buff_usages[0].values['reaction.damage_bonus'] == pytest.approx(0.4)

    res_self = calculate_action(ActionRequest(
        party=members_c6,
        caster_index=0,
        action=Skill(name='self_ssc', multiplier=100, element='cryo', reaction_damage=Reaction.STELLAR_SWIRL),
        character_states=req_c6.character_states,
    ))
    assert 'reaction.damage_bonus' not in res_self.damages[0].contributions[0].buff_usages[0].values

    req_c6_exp = expire_traveler_cryo(req_c6, 'c6')
    assert req_c6_exp.character_states[ID].c6_bonus == 0.0


def test_true_moon_charged_attack():
    cryo_probe = Buff(name='cryo_probe', elemental_damage_bonus={Element.CRYO: 30.0})
    state = TravelerCryoState(skill_active=True, icepoint=3, radiance='none')
    members, _ = _party(ascension=6, extra_buffs=(cryo_probe,), state=state)
    res = calculate_action(ActionRequest(party=members, action=cast_charged_attack(), character_states={ID: state}))
    assert res.character_states[ID].icepoint == 0
    assert res.character_states[ID].frostglow == 2
    assert res.character_states[ID].true_moon_ready is False
    for i, dmg in enumerate(res.damages):
        assert dmg.breakdown.damage_bonus_multiplier == pytest.approx(1.3)
        comp = 'charged_attack_hit_1' if i == 0 else 'charged_attack_hit_2'
        assert dmg.breakdown.skill_multiplier == pytest.approx(
            DEFINITION.damage(comp, 10, 'final').multiplier + 1.4
        )

    # 冷却中为普通物理重击
    res_cd = calculate_action(ActionRequest(
        party=members, action=cast_charged_attack(),
        character_states={ID: TravelerCryoState(skill_active=True, icepoint=3, true_moon_ready=False)},
    ))
    assert res_cd.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0)


def test_battle_c4_duration_and_variant_frames():
    def run_battle(cons, variant=None):
        members = [PartyMember(character=load_character('travelercryo'), constellation=cons, variant=variant)]
        return simulate_battle(BattleRequest(
            party=members,
            log_mode='full',
            rotations=[Rotation(steps=[
                ActionCommand(actor=ID, action='skill'),
                ActionCommand(actor=ID, action='normal_attack_1'),
                Swap(actor=ID),
            ])],
        ))

    res_lumine = run_battle(0, 'lumine')
    res_aether = run_battle(0, 'aether')
    assert res_lumine.completed, res_lumine.error
    assert res_aether.completed, res_aether.error
    n1_lumine = [e for e in res_lumine.logs if e.kind == 'damage' and e.details.get('action') == 'normal_attack_1'][0]
    n1_aether = [e for e in res_aether.logs if e.kind == 'damage' and e.details.get('action') == 'normal_attack_1'][0]
    assert n1_lumine.frame - n1_aether.frame == 3

    def run_c4(cons):
        members = [PartyMember(character=load_character('travelercryo'), constellation=cons)]
        res = simulate_battle(BattleRequest(
            party=members,
            log_mode='full',
            rotations=[Rotation(steps=[
                ActionCommand(actor=ID, action='skill'),
                Wait(frames=920),
            ])],
        ))
        assert res.completed, res.error
        return res

    c3_crystals = [e for e in run_c4(3).logs if e.kind == 'damage' and e.details.get('action') == 'crystal_pair']
    c4_crystals = [e for e in run_c4(4).logs if e.kind == 'damage' and e.details.get('action') == 'crystal_pair']
    assert len(c3_crystals) == 8
    assert len(c4_crystals) == 10


def test_battle_true_moon_charged_attack_still_triggers_coordinated_crystal():
    """重击·真月在辉映·星超导下改为星烁反应伤害，但仍算重击命中，会触发栗烈寒星的协同冰晶。"""
    result = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('fischl')), PartyMember(character=load_character('travelercryo'))],
        character_states={ID: TravelerCryoState(icepoint=3)},
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(actor=10000031, action='skill'),
            Swap(actor=ID),
            ActionCommand(actor=ID, action='skill'),
            Wait(frames=60),
            ActionCommand(actor=ID, action='charged_attack'),
            Wait(frames=60),
        ])],
    ))
    assert result.completed, result.error
    hits = [(e.details['skill'], e.frame) for e in result.logs if e.kind == 'damage']
    charged = [frame for name, frame in hits if name.endswith('真月')]
    crystals = [frame for name, frame in hits if '冰晶' in name]
    # 命中后 3 帧发射、再飞行 9 帧；第二击在 0.2 秒限频内不再触发
    assert len(charged) == 2
    assert crystals == [charged[0] + 12]
