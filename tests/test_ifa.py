"""character ifa: acceptance tests."""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    NightsoulBurstEvent,
    PartyMember,
    Reaction,
    ReactionContributor,
    ReactionDamageRequest,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_reaction_damage,
    load_character,
    record_combat_events,
    simulate_battle,
)
from gi_simulator.catalog.characters import IFA, VARESA, XILONEN
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.ifa import actions as ifa
from gi_simulator.skills.ifa.models import IfaInputs, IfaState
from gi_simulator.skills.varesa.models import VaresaState
from gi_simulator.skills.xilonen.models import XilonenState

IFA_ID = IFA.character_id


def test_registration_and_upstream_data():
    registration = character_registration('ifa')
    resolve(registration.validate_data)(None)


def test_skill_burst_and_sedation_mark():
    request = ActionRequest(
        action=ifa.cast_skill(),
        party=[PartyMember(character=load_character('ifa'), constellation=4)],
    )
    skill_res = calculate_action(request)
    assert skill_res.character_states[IFA_ID].blessing is True
    assert skill_res.character_states[IFA_ID].nightsoul == 80.0
    request = apply_action_result(request, skill_res)

    request.action = ifa.tonic_shot()
    tonic_res = calculate_action(request)
    assert tonic_res.damages[0].breakdown.effective_talent_level == 13
    assert tonic_res.damages[0].expected > 0
    assert ifa.tonic_shot().nightsoul is True
    assert ifa.tonic_shot().damage_type == 'normal'

    request.action = ifa.cast_burst()
    burst_res = calculate_action(request)
    assert burst_res.character_states[IFA_ID].c4_em is True
    request = apply_action_result(request, burst_res)

    from gi_simulator.skills.ifa.definition import DEFINITION
    mark_req = ActionRequest(
        action=DEFINITION.action('sedation_mark'),
        party=request.party,
        character_states=request.character_states,
        character_inputs={IFA_ID: IfaInputs(sedation_element='hydro')},
    )
    mark_res = calculate_action(mark_req)
    assert mark_res.damages[0].expected > 0
    assert mark_res.damages[0].breakdown.effective_talent_level == 10


def test_a1_team_nightsoul_and_c2_scaling():
    from gi_simulator.engine.reaction_runtime import prepare_reaction_damage
    party = [
        PartyMember(character=load_character('ifa'), constellation=0),
        PartyMember(character=load_character('varesa')),
        PartyMember(character=load_character('xilonen')),
    ]
    base_req = ActionRequest(action=ifa.cast_skill(), party=party)
    no_blessing_ec = ReactionDamageRequest(
        reaction=Reaction.ELECTRO_CHARGED,
        element='electro',
        contributors=[ReactionContributor(source_id=VARESA.character_id, mastery=100)],
    )
    base_ec = prepare_reaction_damage(base_req, no_blessing_ec).result.expected

    # Enter Nightsoul Blessing: 80 (Ifa) + 30 (Varesa) + 20 (Xilonen) = 130 -> +195% EC
    req_c0 = apply_action_result(base_req, calculate_action(base_req))
    req_c0.character_states[VARESA.character_id] = VaresaState(blessing=True, nightsoul=30.0)
    req_c0.character_states[XILONEN.character_id] = XilonenState(blessing=True, nightsoul=20.0)
    ec_130 = prepare_reaction_damage(req_c0, no_blessing_ec).result.expected
    assert ec_130 > base_ec * 2.0

    # Cap at 150 for C0: 80 + 40 + 45 = 165 -> capped at 150 (+225%)
    req_c0_cap = req_c0.model_copy(deep=True)
    req_c0_cap.character_states[VARESA.character_id] = VaresaState(blessing=True, nightsoul=40.0)
    req_c0_cap.character_states[XILONEN.character_id] = XilonenState(blessing=True, nightsoul=45.0)
    ec_150 = prepare_reaction_damage(req_c0_cap, no_blessing_ec).result.expected
    assert ec_150 > ec_130

    # C2: 60 + (165 - 60) * 4 = 480 -> capped at 200 (+300% EC, +40% Lunar-Charged/Stellar Swirl)
    party_c2 = [
        PartyMember(character=load_character('ifa'), constellation=2),
        PartyMember(character=load_character('varesa')),
        PartyMember(character=load_character('xilonen')),
    ]
    req_c2 = ActionRequest(
        action=ifa.cast_skill(),
        party=party_c2,
        character_states={
            IFA_ID: IfaState(blessing=True, nightsoul=80.0),
            VARESA.character_id: VaresaState(blessing=True, nightsoul=40.0),
            XILONEN.character_id: XilonenState(blessing=True, nightsoul=45.0),
        },
    )
    ec_c2 = prepare_reaction_damage(req_c2, no_blessing_ec).result.expected
    assert ec_c2 > ec_150

    lunar_req = ReactionDamageRequest(
        reaction=Reaction.LUNAR_CHARGED,
        element='electro',
        contributors=[ReactionContributor(source_id=VARESA.character_id, mastery=0)],
    )
    lunar_base = prepare_reaction_damage(base_req, lunar_req).result.expected
    lunar_c2 = prepare_reaction_damage(req_c2, lunar_req).result.expected
    assert abs(lunar_c2 / lunar_base - 1.40) < 1e-6

    stellar_req = ReactionDamageRequest(
        reaction=Reaction.STELLAR_SWIRL,
        element='cryo',
        contributors=[ReactionContributor(source_id=IFA_ID, mastery=0)],
    )
    stellar_base = prepare_reaction_damage(base_req, stellar_req).result.expected
    stellar_c2 = prepare_reaction_damage(req_c2, stellar_req).result.expected
    assert abs(stellar_c2 / stellar_base - 1.40) < 1e-6


def test_a4_nightsoul_burst_and_battle_modes():
    req = ActionRequest(
        action=ifa.normal_attack_1(),
        party=[PartyMember(character=load_character('ifa')), PartyMember(character=load_character('varesa'))],
    )
    res = record_combat_events(req, [NightsoulBurstEvent(source_id='varesa')])
    assert res.character_states[IFA_ID].a4_em is True

    # Battle: party healing, dash nightsoul consumption, recast -> low_plunge, C6 RNG determinism
    battle_req = BattleRequest(
        seed=7,
        party=[
            PartyMember(character=load_character('furina')),
            PartyMember(character=load_character('ifa'), constellation=6),
        ],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='ifa'),
            ActionCommand(action='skill'),
            ActionCommand(action='dash'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='skill'),
            ActionCommand(action='low_plunge'),
            Wait(frames=30),
        ])],
    )
    r1 = simulate_battle(battle_req)
    r2 = simulate_battle(battle_req)
    assert r1.completed and r2.completed
    assert r1.total_damage == r2.total_damage
    assert any(l.kind == 'healing' and l.actor == IFA_ID for l in r1.logs)
    assert any(l.kind == 'reaction_event' and l.details['event']['kind'] == 'nightsoul_consume'
               and l.actor == IFA_ID for l in r1.logs)
