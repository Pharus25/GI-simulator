"""character rosaria: acceptance tests."""
from enka.enums.gi import Element
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HitContext,
    PartyMember,
    Rotation,
    Wait,
    apply_action_result,
    artifacts_from_stats,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import SkillAction
from gi_simulator.skills.rosaria import CHARACTER_ID, cast_burst, cast_skill
from gi_simulator.skills.rosaria.models import RosariaState


def test_registration_and_upstream_data():
    registration = character_registration('rosaria')
    assert registration.character_id == CHARACTER_ID
    assert registration.energy_max == 60
    resolve(registration.validate_data)(None)


def test_single_hits_and_constellation_upgrades():
    rosa_c0 = PartyMember(character=load_character('rosaria', level=90, ascension=6), constellation=0)
    rosa_c3 = PartyMember(character=load_character('rosaria', level=90, ascension=6), constellation=3)
    rosa_c5 = PartyMember(character=load_character('rosaria', level=90, ascension=6), constellation=5)

    n1 = calculate_action(
        ActionRequest(
            party=[rosa_c0],
            caster_index=0,
            active_index=0,
            action=SkillAction(character_key='rosaria', character_id=CHARACTER_ID, key='normal_attack_1'),
        )
    )
    n3 = calculate_action(
        ActionRequest(
            party=[rosa_c0],
            caster_index=0,
            active_index=0,
            action=SkillAction(character_key='rosaria', character_id=CHARACTER_ID, key='normal_attack_3'),
        )
    )
    assert len(n1.damages) == 1
    assert len(n3.damages) == 2
    assert n3.damages[0].expected == pytest.approx(n3.damages[1].expected)

    # C3 提升战技 3 级，C5 提升爆发 3 级
    skill_c0 = calculate_action(ActionRequest(party=[rosa_c0], caster_index=0, active_index=0, action=cast_skill()))
    skill_c3 = calculate_action(ActionRequest(party=[rosa_c3], caster_index=0, active_index=0, action=cast_skill()))
    assert len(skill_c0.damages) == 2
    assert skill_c3.damages[0].expected > skill_c0.damages[0].expected
    assert skill_c3.damages[1].expected > skill_c0.damages[1].expected

    burst_c0 = calculate_action(ActionRequest(party=[rosa_c0], caster_index=0, active_index=0, action=cast_burst()))
    burst_c5 = calculate_action(ActionRequest(party=[rosa_c5], caster_index=0, active_index=0, action=cast_burst()))
    assert len(burst_c0.damages) == 2
    assert burst_c5.damages[0].expected > burst_c0.damages[0].expected
    assert burst_c5.damages[1].expected > burst_c0.damages[1].expected


def test_a1_a4_and_state_roundtrip():
    rosa = PartyMember(character=load_character('rosaria', level=90, ascension=6), constellation=0)
    ayaka = PartyMember(character=load_character('kamisatoayaka', level=90, ascension=6), constellation=0)

    # 1. nobehind=1 不触发 A1；默认背后命中触发 A1 (+12% 暴击率)
    req_nb = ActionRequest(
        party=[rosa, ayaka],
        caster_index=0,
        active_index=0,
        action=cast_skill(nobehind=1),
        hit_contexts=[HitContext(hit=True), HitContext(hit=True)],
    )
    res_nb = calculate_action(req_nb)
    assert not any(e.effect_id == 'rosaria.a1' for e in res_nb.applied_effects)

    req_behind = ActionRequest(
        party=[rosa, ayaka],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
        hit_contexts=[HitContext(hit=True), HitContext(hit=True)],
    )
    res_behind = calculate_action(req_behind)
    assert any(e.effect_id == 'rosaria.a1' for e in res_behind.applied_effects)
    # 第二段在首段命中后吃到 A1 +12% 暴击率
    assert any('聆听忏悔的幽影' in u.name and u.values.get('crit_rate') == pytest.approx(0.12)
               for u in res_behind.damages[1].buff_usages)

    # 2. 施放爆发触发 A4：基础 5% + A1 12% = 17%，17% * 0.15 = 2.55% 给除自己外的队友
    req_after_e = apply_action_result(req_behind, res_behind)
    res_q = calculate_action(req_after_e.model_copy(update={'action': cast_burst()}))
    a4_effects = [e for e in res_q.applied_effects if e.effect_id == 'rosaria.a4']
    assert len(a4_effects) == 1
    assert a4_effects[0].target_index == 1
    assert a4_effects[0].buff.crit_rate == pytest.approx((0.05 + 0.12) * 0.15)

    req_after_q = apply_action_result(req_after_e, res_q)
    state = req_after_q.character_states[CHARACTER_ID]
    assert state.a1_active is True
    assert state.a4_active is True
    assert state.a4_crit_rate == pytest.approx((0.05 + 0.12) * 0.15 * 100.0)

    restored = RosariaState.model_validate_json(state.model_dump_json())
    assert restored == state


def test_c1_c4_c6_explicit_hooks():
    rosa_c6 = PartyMember(character=load_character('rosaria', level=90, ascension=6), constellation=6)
    req = ActionRequest(
        party=[rosa_c6],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
        hit_contexts=[HitContext(hit=True, critical=True), HitContext(hit=True, critical=True)],
    )
    res_skill = calculate_action(req)
    # C4 每次战技至多回能一次 (+5)
    c4_events = [e for e in res_skill.energy_events if e.reason == '苦痛恩典']
    assert len(c4_events) == 1
    assert c4_events[0].amount == pytest.approx(5.0)
    # C1 暴击后触发普通攻击增伤
    assert any(e.effect_id == 'rosaria.c1_dmg' for e in res_skill.applied_effects)

    req_after_e = apply_action_result(req, res_skill)
    res_q = calculate_action(
        req_after_e.model_copy(update={
            'action': cast_burst(),
            'hit_contexts': [HitContext(hit=True, critical=True), HitContext(hit=True, critical=True)],
        })
    )
    c6_effects = [e for e in res_q.applied_effects if e.effect_id == 'rosaria.c6']
    assert len(c6_effects) >= 1
    assert c6_effects[0].buff.elemental_resistance_shred[Element.NONE] == pytest.approx(0.20)


def test_battle_c0_vs_c2_ticks_and_c1_speed():
    def run_burst(cons: int):
        return simulate_battle(
            BattleRequest(
                party=[PartyMember(character=load_character('rosaria'), constellation=cons)],
                equipment_states={'rosaria': {'energy': 60}},
                rotations=[
                    Rotation(
                        steps=[
                            ActionCommand(actor='rosaria', action=cast_burst()),
                            Wait(frames=800),
                        ]
                    )
                ],
            )
        )

    res_c0 = run_burst(0)
    res_c2 = run_burst(2)
    assert res_c0.error is None
    assert res_c2.error is None
    # C0: 2 initial + 4 DoT = 6 hits; C2: 2 initial + 6 DoT = 8 hits
    c0_ticks = [l for l in res_c0.logs if l.kind == 'damage' and l.details.get('action') == 'lance_tick']
    c2_ticks = [l for l in res_c2.logs if l.kind == 'damage' and l.details.get('action') == 'lance_tick']
    assert len(c0_ticks) == 4
    assert len(c2_ticks) == 6
    assert [t.frame for t in c0_ticks] == [176, 296, 416, 536]
    assert [t.frame for t in c2_ticks] == [176, 296, 416, 536, 656, 776]


def test_battle_c1_attack_speed_only_during_normal_attack_state():
    # 一命攻速（暴击后 4 秒）：gcsim 只在普通攻击状态中生效，战技后的首段普攻不加速，第二段起加速。
    def normal_starts(cons):
        build = artifacts_from_stats(main_stats=dict(sands='attack_percent', goblet='physical_damage_bonus',
                                                     circlet='crit_rate'), substats={'crit_rate': 100})
        party = [PartyMember(character=load_character('rosaria'), constellation=cons, artifacts=build)]
        steps = [ActionCommand(action='normal'), ActionCommand(action='skill')] + \
            [ActionCommand(action='normal')] * 3 + [Wait(frames=60)]
        out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
        assert out.completed, out.error
        skill = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill')
        return [e.frame for e in out.logs if e.kind == 'action_start' and e.frame > skill
                and e.details['action'].startswith('normal_attack_')]
    c1, c0 = normal_starts(1), normal_starts(0)
    assert c1[1] - c1[0] == c0[1] - c0[0]
    assert c1[2] - c1[1] < c0[2] - c0[1]
