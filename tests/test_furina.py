"""Health batches, Furina mechanics and mixed-party integration."""
from gi_simulator.skills.furina.definition import DEFINITION
from gi_simulator.skills.furina.mechanics import collect_buffs
from gi_simulator.skills.furina.validation import validate_data as validate_furina_data
from gi_simulator import CharacterStates

import pytest
import json
from pathlib import Path
from gi_simulator import (
    ActionRequest,
    PartyMember,
    load_character,
    load_weapon,
    initialize_health,
    calculate_action,
    apply_action_result,
    HealthChange,
    apply_health_changes,
    FurinaTriggers,
    SplendorTriggers,
    EquipmentState,
    expire_furina,
    load_skill_parameters,
)
from gi_simulator.skills.furina import actions as furina
from gi_simulator.skills.escoffier import actions as escoffier
from gi_simulator.engine.member_stats import resolve_member_stats

ID = 10000089


def request(cons=0, weapon=False, ratios=None):
    req = ActionRequest(
        action=furina.cast_skill(),
        party=[
            PartyMember(
                character=load_character("furina"),
                constellation=cons,
                weapon=load_weapon("splendoroftranquilwaters") if weapon else None,
            ),
            PartyMember(character=load_character("escoffier")),
            PartyMember(character=load_character("kaeya")),
            PartyMember(character=load_character("barbara")),
        ],
    )
    return initialize_health(req, ratios)


def step(req, action, **kwargs):
    req = req.model_copy(deep=True, update={"action": action, **kwargs})
    result = calculate_action(req)
    return apply_action_result(req, result), result


@pytest.mark.parametrize("key", list(DEFINITION.components))
@pytest.mark.parametrize("level", [1, 10, 15])
def test_parameters(key, level):
    rule = DEFINITION.components[key].rule
    value = furina.damage(key, level)
    assert value.multiplier == pytest.approx(DEFINITION.parameter(rule[0], rule[1], level))
    assert value.damage_type == DEFINITION.components[key].damage_type


@pytest.mark.parametrize("cons", [0, 1, 2, 3, 4, 5, 6])
def test_burst_levels_and_initial_fanfare(cons):
    req, result = step(request(cons), furina.cast_burst())
    state = req.character_states[ID]
    assert state.burst_level == (13 if cons >= 3 else 10)
    assert state.fanfare == (150 if cons else 0)
    req, result = step(req, furina.cast_skill())
    assert req.character_states[ID].skill_level == (13 if cons >= 5 else 10)
    assert req.character_states[ID].c6_remaining == (6 if cons == 6 else 0)


@pytest.mark.parametrize("count", range(5))
def test_salon_threshold_and_batch(count):
    req = request()
    ids = [m.character.id for m in req.party]
    req = initialize_health(req, {identity: 1 if i < count else 0.5 for i, identity in enumerate(ids)})
    req, _ = step(req, furina.cast_burst())
    req, _ = step(req, furina.cast_skill())
    original = req.model_dump()
    _, result = step(req, furina.cast_usher())
    assert req.model_dump() == original
    assert result.damages[0].breakdown.talent_multiplier == pytest.approx(1 + 0.1 * count)
    assert len(result.health_events) == count
    assert result.character_states[ID].fanfare == pytest.approx(
        count * DEFINITION.parameter("combat2", "param6", 10) * 100
    )


@pytest.mark.parametrize("cons", [0, 1, 2, 6])
def test_health_fanfare_overflow_and_expiry(cons):
    req, _ = step(request(cons), furina.cast_burst())
    h = req.health_states[ID]
    before = h.current / h.maximum
    req, events, _ = apply_health_changes(
        req, [HealthChange(source_id=ID, target_id=ID, amount=-h.maximum * 0.1, reason="drain")]
    )
    assert req.character_states[ID].fanfare == pytest.approx((150 if cons else 0) + (35 if cons >= 2 else 10))
    assert req.health_states[ID].current / req.health_states[ID].maximum == pytest.approx(before - 0.1)
    req = expire_furina(req, "burst")
    assert not req.character_states[ID].fanfare


@pytest.mark.parametrize("refinement", range(1, 6))
def test_splendor_batch_and_ratio(refinement):
    req = request(2, True)
    req.party[0].weapon = load_weapon("splendoroftranquilwaters", refinement=refinement)
    req, _ = step(req, furina.cast_burst())
    req, _ = step(req, furina.cast_skill())
    req, result = step(req, furina.cast_usher(), equipment_inputs={ID: {'weapon:splendoroftranquilwaters': SplendorTriggers(self_ready=True, teammate_ready=True)}})
    weapon = req.equipment_states[ID].effect('weapon:splendoroftranquilwaters')
    assert weapon.skill_stacks == 1 and weapon.hp_stacks == 1
    assert req.health_states[ID].current / req.health_states[ID].maximum == pytest.approx(
        1 - DEFINITION.parameter("combat2", "param6", 10)
    )
    assert len(result.health_events) == 4


def test_healing_overflow_passive_and_no_recursion():
    req, _ = step(request(), furina.cast_burst())
    req, result = step(req, escoffier.cast_burst(), caster_index=1)
    assert all(e.effective == 0 for e in result.health_events)
    assert req.character_states[ID].fanfare == 0
    assert req.character_states[ID].passive_healing_active
    assert any(e.effect_id == "furina.passive_tick" for e in result.periodic_effects)
    req, result = step(req, furina.cast_passive_tick(), caster_index=0)
    assert len(result.healings) == 4
    assert not result.periodic_effects


def test_batch_order_independence():
    req = request(2)
    req, _ = step(req, furina.cast_burst())
    changes = [
        HealthChange(source_id=ID, target_id=i, amount=-h.maximum * 0.1, reason="drain")
        for i, h in req.health_states.items()
    ]
    a, _, _ = apply_health_changes(req, changes)
    b, _, _ = apply_health_changes(req, list(reversed(changes)))
    assert a.health_states == b.health_states
    assert a.character_states == b.character_states


def test_c6_pneuma_uses_and_miss():
    req = request(6)
    req.character_states[ID].alignment = "pneuma"
    req, _ = step(req, furina.cast_skill())
    for remaining in range(5, -1, -1):
        req, result = step(req, furina.cast_normal_attack_1(), character_inputs={10000089: FurinaTriggers(c6_ready=True)})
        assert req.character_states[ID].c6_remaining == remaining
        assert result.damages[0].breakdown.additive_base_damage > 0
        assert len(result.health_events) == 4
    req, result = step(req, furina.cast_normal_attack_1())
    assert result.damages[0].breakdown.additive_base_damage == 0


def test_c6_ousia_healing_survives_window_end():
    req, _ = step(request(6), furina.cast_skill())
    req, result = step(req, furina.cast_normal_attack_1(), character_inputs={10000089: FurinaTriggers(c6_ready=True)})
    req = expire_furina(req, "c6")
    req, result = step(req, furina.cast_c6_healing_tick())
    assert len(result.healings) == 4
    assert all(item.healing.multiplier == pytest.approx(0.04) for item in result.healings)
    assert req.character_states[ID].c6_healing_duration == 2.9


def test_c4_energy_and_confirmation():
    req, _ = step(request(4), furina.cast_skill())
    with pytest.raises(ValueError, match="C4"):
        step(req, furina.cast_usher())
    req.equipment_states[ID] = EquipmentState(energy=59)
    req, result = step(req, furina.cast_usher(), character_inputs={10000089: FurinaTriggers(c4_ready=True)})
    assert req.equipment_states[ID].energy == 60


def test_health_initialization_required_and_signs():
    req = request()
    req.health_states = {}
    with pytest.raises(ValueError, match="Initialize"):
        calculate_action(req)
    req = request()
    with pytest.raises(ValueError, match="sign"):
        apply_health_changes(req, [HealthChange(source_id=ID, target_id=ID, amount=1, reason="drain")])


def test_pinned_data():
    from pathlib import Path

    validate_furina_data(Path("tests/fixtures/furina"))


def test_c2_overflow_cap_and_no_recursive_events():
    req, _ = step(request(2), furina.cast_burst())
    events_total = []
    for n in range(3):
        changes = [
            HealthChange(
                source_id=ID,
                target_id=i,
                amount=(-0.9 if n % 2 == 0 else 1) * h.maximum,
                reason="drain" if n % 2 == 0 else "healing",
            )
            for i, h in req.health_states.items()
        ]
        req, events, _ = apply_health_changes(req, changes)
        events_total.extend(events)
    assert req.character_states[ID].fanfare == 400
    assert req.character_states[ID].overflow == 400
    assert len(events_total) == 12
    assert any(
        b.hp_percent == pytest.approx(1.4)
        for b in collect_buffs(req, 0)
    )


def test_miss_and_arkhe_do_not_consume_c6():
    req, _ = step(request(6), furina.cast_skill())
    req, result = step(req, furina.cast_normal_attack_1(), hit=False)
    assert req.character_states[ID].c6_remaining == 6 and not result.damages
    req, result = step(req, furina.cast_arkhe(), hit=True, character_inputs={10000089: FurinaTriggers(arkhe_ready=True)})
    assert req.character_states[ID].c6_remaining == 6
    hp = resolve_member_stats(req, 0)["hp"]
    assert result.damages[0].breakdown.additive_base_damage == pytest.approx(hp * .18)


def test_c6_arkhe_never_gets_pneuma_extra_bonus():
    req = request(6)
    req.character_states[ID].alignment = "pneuma"
    req, _ = step(req, furina.cast_skill())
    hp = resolve_member_stats(req, 0)["hp"]
    req, result = step(req, furina.cast_arkhe(), character_inputs={ID: FurinaTriggers(arkhe_ready=True, c6_ready=True)})
    assert result.damages[0].breakdown.additive_base_damage == pytest.approx(hp * .18)
    assert req.character_states[ID].c6_remaining == 6


def test_singer_and_target_scaled_passive():
    req = request(ratios={ID: 0.5})
    req.character_states[ID].alignment = "pneuma"
    req, result = step(req, furina.cast_skill())
    assert not result.damages
    assert 0.84 <= result.periodic_effects[0].interval_multiplier <= 1
    req, result = step(req, furina.cast_singer_tick())
    assert len(result.healings) == 1 and result.health_events[0].effective > 0
    req.character_states[ID].passive_healing_active = True
    req, result = step(req, furina.cast_passive_tick())
    for item in result.healings:
        maximum = req.health_states[item.target_id].maximum
        assert item.healing.scaling_stat_value == pytest.approx(maximum)
        assert item.healing.amount == pytest.approx(0.02 * maximum)


@pytest.mark.parametrize('level', [1, 10, 15])
def test_singer_healing_parameters_are_exported_from_pinned_data(level):
    values = json.loads((Path(__file__).with_name('fixtures') /
                         'furina/stats/talents.json').read_text(encoding='utf-8'))['furina']['combat2']
    parameters = load_skill_parameters('furina', level=level)
    assert parameters['singer_heal_percent'] == pytest.approx(values['param9'][level - 1])
    assert parameters['singer_heal_flat'] == pytest.approx(values['param10'][level - 1])
    assert set(DEFINITION.components) <= parameters.keys()


@pytest.mark.parametrize('cons,level,final_level', [
    (0, 1, 1), (0, 10, 10), (0, 15, 15), (5, 10, 13), (5, 13, 15),
])
def test_singer_healing_uses_shared_parameters_at_effective_talent_level(cons, level, final_level):
    values = json.loads((Path(__file__).with_name('fixtures') /
                         'furina/stats/talents.json').read_text(encoding='utf-8'))['furina']['combat2']
    req = request(cons, ratios={ID: 0.5})
    req.character_states[ID].alignment = 'pneuma'
    req, _ = step(req, furina.cast_skill(level=level))
    assert req.character_states[ID].skill_level == final_level
    req, result = step(req, furina.cast_singer_tick(),
                       character_inputs={'furina': FurinaTriggers(c4_ready=False)})
    healing = result.healings[0].healing
    assert healing.multiplier == pytest.approx(values['param9'][final_level - 1])
    assert healing.flat == pytest.approx(values['param10'][final_level - 1])


def test_splendor_expiry_and_zero_effective_healing():
    from gi_simulator import expire_splendor

    req = request(0, True)
    req, _, _ = apply_health_changes(
        req, [HealthChange(source_id=ID, target_id=ID, amount=100, reason="healing")]
    )
    assert req.equipment_states[ID].effect('weapon:splendoroftranquilwaters').skill_stacks == 0
    req.equipment_inputs = {ID: {'weapon:splendoroftranquilwaters': SplendorTriggers(self_ready=True, teammate_ready=True)}}
    req, _, _ = apply_health_changes(
        req, [HealthChange(source_id=ID, target_id=i, amount=-100, reason="drain") for i in req.health_states]
    )
    ratio = req.health_states[ID].current / req.health_states[ID].maximum
    expired = expire_splendor(req, ID, "hp")
    assert expired.equipment_states[ID].effect('weapon:splendoroftranquilwaters').hp_stacks == 0
    assert expired.health_states[ID].current / expired.health_states[ID].maximum == pytest.approx(ratio)
    assert req.equipment_states[ID].effect('weapon:splendoroftranquilwaters').hp_stacks == 1


def test_state_roundtrip_and_wrong_identity():
    from gi_simulator import FurinaState

    req = request()
    from pydantic import TypeAdapter
    from gi_simulator import CharacterState
    adapter = TypeAdapter(CharacterStates)
    assert adapter.validate_json(adapter.dump_json(req.character_states)) == req.character_states
    with pytest.raises(ValueError):
        req.character_states = {10000114: FurinaState()}


def test_troupe_off_field_only_changes_skill_bonus():
    from gi_simulator import artifacts_from_stats

    req = request()
    req.party[0].artifacts = artifacts_from_stats(
        main_stats=dict(sands="hp_percent", goblet="hydro_damage_bonus", circlet="crit_rate"),
        substats={},
        sets={"goldentroupe": 4},
    )
    req, _ = step(req, furina.cast_skill())
    _, front = step(req, furina.cast_usher())
    _, back = step(req, furina.cast_usher(), active_index=1)
    assert back.damages[0].breakdown.damage_bonus_multiplier - front.damages[
        0
    ].breakdown.damage_bonus_multiplier == pytest.approx(0.25)


def test_c6_pneuma_extra_bonus_requires_trigger_gate():
    req = request(6)
    req.character_states[ID].alignment = "pneuma"
    req, _ = step(req, furina.cast_skill())
    hp = resolve_member_stats(req, 0)["hp"]
    _, ready = step(req, furina.cast_normal_attack_1(), character_inputs={ID: FurinaTriggers(c6_ready=True)})
    _, gated = step(req, furina.cast_normal_attack_1(), character_inputs={ID: FurinaTriggers(c6_ready=False)})
    assert ready.damages[0].breakdown.additive_base_damage == pytest.approx(hp * .43)
    assert gated.damages[0].breakdown.additive_base_damage == pytest.approx(hp * .18)


def test_battle_singer_tick_skips_when_arkhe_switches_on_its_frame(tmp_path):
    # 回归：歌者治疗在第二次重击切回荒性的同一帧开始时，生效前改为跳过而不是报错。
    import json
    from gi_simulator import run_battle_config
    furina = {'character': 'furina', 'weapon': {'key': 'splendoroftranquilwaters', 'refinement': 1},
              'artifacts': {'mode': 'totals', 'sets': {'goldentroupe': 4}, 'total_stats': {
                  'flat_hp': 4780, 'flat_attack': 311, 'hp_percent': 113.2, 'energy_recharge': 10.0,
                  'crit_rate': 56.1, 'crit_damage': 70.0}}}
    actions = ['skill', 'burst', 'normal', 'normal', 'normal', 'normal', 'charged_attack',
               'normal', 'normal', 'normal', 'normal', 'charged_attack']
    (tmp_path / 'team.json').write_text(json.dumps(
        {'party': [furina, *({'character': k} for k in ('escoffier', 'shenhe', 'skirk'))]}))
    (tmp_path / 'seq.json').write_text(json.dumps(
        {'rotations': [{'steps': [{'actor': 'furina', 'actions': actions}, {'wait_seconds': 1}]}]}))
    (tmp_path / 'run.json').write_text(json.dumps(
        {'team': 'team.json', 'sequence': 'seq.json', 'output': None, 'text': None, 'log_mode': 'full'}))
    result = run_battle_config(tmp_path / 'run.json')
    assert result.completed, result.error
    assert any(e.kind == 'tick_skipped' for e in result.logs)


@pytest.mark.parametrize('action', [furina.cast_usher, furina.cast_burst])
def test_base_damage_uses_max_hp_at_cast(action):
    req, _ = step(request(), furina.cast_skill())
    hp = resolve_member_stats(req, 0)['hp']

    def damage(cast_hp):
        return step(req, action(), character_inputs={ID: FurinaTriggers(salon_count=0, cast_hp=cast_hp)})[1].damages[0]
    live, locked = damage(None), damage(hp * 0.8)
    assert damage(hp).non_critical == pytest.approx(live.non_critical)
    assert locked.non_critical == pytest.approx(live.non_critical * 0.8)


def test_battle_locks_max_hp_at_cast():
    """静水流涌之辉在施放爆发后、命中前叠层：爆发伤害仍按施放时的生命值上限计算（gcsim）。"""
    from gi_simulator import ActionCommand, BattleRequest, Rotation, Wait, simulate_battle

    def battle(steps):
        out = simulate_battle(BattleRequest(
            party=request(weapon=True).party, rotations=[Rotation(steps=[*steps, Wait(frames=200)])],
            log_mode='full', damage_mode='expected'))
        assert out.completed, out.error
        return out
    out = battle([ActionCommand(action='skill'), ActionCommand(action='burst')])
    cast = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst')
    burst = next(e for e in out.logs if e.kind == 'damage' and e.details['action'] == 'burst')
    stacks = [e.frame for e in out.logs if e.kind == 'health' and e.details['reason'] == 'drain']
    assert any(cast < frame < burst.frame for frame in stacks)
    breakdown = burst.details['breakdown']
    # 水元素共鸣 25%；命中时另有一层静水流涌之辉 14%，施放时没有。
    assert breakdown['talent_multiplier'] == pytest.approx(1.25 / 1.39)
