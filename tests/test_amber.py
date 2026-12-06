"""character amber: acceptance tests."""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.models.actions import SkillAction
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.amber import CHARACTER_ID, cast_burst, cast_charged_attack, cast_skill
from gi_simulator.skills.amber.actions import bunny_explode, burst_arrow, charged_attack, normal_attack_1
from gi_simulator.skills.amber.models import AmberState


def test_registration_and_upstream_data():
    registration = character_registration('amber')
    resolve(registration.validate_data)(None)


def test_single_hit_and_talent_upgrades():
    amber_c0 = PartyMember(character=load_character('amber', level=90, ascension=6), constellation=0)
    amber_c5 = PartyMember(character=load_character('amber', level=90, ascension=6), constellation=5)
    req_c0 = ActionRequest(party=[amber_c0], caster_index=0, active_index=0, action=cast_skill())
    req_c5 = ActionRequest(party=[amber_c5], caster_index=0, active_index=0, action=cast_skill())

    n1 = calculate_action(ActionRequest(party=[amber_c0], caster_index=0, active_index=0,
                                          action=SkillAction(character_key='amber', character_id=CHARACTER_ID, key='normal_attack_1'))).damages[0]
    ca = calculate_action(ActionRequest(party=[amber_c0], caster_index=0, active_index=0,
                                          action=cast_charged_attack(hold=1))).damages[0]
    assert n1.expected > 0
    assert ca.expected > n1.expected

    # C3 upgrades burst (+3), C5 upgrades skill (+3)
    burst_c0 = calculate_action(req_c0.model_copy(update={'action': cast_burst(level=10)}))
    burst_c5 = calculate_action(req_c5.model_copy(update={'action': cast_burst(level=10)}))
    assert len(burst_c0.damages) == 18
    assert burst_c5.damages[0].expected > burst_c0.damages[0].expected

    # A1 gives +10% CR to burst
    assert any('百发百中' in u.name and u.values.get('crit_rate') == pytest.approx(0.1)
               for u in burst_c0.damages[0].buff_usages)

    # C6 gives +15% ATK to party
    req_c6 = ActionRequest(
        party=[PartyMember(character=load_character('amber', level=90, ascension=6), constellation=6)],
        caster_index=0,
        active_index=0,
        action=cast_burst(level=10),
    )
    burst_c6 = calculate_action(req_c6)
    assert any(e.effect_id == 'amber.c6' for e in burst_c6.applied_effects)


def test_c1_two_arrows_and_a4_weakspot():
    amber_c1 = PartyMember(character=load_character('amber', level=90, ascension=6), constellation=1)
    req_no_ws = ActionRequest(
        party=[amber_c1],
        caster_index=0,
        active_index=0,
        action=cast_charged_attack(hold=1, weakspot=0),
    )
    res_no_ws = calculate_action(req_no_ws)
    assert len(res_no_ws.damages) == 2
    assert res_no_ws.damages[1].expected == pytest.approx(res_no_ws.damages[0].expected * 0.2, rel=1e-6)

    req = ActionRequest(
        party=[amber_c1],
        caster_index=0,
        active_index=0,
        action=cast_charged_attack(hold=1, weakspot=1),
    )
    res = calculate_action(req)
    assert len(res.damages) == 2
    assert any(e.effect_id == 'amber.a4' for e in res.applied_effects)

    next_req = apply_action_result(req, res)
    assert next_req.character_states[CHARACTER_ID].a4_active is True

    # JSON roundtrip for AmberState
    dumped = next_req.character_states[CHARACTER_ID].model_dump_json()
    restored = AmberState.model_validate_json(dumped)
    assert restored.a4_active is True


def test_c2_manual_explode_and_c4_charges_in_battle():
    # C0: natural bunny explosion at 45 + 484 + 1 = 530 frames, generates 4 pyro particles
    res_c0 = simulate_battle(
        BattleRequest(
            party=[PartyMember(character=load_character('amber'), constellation=0)],
            equipment_states={'amber': {'energy': 0}},
            rotations=[
                Rotation(steps=[
                    ActionCommand(actor='amber', action=cast_skill()),
                    Wait(frames=600),
                ])
            ],
        )
    )
    assert res_c0.error is None
    assert res_c0.total_damage > 0
    eq_states = res_c0.final_state['equipment']
    amber_eq = eq_states.get(CHARACTER_ID) or eq_states[str(CHARACTER_ID)]
    assert amber_eq['energy'] == pytest.approx(12.0)

    # C4: 2 skill charges, 12s CD; C2: manual explosion via aimed shot with +200% DMG
    res_c6 = simulate_battle(
        BattleRequest(
            party=[PartyMember(character=load_character('amber'), constellation=6)],
            equipment_states={'amber': {'energy': 40}},
            rotations=[
                Rotation(steps=[
                    ActionCommand(actor='amber', action=cast_skill()),
                    ActionCommand(actor='amber', action=cast_skill()),
                    ActionCommand(actor='amber', action=cast_charged_attack(hold=1, bunny=1)),
                    Wait(frames=600),
                ])
            ],
        )
    )
    assert res_c6.error is None
    dmg_logs = [log for log in res_c6.logs if log.kind == 'damage']
    assert len(dmg_logs) == 2
    assert dmg_logs[0].details['action'] == 'bunny_manual_explode'
    assert dmg_logs[1].details['action'] == 'bunny_explode'


def test_invalid_action_and_params():
    amber = PartyMember(character=load_character('amber', level=90, ascension=6), constellation=0)
    with pytest.raises(ValueError, match='Unsupported amber action'):
        calculate_action(ActionRequest(party=[amber], caster_index=0, active_index=0,
                                       action=SkillAction(character_key='amber', character_id=CHARACTER_ID, key='unknown')))
    with pytest.raises(ValueError, match='hold param'):
        calculate_action(ActionRequest(party=[amber], caster_index=0, active_index=0,
                                       action=cast_charged_attack(hold=2)))


def test_hooks_ignore_raw_skill_actions():
    """原始 ``Skill`` 动作没有 ``key`` 和 ``params``，安柏的命中钩子（二命、突破四）不应报错。"""
    from gi_simulator.models.skill import Skill
    raw = Skill(name='外部伤害', multiplier=100, element='pyro', damage_type='charged')
    amber = PartyMember(character=load_character('amber', level=90, ascension=6), constellation=6)
    result = calculate_action(ActionRequest(action=raw, party=[amber]))
    assert result.damages
