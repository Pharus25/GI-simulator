"""真语秘匣：精炼参数、常驻暴击率、在场战技精通、直接月绽放暴伤与共存 1.5 倍。"""
import pytest

from enka.enums.gi import Element
from gi_simulator import ActionRequest, PartyMember, apply_action_result, calculate_action, load_character, load_weapon
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.reliquary_of_truth.mechanics import expire_reliquary_of_truth
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models import HitContext
from gi_simulator.models.reactions import ReactionDamageBreakdown, ReactionDamageResolvedEvent, ReactionDamageResult
from gi_simulator.models.enums import Reaction
from gi_simulator.equipment.runtime import party_dispatch
from gi_simulator.skills.lauma import actions as lauma
from gi_simulator.skills.lauma.models import LaumaInputs

SOURCE = 'weapon:reliquaryoftruth'
LAUMA_ID = 10000119
COLUMBINA_ID = 10000125


def make_request(refinement=1, *, action=None, active_index=0, verdant_dew=0):
    return ActionRequest(
        action=action or lauma.cast_skill(level=1),
        party=[
            PartyMember(
                character=load_character('lauma'),
                weapon=load_weapon('reliquaryoftruth', refinement=refinement),
            ),
            PartyMember(character=load_character('columbina')),
        ],
        active_index=active_index,
        character_inputs={LAUMA_ID: LaumaInputs(dew=verdant_dew)} if verdant_dew else {},
    )


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 14521
    assert registration.metadata.name == '真语秘匣'
    mechanisms = resolve(registration.mechanisms_loader)
    assert any(m.get('snapshot') == 'live' for m in mechanisms)
    for mechanism in mechanisms:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_secret_moon_and_both_multiplier(refinement):
    expected_cr = (6 + 2 * refinement) / 100
    expected_em = 60 + 20 * refinement
    expected_cd = (18 + 6 * refinement) / 100

    # 常驻暴击率
    r0 = make_request(refinement)
    buffs0 = resolve_member_snapshot(r0, 0).buffs
    assert sum(b.crit_rate for b in buffs0 if '真语秘匣' in b.name) == pytest.approx(expected_cr)
    assert not any(b.elemental_mastery or b.crit_damage for b in buffs0 if '真语秘匣' in b.name)

    # 在场施放战技触发伪言之秘（1x 精通）
    r1 = apply_action_result(r0, calculate_action(r0))
    state1 = r1.equipment_states[LAUMA_ID].effect(SOURCE)
    assert state1.secret_active is True
    assert state1.moon_active is False
    buffs1 = resolve_member_snapshot(r1, 0).buffs
    assert sum(b.elemental_mastery for b in buffs1 if '真语秘匣' in b.name) == pytest.approx(expected_em)

    # 长按战技消耗草露造成直接月绽放，触发真识之月；共存时两者均提升至 1.5 倍
    r_hold_req = r1.model_copy(update={
        'action': lauma.cast_skill_hold(level=1),
        'character_inputs': {LAUMA_ID: LaumaInputs(dew=1)},
    })
    r2 = apply_action_result(r_hold_req, calculate_action(r_hold_req))
    state2 = r2.equipment_states[LAUMA_ID].effect(SOURCE)
    assert state2.secret_active is True
    assert state2.moon_active is True
    buffs2 = resolve_member_snapshot(r2, 0).buffs
    assert sum(b.elemental_mastery for b in buffs2 if '真语秘匣' in b.name) == pytest.approx(expected_em * 1.5)
    assert sum(b.crit_damage for b in buffs2 if '真语秘匣' in b.name) == pytest.approx(expected_cd * 1.5)

    # 伪言之秘到期后，真识之月回落到 1x
    r3 = expire_reliquary_of_truth(r2, LAUMA_ID, 'secret')
    assert r3.equipment_states[LAUMA_ID].effect(SOURCE).secret_active is False
    buffs3 = resolve_member_snapshot(r3, 0).buffs
    assert sum(b.elemental_mastery for b in buffs3 if '真语秘匣' in b.name) == 0.0
    assert sum(b.crit_damage for b in buffs3 if '真语秘匣' in b.name) == pytest.approx(expected_cd)

    # 真识之月到期后清空
    r4 = expire_reliquary_of_truth(r3, LAUMA_ID, 'moon')
    assert r4.equipment_states[LAUMA_ID].effect(SOURCE).moon_active is False


def test_off_field_skill_and_indirect_or_teammate_lunar_bloom_ignored():
    # 后台施放战技不触发伪言之秘
    r_off = make_request(1, active_index=1)
    r_after = apply_action_result(r_off, calculate_action(r_off))
    assert r_after.equipment_states.get(LAUMA_ID, EquipmentState()).effect(SOURCE).secret_active is False

    # 间接月绽放或队友直接月绽放不触发真识之月
    for origin, source_id in (('indirect', LAUMA_ID), ('direct', COLUMBINA_ID)):
        event = ReactionDamageResolvedEvent(
            source_id=source_id,
            result=ReactionDamageResult(
                non_critical=1000,
                critical=1500,
                expected=1250,
                effective_crit_rate=0.5,
                effective_crit_damage=0.5,
                breakdown=ReactionDamageBreakdown(
                    reaction=Reaction.LUNAR_BLOOM,
                    origin=origin,
                    element=Element.DENDRO,
                    reaction_multiplier=1.0,
                    weights=[1.0],
                ),
                contributions=[],
            ),
        )
        effects = party_dispatch(r_off, 'on_reaction_damage', event)
        assert effects.state_changes == []
