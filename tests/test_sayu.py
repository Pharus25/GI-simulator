"""早柚（sayu）机制与战斗验收测试。"""
import json
from enka.enums.gi import Element
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Rotation,
    SimulationRequest,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    initialize_health,
    load_character,
    simulate_battle,
)
from gi_simulator.catalog.characters import SAYU, XIANGLING
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import PartyMember
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.health import HealthState
from gi_simulator.models.reactions import Reaction
from gi_simulator.skills.sayu.actions import (
    burst,
    cast_burst,
    cast_skill,
    charged_attack,
    charged_spin,
    daruma,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_3_hit_1,
    plunge_collision,
    skill_kick_hold,
    skill_kick_press,
    skill_windwheel,
)
from gi_simulator.skills.sayu.definition import DEFINITION
from gi_simulator.skills.sayu.models import SayuInputs, SayuState


def _make_request(cons: int = 0, ascension: int = 6, level: int = 90, action=None, extra_members=()):
    sayu = load_character('sayu', level=level, ascension=ascension)
    party = [PartyMember(character=sayu, constellation=cons), *extra_members]
    req = ActionRequest(
        party=party,
        caster_index=0,
        active_index=0,
        action=action or cast_skill(),
    )
    return initialize_health(req)


def test_registration_and_upstream_data():
    registration = character_registration('sayu')
    resolve(registration.validate_data)(None)


def test_single_hits_and_talent_upgrades():
    sayu = load_character('sayu', level=90, ascension=6)
    assert normal_attack_1(level=10).damage_type == 'normal'
    assert normal_attack_3_hit_1(level=10).damage_type == 'normal'
    assert charged_spin(level=10).damage_type == 'charged'
    assert charged_attack(level=10).damage_type == 'charged'
    assert plunge_collision(level=10).damage_type == 'plunge'
    assert low_plunge(level=10).damage_type == 'plunge'
    assert high_plunge(level=10).damage_type == 'plunge'
    assert skill_windwheel(level=10).element == Element.ANEMO
    assert burst(level=10).element == Element.ANEMO

    # C3 提升爆发等级，C5 提升战技等级
    c0_req = _make_request(cons=0, action=cast_burst(level=10))
    c3_req = _make_request(cons=3, action=cast_burst(level=10))
    c5_req = _make_request(cons=5, action=cast_skill(level=10))
    assert DEFINITION.action_level(c0_req, 'combat3') == 10
    assert DEFINITION.action_level(c3_req, 'combat3') == 13
    assert DEFINITION.action_level(c5_req, 'combat2') == 13
    assert calculate_damage(SimulationRequest(character=sayu, skill=daruma(level=13, level_mode='final'))).expected > calculate_damage(
        SimulationRequest(character=sayu, skill=daruma(level=10, level_mode='final'))).expected


def test_c2_tap_and_hold_bonus():
    # 点按：2 命舞踢伤害 +3.3%，风风轮不享受
    c0_tap = calculate_action(_make_request(cons=0, action=cast_skill()))
    c2_tap = calculate_action(_make_request(cons=2, action=cast_skill()))
    assert c2_tap.damages[0].expected == pytest.approx(c0_tap.damages[0].expected)
    assert c2_tap.damages[1].expected > c0_tap.damages[1].expected

    # 长按 600 帧（21 跳风风轮，上限 20 层 = +66%）与未达到上限（hold=90 -> 4 跳 = +13.2%）
    res_90 = simulate_battle(BattleRequest(
        party=[{'character': 'sayu', 'constellation': 2}],
        rotations=[Rotation(steps=[ActionCommand(action='skill[hold=90]')])],
        damage_mode='expected',
    ))
    assert res_90.final_state['characters'][str(SAYU.character_id)]['c2_stacks'] == 4

    res_600 = simulate_battle(BattleRequest(
        party=[{'character': 'sayu', 'constellation': 2}],
        rotations=[Rotation(steps=[ActionCommand(action='skill[hold=600]')])],
        damage_mode='expected',
    ))
    assert res_600.final_state['characters'][str(SAYU.character_id)]['c2_stacks'] == 20


def test_explicit_hold_absorption_and_state_roundtrip():
    req = _make_request(cons=0, action=cast_skill(hold=60))
    req = req.model_copy(update={'character_inputs': {SAYU.character_id: SayuInputs(absorbed='pyro')}})
    snapshot_before = req.model_dump(mode='json')
    res = calculate_action(req)
    assert req.model_dump(mode='json') == snapshot_before
    # hold=60 -> 3 跳风风轮 + 1 舞踢 + 3 跳火伤 + 1 火踢 = 8 段
    assert len(res.damages) == 8
    next_req = apply_action_result(req, res)
    assert SAYU.character_id not in next_req.character_inputs
    restored = SayuState.model_validate_json(next_req.character_states[SAYU.character_id].model_dump_json())
    assert restored.absorbed == 'pyro'


def test_daruma_hp_threshold_and_c1_c6():
    # C0：前台满血只攻击不治疗；低血量（<=70%）只治疗不攻击
    req_full = _make_request(cons=0, action=cast_burst())
    res_burst = calculate_action(req_full)
    req_tick = apply_action_result(req_full, res_burst).model_copy(
        update={'action': DEFINITION.action('daruma', 10, 'final')}
    )
    tick_high = calculate_action(req_tick)
    assert len(tick_high.damages) == 1
    assert len(tick_high.healings) == 0

    req_low = req_tick.model_copy(deep=True)
    h = req_low.health_states[SAYU.character_id]
    req_low.health_states[SAYU.character_id] = h.model_copy(update={'current': h.maximum * 0.5})
    tick_low = calculate_action(req_low)
    assert len(tick_low.damages) == 0
    assert len(tick_low.healings) == 1

    # C1：无视血量限制，同时攻击和治疗
    req_c1 = _make_request(cons=1, action=cast_burst())
    req_c1_tick = apply_action_result(req_c1, calculate_action(req_c1)).model_copy(
        update={'action': DEFINITION.action('daruma', 10, 'final')}
    )
    tick_c1 = calculate_action(req_c1_tick)
    assert len(tick_c1.damages) == 1
    assert len(tick_c1.healings) == 1

    # C6：按元素精通提高不倒貉貉攻击与治疗
    req_c6 = _make_request(cons=6, action=cast_burst())
    req_c6_tick = apply_action_result(req_c6, calculate_action(req_c6)).model_copy(
        update={'action': DEFINITION.action('daruma', 13, 'final')}
    )
    tick_c6 = calculate_action(req_c6_tick)
    assert tick_c6.damages[0].expected > tick_c1.damages[0].expected
    assert tick_c6.healings[0].healing.amount > tick_c1.healings[0].healing.amount


def test_a1_and_c4_on_swirl_event():
    from gi_simulator.models.actions import ActionEffects

    xiangling = load_character('xiangling', level=90, ascension=6)
    req = _make_request(
        cons=4,
        ascension=1,
        level=40,
        extra_members=(PartyMember(character=xiangling),),
    )
    hooks = resolve(character_registration('sayu').hooks_loader)()
    effects = calculate_action(req)
    next_req = apply_action_result(req, effects)
    out = ActionEffects()
    event = ReactionEvent(source_id=SAYU.character_id, reaction=Reaction.SWIRL, elements=[Element.ANEMO, Element.HYDRO])
    hooks.on_event(next_req, event, out)
    assert len(out.healings) == 1
    assert out.healings[0].target == 'party'
    assert any(e.amount == pytest.approx(1.2) for e in out.energy_events)

    # 2 秒内置冷却内再次触发不生效
    out2 = ActionEffects()
    hooks.on_event(next_req, event, out2)
    assert len(out2.healings) == 0
    assert len(out2.energy_events) == 0


def test_battle_determinism_and_absorption_priority():
    req = BattleRequest(
        party=[
            {'character': 'xiangling', 'constellation': 0},
            {'character': 'sayu', 'constellation': 0},
        ],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='sayu'),
            ActionCommand(actor='sayu', action='skill[hold=60]'),
            Wait(frames=120),
        ])],
        damage_mode='expected',
        seed=42,
    )
    res1 = simulate_battle(req)
    res2 = simulate_battle(req)
    assert res1.completed and res2.completed
    assert res1.total_damage == pytest.approx(res2.total_damage)
    assert res1.final_state['characters'][str(SAYU.character_id)]['absorbed'] == 'pyro'


def test_battle_a1_swirl_healing_and_burst_cast_healing():
    req = BattleRequest(
        party=[
            {'character': 'xiangling', 'constellation': 0},
            {'character': 'sayu', 'constellation': 0},
        ],
        health_states={XIANGLING.character_id: HealthState(current=4000, maximum=15000)},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='sayu'),
            ActionCommand(actor='sayu', action='skill[hold=90]'),
            ActionCommand(actor='sayu', action='burst'),
            Wait(frames=60),
        ])],
        damage_mode='expected',
        seed=1,
    )
    res = simulate_battle(req)
    assert res.completed

    # 突破一：长按战技期间触发扩散当帧，全队获得治疗且香菱血量实际上升
    swirl_frames = [
        log.frame for log in res.logs
        if log.kind == 'reaction' and log.details.get('reaction') == 'swirl'
    ]
    assert swirl_frames
    first_swirl = swirl_frames[0]
    a1_heals = [
        log for log in res.logs
        if log.kind == 'health' and log.frame == first_swirl and log.details.get('target_id') == XIANGLING.character_id
    ]
    assert len(a1_heals) == 1
    assert a1_heals[0].details['effective'] > 300

    # 元素爆发：发动治疗在施放当帧结算（早于第 12 帧的爆发命中）
    burst_start = next(
        log.frame for log in res.logs
        if log.kind == 'action_start' and log.details.get('action') == 'burst'
    )
    burst_heals = [
        log for log in res.logs
        if log.kind == 'healing' and log.frame == burst_start and log.details.get('target') == XIANGLING.character_id
    ]
    assert len(burst_heals) == 1
    assert burst_heals[0].details['amount'] > 0
