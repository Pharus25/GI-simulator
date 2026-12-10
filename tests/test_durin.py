"""杜林：机制与按帧战斗验收测试。"""
import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HitContext,
    Reaction,
    ReactionEvent,
    Rotation,
    Wait,
    apply_action_result,
    build_artifacts,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.catalog.characters import BENNETT, DURIN, SUCROSE
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.durin.actions import (
    cast_burst,
    cast_burst_black_dot,
    cast_burst_white_dot,
    cast_skill,
    cast_skill_black,
)
from gi_simulator.skills.durin.models import DurinHitInputs, DurinState


def _member(key: str = 'durin', cons: int = 0, asc: int = 6):
    return {'character': load_character(key, level=90, ascension=asc), 'constellation': cons}


def test_registration_and_upstream_data():
    registration = character_registration('durin')
    resolve(registration.validate_data)(None)
    assert registration.energy_max == 70
    assert 'skill_white' in registration.skill_casts
    assert 'skill_black' in registration.skill_casts


def test_skill_window_and_recast_forms():
    req = ActionRequest(party=[_member()], action=cast_skill())
    res1 = calculate_action(req)
    assert res1.damages == []
    assert res1.character_states[DURIN.character_id].essential_transformation is True

    # 窗口内再次施放战技 -> 白化之是
    req2 = apply_action_result(req, res1).model_copy(update={'action': cast_skill()})
    res2 = calculate_action(req2)
    assert len(res2.damages) == 1
    state2 = res2.character_states[DURIN.character_id]
    assert state2.essential_transformation is False
    assert state2.form == 'white'
    assert state2.energy_icd_active is True
    assert len(res2.energy_events) == 1
    assert res2.energy_events[0].amount == pytest.approx(33.0)

    # 黑度之否（3 段）覆盖白化之是，且 6s 能量 ICD 内不再回能
    req3 = apply_action_result(req2, res2).model_copy(update={'action': cast_skill_black()})
    res3 = calculate_action(req3)
    assert len(res3.damages) == 3
    state3 = res3.character_states[DURIN.character_id]
    assert state3.form == 'black'
    assert res3.energy_events == []


def test_burst_white_and_black_forms_a1_a4():
    # 白形态：A1 减抗（带魔女会 1.75x = 35%）、A4 10 层消耗提升原本伤害
    durin = _member(cons=0, asc=6)
    sucrose = _member('sucrose', cons=0)
    req_white = ActionRequest(party=[durin, sucrose], action=cast_burst())
    res_burst_w = calculate_action(req_white)
    assert len(res_burst_w.damages) == 3
    st_w = res_burst_w.character_states[DURIN.character_id]
    assert st_w.burst_mode == 'white'
    assert st_w.a4_stacks == 10

    # 触发火扩散 -> A1 降低火与风抗性 35%
    req_swirl = apply_action_result(req_white, res_burst_w).model_copy(update={
        'action': cast_burst_white_dot(),
        'combat_events': [ReactionEvent(source_id=SUCROSE.character_id, reaction=Reaction.SWIRL, elements=[Element.PYRO, Element.ANEMO])],
    })
    res_dot = calculate_action(req_swirl)
    assert res_dot.character_states[DURIN.character_id].a4_stacks == 9
    req_no_a4 = req_swirl.model_copy(deep=True)
    req_no_a4.character_states[DURIN.character_id].a4_stacks = 0
    res_dot_no_a4 = calculate_action(req_no_a4)
    assert res_dot.damages[0].expected > res_dot_no_a4.damages[0].expected

    # 黑形态：A1 蒸发/融化反应伤害加成 70%（魔导·秘仪）
    req_black = ActionRequest(
        party=[durin, sucrose],
        character_states={DURIN.character_id: DurinState(form='black')},
        action=cast_burst(travel=12),
    )
    res_burst_b = calculate_action(req_black)
    assert res_burst_b.character_states[DURIN.character_id].burst_mode == 'black'
    assert res_burst_b.character_states[DURIN.character_id].burst_travel == 12
    req_dot_hex = apply_action_result(req_black, res_burst_b).model_copy(update={
        'action': cast_burst_black_dot(),
        'reaction': Reaction.VAPORIZE,
    })
    res_vape_hex = calculate_action(req_dot_hex)

    req_solo = ActionRequest(
        party=[durin],
        character_states={DURIN.character_id: DurinState(form='black')},
        action=cast_burst(),
    )
    res_solo_b = calculate_action(req_solo)
    req_dot_solo = apply_action_result(req_solo, res_solo_b).model_copy(update={
        'action': cast_burst_black_dot(),
        'reaction': Reaction.VAPORIZE,
    })
    res_vape_solo = calculate_action(req_dot_solo)
    assert res_vape_hex.damages[0].expected > res_vape_solo.damages[0].expected


def test_constellations_c1_c2_c4_c6():
    durin_c6 = _member(cons=6, asc=6)
    bennett = _member('bennett', cons=0)

    # C1 白形态：队友获得 20 层，消耗 1 层，C4 c4_free_c1=True 时不消耗
    req = ActionRequest(party=[durin_c6, bennett], action=cast_burst())
    res_b = calculate_action(req)
    st = res_b.character_states[DURIN.character_id]
    assert st.c1_party_stacks.get(BENNETT.character_id) == 20
    assert DURIN.character_id not in st.c1_party_stacks
    assert any(e.effect_id == 'durin.c6_def_shred' for e in res_b.applied_effects)

    from gi_simulator.skills.bennett.actions import cast_skill as bennett_skill
    req_ben_free = apply_action_result(req, res_b).model_copy(update={
        'caster_index': 1,
        'active_index': 1,
        'action': bennett_skill(),
        'hit_contexts': [HitContext(character_inputs={DURIN.character_id: DurinHitInputs(c4_free_c1=True)})],
    })
    res_ben_free = calculate_action(req_ben_free)
    assert res_ben_free.character_states[DURIN.character_id].c1_party_stacks[BENNETT.character_id] == 20

    req_ben_paid = apply_action_result(req, res_b).model_copy(update={
        'caster_index': 1,
        'active_index': 1,
        'action': bennett_skill(),
    })
    res_ben_paid = calculate_action(req_ben_paid)
    assert res_ben_paid.character_states[DURIN.character_id].c1_party_stacks[BENNETT.character_id] == 19

    # C1 黑形态：杜林自己获得 20 层，爆发命中消耗 2 层（3 段消耗 6 层，剩余 14 层）
    req_black = ActionRequest(
        party=[durin_c6, bennett],
        character_states={DURIN.character_id: DurinState(form='black')},
        action=cast_burst(),
    )
    res_bb = calculate_action(req_black)
    assert res_bb.character_states[DURIN.character_id].c1_party_stacks[DURIN.character_id] == 14

    # C2：触发蒸发后全队获得水/火 50% 增伤
    req_vape = apply_action_result(req_black, res_bb).model_copy(update={
        'action': cast_burst_black_dot(),
        'combat_events': [ReactionEvent(source_id=DURIN.character_id, reaction=Reaction.VAPORIZE, elements=[Element.PYRO, Element.HYDRO])],
    })
    res_c2 = calculate_action(req_vape)
    c2_ids = {e.effect_id for e in res_c2.applied_effects}
    assert 'durin.c2_pyro' in c2_ids and 'durin.c2_hydro' in c2_ids


def test_battle_determinism_and_state_roundtrip():
    battle = BattleRequest(
        party=[_member(cons=6)],
        damage_mode='sampled',
        seed=42,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            ActionCommand(action='burst[travel=12]'),
            ActionCommand(action='normal'),
            Wait(frames=1350),
        ])],
    )
    r1 = simulate_battle(battle)
    r2 = simulate_battle(battle)
    assert r1.completed and r2.completed
    assert r1.total_damage == pytest.approx(r2.total_damage)
    assert r1.duration_frames == r2.duration_frames

    raw_state = r1.final_state['characters'][str(DURIN.character_id)]
    restored = DurinState.model_validate(raw_state)
    assert restored == DurinState.model_validate_json(restored.model_dump_json())

    b_exp = battle.model_copy(update={'damage_mode': 'expected', 'log_mode': 'full'})
    b_none = battle.model_copy(update={'damage_mode': 'expected', 'log_mode': 'none'})
    assert simulate_battle(b_exp).total_damage == pytest.approx(simulate_battle(b_none).total_damage)


def test_burst_recast_while_active_cancels_old_dragon():
    """爆发持续中重新施放爆发：旧龙在施放帧起停止，新龙首跳在施放后的正常偏移帧。"""
    member = {
        **_member(cons=0),
        'artifacts': build_artifacts({
            'mode': 'manual',
            'main_stats': {'sands': 'energy_recharge', 'goblet': 'pyro_damage_bonus', 'circlet': 'crit_rate'},
            'substats': {'energy_recharge': 220},
            'sets': {},
        }),
    }
    battle = BattleRequest(
        party=[member],
        damage_mode='expected',
        log_mode='attacks',
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Wait(frames=900),  # 白焰之龙持续中，约 1004 帧后切黑重放
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            Wait(frames=100),  # 吸收转变·黑度之否产球以补足 70 能量
            ActionCommand(action='burst'),
            Wait(frames=300),
        ])],
    )
    res = simulate_battle(battle)
    assert res.completed, res.error

    # log_mode='attacks' 仅保留伤害日志；用 full 模式获取爆发起始帧
    res_full = simulate_battle(battle.model_copy(update={'log_mode': 'full'}))
    burst_starts = [
        log.frame for log in res_full.logs
        if log.kind == 'action_start' and log.details.get('action') == 'burst'
    ]
    assert len(burst_starts) == 2
    second_burst_frame = burst_starts[1]

    white_dots = [
        log.frame for log in res.logs
        if log.kind == 'damage' and '白焰之龙' in log.details.get('skill', '')
    ]
    black_dots = [
        log.frame for log in res.logs
        if log.kind == 'damage' and '黑蚀之龙' in log.details.get('skill', '')
    ]
    assert white_dots and all(f < second_burst_frame for f in white_dots)
    # 黑蚀之龙首跳 = second_burst_frame + ceil(175.4) + default travel(9) = second_burst_frame + 185
    assert black_dots[0] == second_burst_frame + 185
