"""character nefer: comprehensive unit and battle tests."""
from enka.enums.gi import Element
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Reaction,
    ReactionContext,
    ReactionDamageRequest,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    artifacts_from_stats,
    calculate_action,
    calculate_damage,
    calculate_reaction_damage,
    load_character,
    simulate_battle,
)
from gi_simulator.catalog.characters import NEFER
from gi_simulator.data.paths import genshindb_directory
from gi_simulator.skills.nefer.validation import validate_data
from gi_simulator.models.actions import PartyMember
from gi_simulator.skills import lunar
from gi_simulator.skills.nefer import actions as nefer
from gi_simulator.skills.nefer.definition import (
    A1_VEIL_EM_BONUS,
    C2_VEIL_EM_BONUS,
    C4_DENDRO_SHRED,
    DEFINITION,
    VEIL_BASE_DURATION,
    VEIL_C2_EXTRA_DURATION,
)
from gi_simulator.skills.nefer.models import NeferInputs, NeferState

NID = NEFER.character_id


def _party(constellation=0, ascension=6, talents=None, em_artifacts=False):
    artifacts = (
        artifacts_from_stats(
            main_stats=dict(sands='elemental_mastery', goblet='elemental_mastery', circlet='elemental_mastery'),
            substats={'elemental_mastery': 250, 'crit_rate': 30, 'crit_damage': 60},
        )
        if em_artifacts
        else None
    )
    return [
        PartyMember(
            character=load_character('nefer', ascension=ascension),
            constellation=constellation,
            artifacts=artifacts,
            talents=talents or {'normal': 10, 'skill': 10, 'burst': 10},
        ),
        PartyMember(character=load_character('lauma')),
        PartyMember(character=load_character('xingqiu')),
        PartyMember(character=load_character('columbina')),
    ]


def test_nefer_registration_and_data_validation():
    from gi_simulator.extensions.registry import character_registration
    registration = character_registration('nefer')
    assert registration.character_id == NID
    validate_data(genshindb_directory())


def test_nefer_multipliers_level_1_and_10():
    # L1 & L10 spot checks against assets/genshindb/stats/talents.json (Skill.multiplier is decimal)
    assert nefer.normal_attack_1(level=1).multiplier == pytest.approx(0.380712)
    assert nefer.normal_attack_1(level=10).multiplier == pytest.approx(0.685282)
    assert nefer.normal_attack_3(level=1).multiplier == pytest.approx(0.2524)
    assert nefer.normal_attack_3(level=10).multiplier == pytest.approx(0.45432)
    assert nefer.charged_attack(level=10).multiplier == pytest.approx(2.35584)
    assert nefer.skill(level=1).multiplier == pytest.approx(0.76384)
    assert nefer.skill(level=10).multiplier == pytest.approx(1.374912)
    assert nefer.phantasm_shade_1(level=1).multiplier == pytest.approx(0.96)
    assert nefer.phantasm_shade_1(level=10).multiplier == pytest.approx(1.728)
    assert nefer.phantasm_shade_3(level=10).multiplier == pytest.approx(2.304)
    assert nefer.burst_1(level=1).multiplier == pytest.approx(2.2464)
    assert nefer.burst_2(level=10).multiplier == pytest.approx(6.06528)
    assert DEFINITION.named_parameter('burst_veil_bonus', 1) == pytest.approx(0.13)
    assert DEFINITION.named_parameter('burst_veil_bonus', 10) == pytest.approx(0.40)


def test_nefer_normal_combo_and_dual_scaling_skill_burst():
    party = _party(em_artifacts=True)
    # Normal attack 3 hits twice
    n3_res = calculate_action(ActionRequest(action=DEFINITION.action('normal_attack_3'), party=party))
    assert len(n3_res.damages) == 2

    # Skill has ATK + EM dual scaling
    skill_req = ActionRequest(action=nefer.cast_skill(), party=party)
    skill_res = calculate_action(skill_req)
    assert len(skill_res.damages) == 1
    next_req = apply_action_result(skill_req, skill_res)
    assert next_req.character_states[NID].shadow_dance is True
    assert next_req.character_states[NID].phantasm_charges == 3

    # Burst consumes veil stacks for damage bonus
    no_veil_req = ActionRequest(action=nefer.cast_burst(), party=party, character_states={NID: NeferState(veil_stacks=0)})
    with_veil_req = ActionRequest(action=nefer.cast_burst(), party=party, character_states={NID: NeferState(veil_stacks=3)})
    no_veil_dmg = sum(d.expected for d in calculate_action(no_veil_req).damages)
    with_veil_res = calculate_action(with_veil_req)
    with_veil_dmg = sum(d.expected for d in with_veil_res.damages)
    assert with_veil_dmg > no_veil_dmg
    assert apply_action_result(with_veil_req, with_veil_res).character_states[NID].veil_stacks == 0


def test_nefer_moonsign_benediction_and_base_bonus():
    party = _party(em_artifacts=True)
    req = ActionRequest(action=nefer.cast_skill(), party=party)
    assert lunar.moonsign_level(req) == 2

    # Base DMG bonus from Nefer's EM (0.0175% per EM, capped at 14% at 800 EM) via direct Lunar-Bloom in Phantasm
    solo_hydro = [party[0], party[2]]
    phantasm_res = calculate_action(ActionRequest(
        action=nefer.cast_phantasm(),
        party=solo_hydro,
        character_states={NID: NeferState(shadow_dance=True, phantasm_charges=3)},
    ))
    shade_dmg = phantasm_res.damages[2]
    assert shade_dmg.expected > 0
    assert shade_dmg.contributions[0].modifiers['base_damage_bonus'] == pytest.approx(0.14)


def test_nefer_a1_veil_and_c1_c2_c3_c4_c5_c6():
    # C0 A1: absorbing 3 seeds reaches cap 3, grants +100 EM for 8s and +24% Phantasm DMG
    party_c0 = _party(constellation=0, em_artifacts=True)
    req_c0 = ActionRequest(
        action=nefer.cast_phantasm(),
        party=party_c0,
        character_states={NID: NeferState(shadow_dance=True, phantasm_charges=3, veil_stacks=0)},
        character_inputs={NID: NeferInputs(absorbed_seeds=3)},
    )
    res_c0 = calculate_action(req_c0)
    assert len(res_c0.damages) == 5
    assert apply_action_result(req_c0, res_c0).character_states[NID].veil_stacks == 3
    veil_em_effects = [e for e in res_c0.applied_effects if e.effect_id == 'nefer.veil_em']
    assert len(veil_em_effects) == 1
    assert veil_em_effects[0].buff.elemental_mastery == A1_VEIL_EM_BONUS
    assert veil_em_effects[0].duration == 8.0

    # C1 adds +60% EM to Phantasm Lunar-Bloom hits, scaled by Veil of Falsehood
    party_c1 = _party(constellation=1, em_artifacts=True)
    base_phantasm = calculate_action(ActionRequest(
        action=nefer.cast_phantasm(),
        party=party_c0,
        character_states={NID: NeferState(shadow_dance=True, phantasm_charges=3, veil_stacks=3)},
    ))
    c1_phantasm = calculate_action(ActionRequest(
        action=nefer.cast_phantasm(),
        party=party_c1,
        character_states={NID: NeferState(shadow_dance=True, phantasm_charges=3, veil_stacks=3)},
    ))
    assert c1_phantasm.damages[2].expected > base_phantasm.damages[2].expected

    # C2: Skill grants 2 Veil stacks immediately; cap is 5; duration 14s; cap EM bonus is +200
    party_c2 = _party(constellation=2, em_artifacts=True)
    c2_skill_req = ActionRequest(action=nefer.cast_skill(), party=party_c2)
    c2_skill = calculate_action(c2_skill_req)
    assert apply_action_result(c2_skill_req, c2_skill).character_states[NID].veil_stacks == 2
    veil_evt = next(e for e in c2_skill.state_events if e.key == 'nefer.veil')
    assert veil_evt.duration == VEIL_BASE_DURATION + VEIL_C2_EXTRA_DURATION
    c2_cap_req = ActionRequest(
        action=nefer.cast_phantasm(),
        party=party_c2,
        character_states={NID: NeferState(shadow_dance=True, phantasm_charges=3, veil_stacks=2)},
        character_inputs={NID: NeferInputs(absorbed_seeds=3)},
    )
    c2_cap = calculate_action(c2_cap_req)
    assert apply_action_result(c2_cap_req, c2_cap).character_states[NID].veil_stacks == 5
    assert any(e.buff.elemental_mastery == C2_VEIL_EM_BONUS for e in c2_cap.applied_effects)

    # C3 (+3 Skill) & C5 (+3 Burst)
    party_c5 = _party(constellation=5)
    assert DEFINITION.action_level(ActionRequest(action=nefer.cast_skill(), party=party_c5), 'combat2') == 13
    assert DEFINITION.action_level(ActionRequest(action=nefer.cast_burst(), party=party_c5), 'combat3') == 13

    # C4: Skill applies -20% Dendro RES shred
    c4_skill = calculate_action(ActionRequest(action=nefer.cast_skill(), party=_party(constellation=4)))
    shred = next(e for e in c4_skill.applied_effects if e.effect_id == 'nefer.c4_shred')
    assert shred.buff.elemental_resistance_shred[Element.DENDRO] == pytest.approx(C4_DENDRO_SHRED / 100.0)

    # C6: Phantasm has 6 hits (2nd hit converted to 85% EM Lunar-Bloom, 6th hit 120% EM Lunar-Bloom) + 15% elevation
    c6_res = calculate_action(ActionRequest(
        action=nefer.cast_phantasm(),
        party=_party(constellation=6, em_artifacts=True),
        character_states={NID: NeferState(shadow_dance=True, phantasm_charges=3, veil_stacks=5)},
    ))
    assert len(c6_res.damages) == 6
    assert c6_res.damages[1].breakdown.reaction == Reaction.LUNAR_BLOOM
    assert c6_res.damages[5].breakdown.reaction == Reaction.LUNAR_BLOOM
    assert c6_res.damages[1].contributions[0].modifiers['elevation'] == pytest.approx(0.15)


def test_nefer_battle_deceit_cores_phantasm_charges_and_a4_dew():
    party = _party(constellation=0, em_artifacts=True)
    # Xingqiu skill/burst + Nefer skill creates Seeds of Deceit, charged_attack converts to phantasm,
    # absorbs seeds for Veil stacks, and consumes 1 Verdant Dew.
    res = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        seed=1,
        rotations=[Rotation(steps=[
            Swap(actor='xingqiu'),
            ActionCommand(action='skill'),
            Swap(actor='nefer'),
            ActionCommand(action='skill'),
            Wait(frames=160),  # wait for Verdant Dew (150f) & Seed of Deceit (30f)
            ActionCommand(action='charged_attack'),  # auto-converts to phantasm!
            ActionCommand(action='skill'),  # 2nd charge of skill
            ActionCommand(action='burst'),
            Wait(frames=60),
        ])],
    ))
    assert res.completed, res.error
    creates = [e for e in res.logs if e.kind == 'reaction_construct' and e.details.get('operation') == 'create']
    assert any(e.details.get('deceit') is True for e in creates)
    # Skill 2 charges both used without cooldown error
    skill_casts = [e for e in res.logs if e.kind == 'action_start' and e.actor == NID and e.details.get('action') == 'skill']
    assert len(skill_casts) == 2
    # Charged attack converted to phantasm
    phantasm_casts = [e for e in res.logs if e.kind == 'action_start' and e.actor == NID and e.details.get('action') == 'phantasm']
    assert len(phantasm_casts) == 1
    # Particles generated on skill cast (2 or 3 dendro)
    particle_events = [e for e in res.logs if e.kind == 'particles_spawn' and e.actor == NID]
    assert len(particle_events) == 2
    assert all(e.details['count'] in (2, 3) and e.details['element'] == 'dendro' for e in particle_events)

    # A4: Slither in Shadow Dance within 5s of Lunar-Bloom generates Verdant Dew
    a4_res = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        seed=1,
        rotations=[Rotation(steps=[
            Swap(actor='xingqiu'),
            ActionCommand(action='skill'),
            Swap(actor='nefer'),
            ActionCommand(action='skill'),
            # Without waiting 150f, dew is 0 so charged_attack stays Slither (charged_attack[frames=150])
            ActionCommand(action='charged_attack[frames=150]'),
            Wait(frames=10),
        ])],
    ))
    assert a4_res.completed, a4_res.error
    verdant_gen = [
        o for o in a4_res.reaction_outputs
        if o.get('kind') == 'verdant_dew' and o.get('operation') == 'generate'
    ]
    assert len(verdant_gen) >= 1

    # Shadow Dance expires after 9s (540 frames)
    expire_res = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=560),
        ])],
    ))
    assert expire_res.completed, expire_res.error
    assert expire_res.final_state['characters'][str(NID)]['shadow_dance'] is False

    # Non-Ascendant Gleam (Moonsign < 2) does not convert Dendro Cores to Seeds of Deceit
    non_gleam_res = simulate_battle(BattleRequest(
        party=[party[0], party[2]],
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='xingqiu'),
            ActionCommand(action='skill'),
            Swap(actor='nefer'),
            ActionCommand(action='skill'),
            Wait(frames=40),
        ])],
    ))
    assert non_gleam_res.completed, non_gleam_res.error
    non_gleam_creates = [
        e for e in non_gleam_res.logs
        if e.kind == 'reaction_construct' and e.details.get('operation') == 'create'
    ]
    assert all(e.details.get('deceit') is False for e in non_gleam_creates)

    # Normal attack ICD: N1, N2, N3(x2), N4 -> 5 hits within 2.5s -> 2 applications (hit 0 and hit 3)
    icd_res = simulate_battle(BattleRequest(
        party=[party[0]],
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            Wait(frames=30),
        ])],
    ))
    assert icd_res.completed, icd_res.error
    auras = [e for e in icd_res.logs if e.kind == 'aura' and e.actor == NID and e.details.get('aura_units', 0) > 0]
    assert len(auras) == 2


def test_nefer_rework_c4_dew_speed_independent_veil_resolve_and_3_phantasm_exit():
    from gi_simulator.skills.nefer.mechanics import verdant_dew_speed

    # 1. C4 verdant_dew_speed hook: 0.25 only when C4+, on-field, and in Shadow Dance
    p_c4 = _party(constellation=4, em_artifacts=True)
    p_c0 = _party(constellation=0, em_artifacts=True)
    assert verdant_dew_speed(ActionRequest(
        action=nefer.cast_skill(), party=p_c4, active_index=0,
        character_states={NID: NeferState(shadow_dance=True)},
    )) == pytest.approx(0.25)
    assert verdant_dew_speed(ActionRequest(
        action=nefer.cast_skill(), party=p_c4, active_index=1,
        character_states={NID: NeferState(shadow_dance=True)},
    )) is None
    assert verdant_dew_speed(ActionRequest(
        action=nefer.cast_skill(), party=p_c4, active_index=0,
        character_states={NID: NeferState(shadow_dance=False)},
    )) is None
    assert verdant_dew_speed(ActionRequest(
        action=nefer.cast_skill(), party=p_c0, active_index=0,
        character_states={NID: NeferState(shadow_dance=True)},
    )) is None

    # In battle, C4 on-field Shadow Dance shortens Lunar-Bloom Verdant Dew interval from 150f to 120f
    steps = [
        Swap(actor='xingqiu'),
        ActionCommand(action='skill'),
        Swap(actor='nefer'),
        ActionCommand(action='skill'),
        Wait(frames=160),
    ]
    c4_dew = simulate_battle(BattleRequest(party=p_c4, damage_mode='expected', log_mode='full', rotations=[Rotation(steps=steps)]))
    c0_dew = simulate_battle(BattleRequest(party=p_c0, damage_mode='expected', log_mode='full', rotations=[Rotation(steps=steps)]))
    assert c4_dew.completed and c0_dew.completed
    c4_gen = [o for o in c4_dew.reaction_outputs if o.get('kind') == 'verdant_dew' and o.get('operation') == 'generate']
    c0_gen = [o for o in c0_dew.reaction_outputs if o.get('kind') == 'verdant_dew' and o.get('operation') == 'generate']
    assert len(c4_gen) == 1 and len(c0_gen) == 1
    assert c0_gen[0]['frame'] - c4_gen[0]['frame'] == 30

    # 2. Veil of Falsehood: each stack expires independently after 9s (540 frames)
    veil_res = simulate_battle(BattleRequest(
        party=p_c0,
        damage_mode='expected',
        log_mode='full',
        character_states={NID: NeferState(shadow_dance=True, phantasm_charges=3)},
        rotations=[Rotation(steps=[
            Wait(frames=10),
        ])],
    ))
    assert veil_res.completed, veil_res.error
    # Test independent stack expiry via two staggered state events in battle
    b_party = [p_c0[0], p_c0[2], p_c0[1], p_c0[3]]
    stagger = simulate_battle(BattleRequest(
        party=b_party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='xingqiu'),
            ActionCommand(action='skill'),
            Swap(actor='nefer'),
            ActionCommand(action='skill'),
            Wait(frames=40),   # 1 Seed of Deceit ready
            ActionCommand(action='charged_attack[frames=0]'),  # absorbs 1 seed -> 1 veil stack at ~frame 70
            Wait(frames=100),  # another Seed of Deceit from Xingqiu/rain
            Swap(actor='columbina'),
            ActionCommand(action='skill'),
            Swap(actor='nefer'),
            Wait(frames=40),   # 2nd Seed of Deceit ready
            ActionCommand(action='charged_attack'),  # absorbs 2nd seed -> 2 veil stacks
            Wait(frames=450),  # > 540f from 1st absorb, < 540f from 2nd absorb
        ])],
    ))
    assert stagger.completed, stagger.error
    expires = [e for e in stagger.logs if e.kind == 'state_expire' and e.details.get('key') == 'nefer.veil']
    assert len(expires) == 1
    assert expires[0].details['remaining'] == 1
    assert stagger.final_state['characters'][str(NID)]['veil_stacks'] == 1

    # 3. initialize caches ctx: Shadow Dance + 0 Dew -> charged_attack stays Slither without error
    zero_dew = simulate_battle(BattleRequest(
        party=p_c0,
        damage_mode='expected',
        log_mode='full',
        character_states={NID: NeferState(shadow_dance=True, phantasm_charges=3)},
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack[frames=0]'),
        ])],
    ))
    assert zero_dew.completed, zero_dew.error
    ca_starts = [e for e in zero_dew.logs if e.kind == 'action_start' and e.actor == NID]
    assert [e.details['action'] for e in ca_starts] == ['charged_attack']

    # 4. Shadow Dance ends after 3 Phantasm casts (explicit + battle)
    req = ActionRequest(
        action=nefer.cast_phantasm(),
        party=p_c0,
        character_states={NID: NeferState(shadow_dance=True, phantasm_charges=1)},
    )
    res_last = calculate_action(req)
    next_state = apply_action_result(req, res_last).character_states[NID]
    assert next_state.phantasm_charges == 0
    assert next_state.shadow_dance is False
