"""character barbara: acceptance tests."""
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
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.catalog.characters import BARBARA
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.barbara import actions as barbara
from gi_simulator.skills.barbara.mechanics import expire_in_place


def test_registration_and_upstream_data():
    registration = character_registration('barbara')
    assert registration.character_id == BARBARA.character_id
    assert registration.energy_max == 80
    resolve(registration.validate_data)(None)


def test_skill_droplets_and_melody_loop_healing():
    party = [
        PartyMember(character=load_character('barbara'), constellation=0, talents={'normal': 10, 'skill': 10, 'burst': 10}),
        PartyMember(character=load_character('xiangling'), constellation=0),
    ]
    req = ActionRequest(action=barbara.cast_skill(), party=party)
    res_skill = calculate_action(req)
    assert len(res_skill.damages) == 2
    assert res_skill.damages[0].expected == pytest.approx(res_skill.damages[1].expected)

    req = apply_action_result(req, res_skill)
    state = req.character_states[BARBARA.character_id]
    assert state.melody_loop_active is True

    # 普攻命中治疗全队
    req.action = barbara.DEFINITION.action('normal_attack_1')
    req.hit_contexts = [HitContext(hit=True)]
    res_na = calculate_action(req)
    assert len(res_na.healings) == 2

    # 重击命中治疗量为普攻的 4 倍
    req.action = barbara.DEFINITION.action('charged_attack')
    req.hit_contexts = [HitContext(hit=True)]
    res_ca = calculate_action(req)
    assert len(res_ca.healings) == 2
    assert res_ca.healings[0].healing.amount == pytest.approx(res_na.healings[0].healing.amount * 4)

    # 到期后不再治疗
    expire_in_place(req, 'melody_loop')
    assert state.melody_loop_active is False
    req.action = barbara.DEFINITION.action('normal_attack_1')
    req.hit_contexts = [HitContext(hit=True)]
    res_na_after = calculate_action(req)
    assert len(res_na_after.healings) == 0


def test_burst_healing_and_c3_c5_levels():
    party_c0 = [
        PartyMember(character=load_character('barbara'), constellation=0, talents={'normal': 10, 'skill': 10, 'burst': 10}),
        PartyMember(character=load_character('bennett'), constellation=0),
    ]
    party_c5 = [
        PartyMember(character=load_character('barbara'), constellation=5, talents={'normal': 10, 'skill': 10, 'burst': 10}),
        PartyMember(character=load_character('bennett'), constellation=0),
    ]
    res_c0 = calculate_action(ActionRequest(action=barbara.cast_burst(), party=party_c0))
    res_c5 = calculate_action(ActionRequest(action=barbara.cast_burst(), party=party_c5))
    assert len(res_c0.healings) == 2
    assert res_c5.healings[0].healing.amount > res_c0.healings[0].healing.amount

    res_skill_c0 = calculate_action(ActionRequest(action=barbara.cast_skill(), party=party_c0))
    res_skill_c5 = calculate_action(ActionRequest(action=barbara.cast_skill(), party=party_c5))
    assert res_skill_c5.damages[0].expected > res_skill_c0.damages[0].expected


def test_c2_hydro_bonus_and_c4_energy():
    party_c0 = [
        PartyMember(character=load_character('barbara'), constellation=0, talents={'normal': 10, 'skill': 10, 'burst': 10}),
        PartyMember(character=load_character('xiangling'), constellation=0),
    ]
    party_c2 = [
        PartyMember(character=load_character('barbara'), constellation=2, talents={'normal': 10, 'skill': 10, 'burst': 10}),
        PartyMember(character=load_character('xiangling'), constellation=0),
    ]
    req_c0 = apply_action_result(ActionRequest(action=barbara.cast_skill(), party=party_c0),
                                 calculate_action(ActionRequest(action=barbara.cast_skill(), party=party_c0)))
    req_c2 = apply_action_result(ActionRequest(action=barbara.cast_skill(), party=party_c2),
                                 calculate_action(ActionRequest(action=barbara.cast_skill(), party=party_c2)))

    req_c0.action = barbara.DEFINITION.action('charged_attack')
    req_c2.action = barbara.DEFINITION.action('charged_attack')
    res_c0 = calculate_action(req_c0)
    res_c2 = calculate_action(req_c2)
    assert res_c2.damages[0].expected > res_c0.damages[0].expected

    party_c4 = [
        PartyMember(character=load_character('barbara'), constellation=4, talents={'normal': 10, 'skill': 10, 'burst': 10}),
    ]
    req_c4 = apply_action_result(ActionRequest(action=barbara.cast_skill(), party=party_c4),
                                 calculate_action(ActionRequest(action=barbara.cast_skill(), party=party_c4)))
    req_c4.action = barbara.DEFINITION.action('charged_attack')
    req_c4.hit_contexts = [HitContext(hit=True)]
    res_c4 = calculate_action(req_c4)
    assert any(e.reason == '努力即魔法' and e.amount == 1 for e in res_c4.energy_events)


def test_battle_c1_c2_cd_and_a4_extension():
    party = [
        PartyMember(character=load_character('barbara'), constellation=4,
                    weapon=load_weapon('thrillingtalesofdragonslayers'),
                    talents={'normal': 10, 'skill': 10, 'burst': 10}),
        PartyMember(character=load_character('bennett'), constellation=0,
                    talents={'normal': 10, 'skill': 10, 'burst': 10}),
    ]
    req = BattleRequest(
        party=party,
        equipment_states={'barbara': {'energy': 0}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='bennett'),
            ActionCommand(action='skill'),
            Swap(actor='barbara'),
            ActionCommand(action='normal'),
            ActionCommand(action='charged_attack'),
            Wait(frames=1000),
        ])],
    )
    res = simulate_battle(req)
    assert res.completed is True
    assert res.error is None
    assert res.final_state['equipment'][str(BARBARA.character_id)]['energy'] > 2.0
    assert res.final_state['cooldowns'][f'{BARBARA.character_id}.skill'] == 1635  # 3 + 1920 * 0.85
    a4_logs = [log for log in res.logs if getattr(log, 'kind', None) == 'state' and log.details.get('operation') == 'extend']
    assert len(a4_logs) >= 1
