"""珐露珊（faruzan）单步、显式状态与按帧战斗验收测试。"""
import copy
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    load_weapon,
    make_followup_request,
    simulate_battle,
)
from gi_simulator.engine.reaction_runtime import build_reaction_request, prepare_reaction_damage
from gi_simulator.models.reactions import Reaction
from gi_simulator.models.skill import Element
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.faruzan import (
    CHARACTER_ID,
    DEFINITION,
    FaruzanInputs,
    FaruzanState,
    burst_damage,
    cast_burst,
    cast_charged_attack,
    cast_skill,
    charged_attack,
    normal_attack_1,
    pressurized_collapse,
    skill_damage,
)


def _faruzan_member(*, cons: int = 0, asc: int = 6, weapon_key: str = 'amosbow') -> PartyMember:
    return PartyMember(
        character=load_character('faruzan', level=90, ascension=asc),
        weapon=load_weapon(weapon_key, level=90, ascension=6, refinement=1),
        constellation=cons,
    )


def _xiao_member(*, cons: int = 0) -> PartyMember:
    return PartyMember(
        character=load_character('xiao', level=90, ascension=6),
        weapon=load_weapon('staffofhoma', level=90, ascension=6, refinement=1),
        constellation=cons,
    )


def test_registration_and_upstream_data():
    registration = character_registration('faruzan')
    assert registration.key == 'faruzan'
    assert registration.energy_max == 80
    resolve(registration.validate_data)(None)


def test_damage_components_and_talent_upgrades():
    n1 = normal_attack_1(level=10)
    ca = charged_attack(level=10)
    e = skill_damage(level=10)
    vc = pressurized_collapse(level=10)
    q = burst_damage(level=10)
    assert n1.element == Element.NONE and n1.damage_type == 'normal'
    assert ca.element == Element.ANEMO and ca.damage_type == 'charged'
    assert e.element == Element.ANEMO and e.damage_type == 'skill'
    assert vc.element == Element.ANEMO and vc.damage_type == 'skill'
    assert q.element == Element.ANEMO and q.damage_type == 'burst'

    c0 = _faruzan_member(cons=0)
    c3 = _faruzan_member(cons=3)
    c5 = _faruzan_member(cons=5)
    assert DEFINITION.action_level(ActionRequest(party=[c3], action=cast_skill()), 'combat2') == 13
    assert DEFINITION.action_level(ActionRequest(party=[c5], action=cast_burst()), 'combat3') == 13
    assert DEFINITION.action_level(ActionRequest(party=[c0], action=cast_skill()), 'combat2') == 10


def test_explicit_skill_hold0_c1_c4_and_a4_c6():
    f_c4 = _faruzan_member(cons=6, asc=6)
    xiao = _xiao_member()
    req = ActionRequest(party=[f_c4, xiao], caster_index=0, active_index=0, action=cast_skill())
    snapshot = copy.deepcopy(req)

    # 施放战技 -> 1 命及以上获得 2 次疾风示现
    res_e = calculate_action(req)
    assert req == snapshot  # 输入请求不被修改
    req = apply_action_result(req, res_e)
    assert req.character_states[CHARACTER_ID].manifest_gale_charges == 2

    # 未蓄满 hold=0 不消耗疾风示现（按本地描述）
    res_aim0 = calculate_action(req.model_copy(update={'action': cast_charged_attack(hold=0)}))
    assert not res_aim0.followups
    req = apply_action_result(req, res_aim0)
    assert req.character_states[CHARACTER_ID].manifest_gale_charges == 2

    # 满蓄力 hold=1 消耗 1 次并产生风压坍陷追击，4 命风涡回 2 点能量
    res_aim1 = calculate_action(req.model_copy(update={'action': cast_charged_attack(hold=1)}))
    assert len(res_aim1.followups) == 1
    req = apply_action_result(req, res_aim1)
    assert req.character_states[CHARACTER_ID].manifest_gale_charges == 1

    res_vortex = calculate_action(make_followup_request(req, res_aim1.followups[0]))
    assert any(ev.amount == 2.0 and ev.target_id == CHARACTER_ID for ev in res_vortex.energy_events)
    req = apply_action_result(req, res_vortex)

    # 施放爆发施加祈风之赐与诡风之祸；A4 与 C6 暴伤生效
    res_q = calculate_action(req.model_copy(update={'action': cast_burst()}))
    req = apply_action_result(req, res_q)
    assert any(e.effect_id == 'faruzan.prayerful_wind' for e in req.party[1].buffs)
    assert any(e.effect_id == 'faruzan.perfidious_wind' for e in req.enemy_buffs)

    # 切魈造成风伤时：C6 风伤暴伤 +40%、A4 附加 32% 珐露珊基础攻击力
    res_xiao_with = calculate_action(req.model_copy(update={
        'caster_index': 1, 'active_index': 1,
        'action': Skill(name='测试风伤', multiplier=100, element='anemo', damage_type='plunge'),
    }))
    assert res_xiao_with.damages[0].effective_crit_damage > 0.9  # 含 40% 暴伤加成
    assert res_xiao_with.damages[0].breakdown.additive_base_damage > 0


def test_state_and_input_json_roundtrip():
    state = FaruzanState(manifest_gale_charges=2, skill_level=13, burst_level=13, a4_ready=False, c6_ready=False)
    assert FaruzanState.model_validate_json(state.model_dump_json()) == state
    inputs = FaruzanInputs(prayerful_wind_active=True, consume_manifest_gale=False)
    assert FaruzanInputs.model_validate_json(inputs.model_dump_json()) == inputs


def test_c6_stellar_swirl_crit_damage_in_prepare_reaction_damage():
    f_c6 = _faruzan_member(cons=6, asc=6)
    xiao = _xiao_member()
    req = ActionRequest(party=[f_c6, xiao], caster_index=0, active_index=0, action=cast_burst())
    req = apply_action_result(req, calculate_action(req))

    # 通过 prepare_reaction_damage 验证 6 命给星扩散加 40% 暴伤
    dmg_req = build_reaction_request(req, Reaction.STELLAR_SWIRL, 'anemo', {xiao.character.id})
    prepared = prepare_reaction_damage(req, dmg_req)
    assert any(
        '妙道合真' in u.name and u.values.get('reaction.crit_damage') == pytest.approx(0.4)
        for c in prepared.result.contributions
        for u in (c.buff_usages or ())
    )


def test_battle_a1_aim_dash_cancel_and_expiry():
    f_c1 = _faruzan_member(cons=1, asc=6)
    # 战技后第 49 帧出手并立即冲刺取消，飓烈箭与风涡仍命中
    res = simulate_battle(BattleRequest(
        party=[f_c1],
        damage_mode='expected',
        log_mode='attacks',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='dash'),
            Wait(frames=120),
        ])],
    ))
    assert res.completed
    names = [log.details['skill'] for log in res.logs]
    assert '迴身箭术 · 满蓄力瞄准射击' in names
    assert '非想风天 · 风压坍陷风涡伤害' in names

    # 疾风示现 18 秒（1080 帧）过期后恢复 86 帧出手（12+1080=1092 帧后释放）
    res_exp = simulate_battle(BattleRequest(
        party=[f_c1],
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=1100),
            ActionCommand(action='charged_attack'),
            Wait(frames=120),
        ])],
    ))
    assert res_exp.completed
    ca_starts = [log for log in res_exp.logs if log.kind == 'action_start' and log.details.get('action') == 'charged_attack']
    assert len(ca_starts) == 1
    assert ca_starts[0].details['timing']['hit_frames'] == [96.0]  # 86 + 10
    assert not any(log.kind == 'damage' and '风压坍陷' in log.details.get('skill', '') for log in res_exp.logs)


def test_battle_burst_recast_cancels_old_polyhedron():
    f_c2 = _faruzan_member(cons=2, asc=6)
    res = simulate_battle(BattleRequest(
        party=[f_c2],
        damage_mode='expected',
        log_mode='full',
        equipment_states={'faruzan': {'energy': 80}},
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Wait(frames=1200),
        ])],
    ))
    assert res.completed
    # C2 持续 1105 帧（43+1105=1148 帧最后一次刷新祈风之赐）
    buff_frames = [
        log.frame for log in res.logs
        if log.kind == 'buff' and log.details.get('effect') == 'faruzan.prayerful_wind' and log.details.get('operation') == 'refresh'
    ]
    assert buff_frames[0] == 43
    assert buff_frames[-1] == 43 + 745 + 360
