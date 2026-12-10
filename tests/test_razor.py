"""character razor: acceptance tests."""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HitContext,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    simulate_battle,
)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import SkillAction
from gi_simulator.skills.razor import CHARACTER_ID, cast_burst, cast_skill, cast_skill_hold
from gi_simulator.skills.razor.actions import (
    burst_initial,
    c6_lightning,
    normal_attack_1,
    skill_hold,
    skill_press,
    wolf_companion,
)
from gi_simulator.skills.razor.models import RazorState


def test_registration_and_upstream_data():
    registration = character_registration('razor')
    assert registration.character_id == CHARACTER_ID
    assert registration.energy_max == 80
    resolve(registration.validate_data)(None)


def test_single_hit_multipliers_and_talent_upgrades():
    razor_c0 = PartyMember(character=load_character('razor', level=90, ascension=6), constellation=0)
    razor_c3 = PartyMember(character=load_character('razor', level=90, ascension=6), constellation=3)
    razor_c5 = PartyMember(character=load_character('razor', level=90, ascension=6), constellation=5)

    # Independent check of single-hit multipliers at level 10
    n1_skill = normal_attack_1(level=10)
    assert n1_skill.multiplier == pytest.approx(1.7113)
    assert skill_press(level=10).multiplier == pytest.approx(3.5856)
    assert skill_hold(level=10).multiplier == pytest.approx(5.3136)
    assert burst_initial(level=10).multiplier == pytest.approx(2.88)

    # Wolf companion multiplier = wolf_ratio (43.2%) * normal_attack_1 (171.13%)
    wolf_skill = wolf_companion(normal_multiplier=n1_skill.multiplier, level=10)
    assert wolf_skill.multiplier == pytest.approx(1.7113 * 0.432)

    # C3 upgrades burst (+3), C5 upgrades skill (+3)
    q_c0 = calculate_action(ActionRequest(party=[razor_c0], action=cast_burst(level=10)))
    q_c3 = calculate_action(ActionRequest(party=[razor_c3], action=cast_burst(level=10)))
    assert q_c3.damages[0].expected > q_c0.damages[0].expected

    e_c0 = calculate_action(ActionRequest(party=[razor_c0], action=cast_skill(level=10)))
    e_c5 = calculate_action(ActionRequest(party=[razor_c5], action=cast_skill(level=10)))
    assert e_c5.damages[0].expected > e_c0.damages[0].expected


def test_sigils_a4_and_constellations():
    razor_c6 = PartyMember(character=load_character('razor', level=90, ascension=6), constellation=6)
    req = ActionRequest(
        party=[razor_c6],
        action=cast_skill(),
        equipment_states={CHARACTER_ID: {'energy': 30.0}},
        hit_contexts=[HitContext(hit=True)],
    )
    res_press = calculate_action(req)
    req = apply_action_result(req, res_press)
    state = req.character_states[CHARACTER_ID]
    assert state.sigils == 1
    assert any(e.effect_id == 'razor.c4' for e in res_press.applied_effects)

    # Hold skill clears sigil and emits 5 energy
    res_hold = calculate_action(req.model_copy(update={'action': cast_skill_hold()}))
    assert any(ev.amount == pytest.approx(5.0) for ev in res_hold.energy_events)
    req = apply_action_result(req, res_hold)
    assert req.character_states[CHARACTER_ID].sigils == 0

    # C2 (+10% CR when enemy < 30% HP) & C1 (+10% DMG)
    req_c2 = req.model_copy(update={
        'action': SkillAction(character_key='razor', character_id=CHARACTER_ID, key='normal_attack_1'),
        'character_states': {CHARACTER_ID: RazorState(c1_active=True, c2_enemy_below_30=True)},
    })
    res_na_buffed = calculate_action(req_c2)
    res_na_base = calculate_action(req.model_copy(update={
        'action': SkillAction(character_key='razor', character_id=CHARACTER_ID, key='normal_attack_1'),
    }))
    # Independent check: C1 +10% DMG increases damage, C2 +10% CR increases expected damage
    assert res_na_buffed.damages[0].expected > res_na_base.damages[0].expected

    # Burst activates wolf_companion on NA and forbids charged_attack
    res_burst = calculate_action(req.model_copy(update={'action': cast_burst()}))
    req_burst = apply_action_result(req, res_burst)
    assert req_burst.character_states[CHARACTER_ID].burst_active is True
    with pytest.raises(ValueError, match='无法施放重击'):
        calculate_action(req_burst.model_copy(update={
            'action': SkillAction(character_key='razor', character_id=CHARACTER_ID, key='charged_attack'),
        }))

    res_na_burst = calculate_action(req_burst.model_copy(update={
        'action': SkillAction(character_key='razor', character_id=CHARACTER_ID, key='normal_attack_1'),
        'hit_contexts': [HitContext(hit=True)],
    }))
    reasons = [f.reason for f in res_na_burst.followups]
    assert '雷牙·狼魂' in reasons
    assert '天狼' in reasons

    # Independent check of C6 lightning multiplier (100% ATK Electro)
    c6_skill = c6_lightning()
    assert c6_skill.multiplier == pytest.approx(1.0)
    assert c6_skill.element.value == 'Electric'

    # JSON roundtrip for RazorState
    dumped = req_burst.character_states[CHARACTER_ID].model_dump_json()
    restored = RazorState.model_validate_json(dumped)
    assert restored.burst_active is True


def test_battle_timings_and_mechanics():
    razor = PartyMember(character=load_character('razor', level=90, ascension=6), constellation=6)
    fischl = PartyMember(character=load_character('fischl', level=90, ascension=6), constellation=6)
    battle = simulate_battle(
        BattleRequest(
            party=[razor, fischl],
            equipment_states={'razor': {'energy': 80}, 'fischl': {'energy': 60}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='razor', action=cast_skill()),
                        ActionCommand(actor='razor', action=cast_burst()),
                        ActionCommand(actor='razor', action=cast_skill()),
                        ActionCommand(actor='razor', action='normal'),
                        ActionCommand(actor='razor', action='normal'),
                        Swap(actor='fischl'),
                        Wait(frames=60),
                    ]
                )
            ],
        )
    )
    assert battle.error is None
    assert battle.total_damage > 0
    # After swapping out, burst_active must be cleared
    assert battle.final_state['characters'][str(CHARACTER_ID)]['burst_active'] is False


def test_burst_swap_out_refunds_energy_by_remaining_duration():
    # 雷牙在第 32 帧起持续 900 帧；退场时按剩余持续时间比例返还至多 10 点能量（不受充能效率影响）。
    party = [PartyMember(character=load_character('razor', level=90, ascension=6)),
             PartyMember(character=load_character('bennett', level=90, ascension=6))]

    def run(steps):
        result = simulate_battle(BattleRequest(party=party, equipment_states={'razor': {'energy': 80}},
                                               rotations=[Rotation(steps=steps)]))
        assert result.error is None
        swap = next((log.frame for log in result.logs if log.kind == 'swap'), None)
        equipment = result.final_state['equipment']
        return swap, (equipment.get(CHARACTER_ID) or equipment[str(CHARACTER_ID)])['energy']

    burst_energy = run([ActionCommand(actor='razor', action=cast_burst()), Wait(frames=1200)])[1]
    swap, energy = run([ActionCommand(actor='razor', action=cast_burst()), Swap(actor='bennett'), Wait(frames=60)])
    assert energy - burst_energy == pytest.approx(10 * (32 + 900 - swap) / 900)
    _, late = run([ActionCommand(actor='razor', action=cast_burst()), Wait(frames=1000), Swap(actor='bennett')])
    assert late == pytest.approx(burst_energy)  # 雷牙已结束，退场不返还
