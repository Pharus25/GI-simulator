"""五郎（gorou）机制与按帧战斗验收测试。"""
import pytest

from enka.enums.gi import Element
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.events import ShieldEvent
from gi_simulator.skills.aratakiitto import cast_skill as itto_skill
from gi_simulator.skills.gorou import (
    CHARACTER_ID,
    DEFINITION,
    GorouState,
    cast_burst,
    cast_skill,
    cast_skill_hold,
)


def _member(key: str, *, cons: int = 0, asc: int = 6, level: int = 90):
    return PartyMember(character=load_character(key, level=level, ascension=asc), constellation=cons)


def test_registration_and_upstream_data():
    registration = character_registration('gorou')
    resolve(registration.validate_data)(None)
    assert registration.energy_max == 80


def test_aimed_shot_hold_and_plunge():
    gorou = _member('gorou')
    req_phys = ActionRequest(
        party=[gorou],
        caster_index=0,
        active_index=0,
        action=DEFINITION.action('charged_attack').model_copy(update={'params': {'hold': 0}}),
    )
    res_phys = calculate_action(req_phys)
    assert res_phys.damages[0].expected > 0

    req_geo = ActionRequest(
        party=[gorou],
        caster_index=0,
        active_index=0,
        action=DEFINITION.action('charged_attack').model_copy(update={'params': {'hold': 1}}),
    )
    res_geo = calculate_action(req_geo)
    assert res_geo.damages[0].expected > res_phys.damages[0].expected

    for key in ('plunge_collision', 'low_plunge', 'high_plunge'):
        res_p = calculate_action(ActionRequest(
            party=[gorou], caster_index=0, active_index=0, action=DEFINITION.action(key),
        ))
        assert res_p.damages[0].expected > 0


def test_banner_tiers_by_geo_count():
    # 1 Geo: flat DEF only
    req1 = ActionRequest(party=[_member('gorou'), _member('bennett')], caster_index=0, active_index=0, action=cast_skill())
    res1 = calculate_action(req1)
    req1 = apply_action_result(req1, res1)
    assert req1.character_states[CHARACTER_ID].field_geo_count == 1
    assert res1.applied_effects[0].buff.flat_defense > 0
    assert not res1.applied_effects[0].buff.elemental_damage_bonus

    # 2 Geo: flat DEF + interruption resistance tier (no Geo DMG bonus yet)
    req2 = ActionRequest(
        party=[_member('gorou'), _member('zhongli'), _member('bennett')],
        caster_index=0, active_index=0, action=cast_skill_hold(),
    )
    res2 = calculate_action(req2)
    req2 = apply_action_result(req2, res2)
    assert req2.character_states[CHARACTER_ID].field_geo_count == 2
    assert not res2.applied_effects[0].buff.elemental_damage_bonus

    # 3 Geo: adds 15% Geo DMG bonus
    req3 = ActionRequest(
        party=[_member('gorou'), _member('zhongli'), _member('albedo')],
        caster_index=0, active_index=0, action=cast_skill(),
    )
    res3 = calculate_action(req3)
    req3 = apply_action_result(req3, res3)
    assert req3.character_states[CHARACTER_ID].field_geo_count == 3
    assert res3.applied_effects[0].buff.elemental_damage_bonus[Element.GEO] == pytest.approx(0.15)


def test_a1_a4_and_constellations_explicit():
    gorou_a0 = _member('gorou', cons=0, asc=0, level=20)
    gorou_a6 = _member('gorou', cons=6, asc=6)
    itto = _member('aratakiitto', cons=0, asc=6)
    albedo = _member('albedo', cons=0, asc=6)

    # A4 flat damage bonus increases skill and burst damage
    res_a0 = calculate_action(ActionRequest(party=[gorou_a0], caster_index=0, active_index=0, action=cast_skill()))
    res_a6 = calculate_action(ActionRequest(party=[gorou_a6], caster_index=0, active_index=0, action=cast_skill()))
    assert res_a6.damages[0].expected > res_a0.damages[0].expected

    # Burst applies A1 (+25% DEF) and C6 (+40% Geo CDMG in 3-Geo) and C3/C5 upgrades
    req = ActionRequest(party=[gorou_a6, albedo, itto], caster_index=0, active_index=0, action=cast_burst())
    res_b = calculate_action(req)
    req = apply_action_result(req, res_b)
    state = req.character_states[CHARACTER_ID]
    assert state.glory_active is True
    assert state.war_banner_active is False
    assert state.a1_active is True
    assert state.c6_geo_count == 3
    assert any(e.effect_id == 'gorou.a1' for e in res_b.applied_effects)
    assert any(e.effect_id == 'gorou.c6' for e in res_b.applied_effects)

    # Skill during Glory does not create War Banner
    res_s = calculate_action(req.model_copy(update={'action': cast_skill()}))
    req = apply_action_result(req, res_s)
    assert req.character_states[CHARACTER_ID].war_banner_active is False

    # Teammate Geo skill benefits from banner, A1, and C6
    res_itto_base = calculate_action(ActionRequest(party=[itto], caster_index=0, active_index=0, action=itto_skill()))
    res_itto_buffed = calculate_action(req.model_copy(update={'caster_index': 2, 'active_index': 2, 'action': itto_skill()}))
    assert res_itto_buffed.damages[0].expected > res_itto_base.damages[0].expected


def test_battle_c1_c2_c4_and_crystallize_pickup():
    # C4 heals in 2+ Geo, does not heal in 1 Geo
    req_1geo = BattleRequest(
        party=[_member('gorou', cons=4), _member('bennett')],
        rotations=[Rotation(steps=[ActionCommand(actor='gorou', action='burst'), Wait(frames=200)])],
    )
    res_1geo = simulate_battle(req_1geo)
    assert not any(log.kind == 'healing' for log in res_1geo.logs)

    req_2geo = BattleRequest(
        party=[_member('gorou', cons=4), _member('zhongli')],
        rotations=[Rotation(steps=[ActionCommand(actor='gorou', action='burst'), Wait(frames=200)])],
    )
    res_2geo = simulate_battle(req_2geo)
    assert any(log.kind == 'healing' and log.actor == CHARACTER_ID for log in res_2geo.logs)

    # C2 extends Glory when crystallize shards are picked up (3-Geo + Bennett pyro aura -> crystallize shards!)
    req_c2 = BattleRequest(
        party=[_member('bennett'), _member('gorou', cons=2), _member('zhongli'), _member('albedo')],
        rotations=[Rotation(steps=[
            ActionCommand(actor='bennett', action='skill'),
            Swap(actor='gorou'),
            ActionCommand(actor='gorou', action='burst'),
            Swap(actor='zhongli'),
            ActionCommand(actor='zhongli', action='skill_hold'),
            Wait(frames=650),
        ])],
    )
    res_c2 = simulate_battle(req_c2)
    assert res_c2.completed, res_c2.error
    collapse_count = sum(
        1 for log in res_c2.logs
        if log.kind == 'damage' and log.actor == CHARACTER_ID and log.details.get('action') == 'crystal_collapse'
    )
    # Without extension: 5 ticks (9s / 1.5s - 1 = 5); with shard pickup extensions: >= 6 ticks
    assert collapse_count >= 6
    assert any(log.kind == 'shield' for log in res_c2.logs)


def test_state_serialization_roundtrip():
    state = GorouState(war_banner_active=True, field_skill_level=13, field_geo_count=3, c2_extensions=2)
    restored = GorouState.model_validate_json(state.model_dump_json())
    assert restored == state
