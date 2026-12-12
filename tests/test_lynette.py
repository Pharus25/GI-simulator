"""character lynette: acceptance tests."""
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
from gi_simulator.models.health import HealthState
from gi_simulator.skills.furina.models import FurinaState
from gi_simulator.skills.lynette import actions as lynette
from gi_simulator.skills.lynette.definition import CHARACTER_ID, DEFINITION
from gi_simulator.skills.lynette.models import LynetteInputs, LynetteState


def test_registration_and_upstream_data():
    registration = character_registration('lynette')
    resolve(registration.validate_data)(None)
    assert registration.energy_max == 70
    assert registration.constellation_id == 8301


def test_basic_attacks_and_invalid_action():
    party = [PartyMember(character=load_character('lynette'))]
    n3 = calculate_action(ActionRequest(action=DEFINITION.action('normal_attack_3', 10), party=party))
    assert len(n3.damages) == 2

    ca = calculate_action(ActionRequest(action=DEFINITION.action('charged_attack', 10), party=party))
    assert len(ca.damages) == 2

    with pytest.raises(ValueError, match='Unsupported lynette action'):
        calculate_action(ActionRequest(action=DEFINITION.action('unknown_action', 10), party=party))


def test_explicit_skill_heal_drain_and_immutability():
    char = load_character('lynette')
    party = [PartyMember(character=char, constellation=6)]
    request = ActionRequest(
        action=lynette.cast_skill(),
        party=party,
        health_states={CHARACTER_ID: HealthState(current=10000, maximum=20000)},
        character_inputs={CHARACTER_ID: LynetteInputs(skill_hit=True, drain_ticks=4)},
    )
    snapshot = request.model_copy(deep=True)
    result = calculate_action(request)
    assert request.model_dump() == snapshot.model_dump()
    assert len(result.healings) == 1
    expected_heal = result.healings[0].healing.amount
    assert expected_heal == pytest.approx(0.25 * 12397.4035882, rel=1e-4)
    # 90 级裸装生命上限 12397.4，初始 50% 血量 (6198.7) 扣血 4 次 (0.94^4) 后加治疗量
    expected_hp = (0.5 * 12397.4035882) * (0.94 ** 4) + expected_heal
    updated = apply_action_result(request, result)
    assert updated.health_states[CHARACTER_ID].current == pytest.approx(expected_hp, rel=1e-4)
    state = updated.character_states[CHARACTER_ID]
    assert state.c6_active is True
    restored = LynetteState.model_validate_json(state.model_dump_json())
    assert restored == state


def test_battle_skill_heal_4_drains_furina_fanfare_and_c4_independent_timers():
    party = [
        PartyMember(character=load_character('lynette'), constellation=4),
        PartyMember(character=load_character('furina'), constellation=0),
    ]
    req = BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        health_states={CHARACTER_ID: HealthState(current=10000, maximum=20000)},
        rotations=[
            Rotation(
                steps=[
                    Swap(actor='furina'),
                    ActionCommand(action='burst'),
                    Swap(actor='lynette'),
                    ActionCommand(action='skill'),
                    ActionCommand(action='skill'),
                    Wait(frames=360),
                ]
            )
        ],
    )
    res = simulate_battle(req)
    assert res.completed, res.error
    drain_logs = [
        log for log in res.logs
        if log.kind == 'health' and log.actor == CHARACTER_ID and log.details.get('reason') == 'drain'
    ]
    heal_logs = [
        log for log in res.logs
        if log.kind == 'healing' and log.actor == CHARACTER_ID
    ]
    # C4 两次战技均命中：2 次治疗，各自独立触发 4 次扣血 = 8 次扣血
    assert len(heal_logs) == 2
    assert len(drain_logs) == 8
    # 第 2 次战技在 10 秒内：流涌之刃仅触发 1 次
    blade_logs = [log for log in res.logs if log.kind == 'damage' and '流涌之刃' in log.details.get('skill', '')]
    assert len(blade_logs) == 1
    # 扣血与治疗均触发健康事件，芙宁娜获得气氛值
    furina_state = res.final_state['characters'][str(10000089)]
    assert furina_state['fanfare'] > 0


def test_battle_hold_and_c6_infusion_duration():
    party = [
        PartyMember(character=load_character('lynette'), constellation=6),
    ]
    req = BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[
            Rotation(
                steps=[
                    ActionCommand(action='skill[hold=90]'),
                    ActionCommand(action='normal'),
                    Wait(frames=360),
                    ActionCommand(action='normal'),
                ]
            )
        ],
    )
    res = simulate_battle(req)
    assert res.completed, res.error
    # hold=90 -> delay=124 -> hit=140, C6 start=129, duration=360 -> expire at 489
    c6_starts = [log for log in res.logs if log.kind == 'lynette_c6_start']
    assert len(c6_starts) == 1
    assert c6_starts[0].frame == 129
    normals = [log for log in res.logs if log.kind == 'damage' and '迅捷礼刺剑' in log.details.get('skill', '')]
    assert len(normals) == 2
    assert normals[0].details['element'] == 'anemo'
    assert normals[1].details['element'] == 'none'


def test_battle_burst_ticks_a1_a4_and_absorb_priority():
    # 队伍 4 种元素（风/冰/火/水）-> A1 +20% 攻击力；敌人同时有冰和火时按冰 > 火 > 水 > 雷优先转化冰
    party = [
        PartyMember(character=load_character('lynette'), constellation=2),
        PartyMember(character=load_character('kaeya')),
        PartyMember(character=load_character('bennett')),
        PartyMember(character=load_character('xingqiu')),
    ]
    req = BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[
            Rotation(
                steps=[
                    Swap(actor='kaeya'),
                    ActionCommand(action='skill'),
                    Swap(actor='lynette'),
                    ActionCommand(action='burst'),
                    Wait(frames=800),
                ]
            )
        ],
    )
    res = simulate_battle(req)
    assert res.completed, res.error
    ticks = [log for log in res.logs if log.kind == 'damage' and '惊奇猫猫盒' in log.details.get('skill', '')]
    assert len(ticks) == 11
    vivid = [log for log in res.logs if log.kind == 'damage' and '彩练术弹' in log.details.get('skill', '')]
    # C2 每次发射 2 枚；转化在出现后第 18 帧，12 秒内发射 5 轮 = 10 枚，全部为冰元素且含 A4 15% 增伤
    assert len(vivid) == 10
    assert all(v.details['element'] == 'cryo' for v in vivid)
    assert any(u['name'] == '道具完备' for u in vivid[0].details['buff_usages'])
    assert any(u['name'] == '巧施协同' and u['values'].get('attack_percent') == pytest.approx(0.20)
               for u in ticks[0].details['buff_usages'])


def test_battle_late_absorb_stops_at_box_end_and_log_consistency():
    party = [
        PartyMember(character=load_character('lynette'), constellation=0),
        PartyMember(character=load_character('kaeya')),
    ]
    req = BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[
            Rotation(
                steps=[
                    ActionCommand(action='burst'),
                    Wait(frames=300),
                    Swap(actor='kaeya'),
                    ActionCommand(action='skill'),
                    Wait(frames=600),
                ]
            )
        ],
    )
    res_full = simulate_battle(req)
    res_none = simulate_battle(req.model_copy(update={'log_mode': 'none'}))
    assert res_full.total_damage == pytest.approx(res_none.total_damage)

    # 盒子第 14 帧出现、第 734 帧到期；晚转化后彩练术弹应在 734 帧前停止发射
    absorb_logs = [log for log in res_full.logs if log.kind == 'lynette_box_absorb']
    assert len(absorb_logs) == 1
    assert absorb_logs[0].frame > 350
    vivid = [log for log in res_full.logs if log.kind == 'damage' and '彩练术弹' in log.details.get('skill', '')]
    assert len(vivid) == 2
    assert all(v.frame <= 734 + 15 for v in vivid)


def test_battle_swirl_aoe_converts_box_five_frames_later():
    """爆发第 18 帧扩散敌人附着，扩散的范围伤害 5 帧后命中盒子使其转化，早于第 32 帧的首次附着检查。"""
    res = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('bennett'), constellation=0),
            PartyMember(character=load_character('lynette'), constellation=0),
        ],
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), Swap(actor='lynette'), ActionCommand(action='burst'), Wait(frames=300),
        ])],
    ))
    assert res.completed, res.error
    start = next(e.frame for e in res.logs if e.kind == 'action_start' and e.details.get('action') == 'burst')
    absorb = [e for e in res.logs if e.kind == 'lynette_box_absorb']
    assert [(e.frame - start, e.details['element']) for e in absorb] == [(23, 'pyro')]
