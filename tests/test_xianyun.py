"""闲云：上游数据、步天梯与闲云冲击波、仙力助推、风翎、洞中仙与 0–6 命验收测试。"""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HealthState,
    PartyMember,
    Rotation,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.xianyun import (
    CHARACTER_ID,
    XianyunInputs,
    cast_burst,
    cast_high_plunge,
    cast_low_plunge,
    cast_skill,
    cast_skill_2,
    cast_skill_3,
    driftcloud_wave_1,
    expire_xianyun,
)
from gi_simulator.skills.xiao import cast_high_plunge as xiao_high_plunge


def test_registration_and_upstream_data():
    registration = character_registration('xianyun')
    resolve(registration.validate_data)(None)


def test_skyladder_and_driftcloud_wave_tiers():
    assert driftcloud_wave_1().damage_type == 'plunge'
    xianyun = PartyMember(character=load_character('xianyun', level=90, ascension=6), constellation=0)
    req = ActionRequest(party=[xianyun], caster_index=0, active_index=0, action=cast_skill())

    # 第 1 段步天梯 -> 1 段闲云冲击波
    res_e1 = calculate_action(req)
    req_after_e1 = apply_action_result(req, res_e1)
    assert req_after_e1.character_states[CHARACTER_ID].skill_counter == 1
    assert req_after_e1.character_states[CHARACTER_ID].skill_enemies_hit is True
    res_w1 = calculate_action(req_after_e1.model_copy(update={'action': cast_high_plunge()}))
    req_after_w1 = apply_action_result(req_after_e1, res_w1)
    assert req_after_w1.character_states[CHARACTER_ID].skill_state_active is False

    # 第 1/2/3 段步天梯 -> 3 段闲云冲击波（伤害递增）
    res_e2 = calculate_action(req_after_e1.model_copy(update={'action': cast_skill_2()}))
    req_after_e2 = apply_action_result(req_after_e1, res_e2)
    res_e3 = calculate_action(req_after_e2.model_copy(update={'action': cast_skill_3()}))
    req_after_e3 = apply_action_result(req_after_e2, res_e3)
    assert req_after_e3.character_states[CHARACTER_ID].skill_counter == 3
    res_w3 = calculate_action(req_after_e3.model_copy(update={'action': cast_low_plunge()}))
    assert res_w3.damages[0].expected > res_w1.damages[0].expected


def test_a1_a4_and_burst_adeptal_assistance_with_xiao():
    xianyun = PartyMember(character=load_character('xianyun', level=90, ascension=6), constellation=0)
    xiao = PartyMember(character=load_character('xiao', level=90, ascension=6), constellation=0)

    # 先打出 2 目标的闲云冲击波，验证风翎叠层（最多 4 层）
    req = ActionRequest(
        party=[xianyun, xiao],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
        character_inputs={CHARACTER_ID: XianyunInputs(driftcloud_hits=2)},
        health_states={
            CHARACTER_ID: HealthState(current=15000, maximum=18000),
            xiao.character.id: HealthState(current=16000, maximum=20000),
        },
    )
    req = apply_action_result(req, calculate_action(req))
    req = apply_action_result(
        req,
        calculate_action(
            req.model_copy(
                update={
                    'action': cast_high_plunge(),
                    'character_inputs': {CHARACTER_ID: XianyunInputs(driftcloud_hits=2)},
                }
            )
        ),
    )
    assert req.character_states[CHARACTER_ID].a1_stacks == 2

    # 施放暮集竹星：8 层仙力助推 + 全队即时治疗 + 周期治疗
    res_q = calculate_action(req.model_copy(update={'action': cast_burst()}))
    assert len(res_q.healings) == 2
    assert len(res_q.periodic_effects) == 1
    req = apply_action_result(req, res_q)
    assert req.character_states[CHARACTER_ID].adeptal_assist_stacks == 8

    # 魈碰撞伤害不消耗仙力助推，坠地冲击消耗 1 层并触发竹星协同与突破四固定值加伤
    res_xiao_col = calculate_action(
        req.model_copy(update={'caster_index': 1, 'active_index': 1, 'action': xiao_high_plunge(collision=1)})
    )
    assert len(res_xiao_col.followups) == 1
    assert any(u.name == '细想应是洞中仙' for u in res_xiao_col.damages[1].buff_usages)
    assert not any(u.name == '细想应是洞中仙' for u in res_xiao_col.damages[0].buff_usages)
    req_after_xiao = apply_action_result(req, res_xiao_col)
    assert req_after_xiao.character_states[CHARACTER_ID].adeptal_assist_stacks == 7


def test_constellations_c1_c2_c4_c6():
    # C2 + C4 + C6 闲云
    xianyun_c6 = PartyMember(character=load_character('xianyun', level=90, ascension=6), constellation=6)
    xiao = PartyMember(character=load_character('xiao', level=90, ascension=6), constellation=0)
    req = ActionRequest(
        party=[xianyun_c6, xiao],
        caster_index=0,
        active_index=0,
        action=cast_burst(),
        health_states={
            CHARACTER_ID: HealthState(current=10000, maximum=18000),
            xiao.character.id: HealthState(current=10000, maximum=20000),
        },
    )
    req = apply_action_result(req, calculate_action(req))
    assert req.character_states[CHARACTER_ID].c6_charges == 8

    # 施放 3 次步天梯：触发 C2 +20% 攻击力，消耗 1 次 C6 免冷却次数
    req = apply_action_result(req, calculate_action(req.model_copy(update={'action': cast_skill()})))
    assert req.character_states[CHARACTER_ID].c2_active is True
    assert req.character_states[CHARACTER_ID].c6_charges == 7
    req = apply_action_result(req, calculate_action(req.model_copy(update={'action': cast_skill_2()})))
    req = apply_action_result(req, calculate_action(req.model_copy(update={'action': cast_skill_3()})))

    # 3 段闲云冲击波：吃到 C6 +70% 暴伤，触发 C4 150% 攻击力全队治疗
    res_wave = calculate_action(req.model_copy(update={'action': cast_high_plunge()}))
    assert any(u.name == '知是留云僊' and u.values.get('crit_damage') == pytest.approx(0.70) for u in res_wave.damages[0].buff_usages)
    assert len(res_wave.healings) == 2
    assert any(h.healing.amount > 0 for h in res_wave.healings)

    # C2 增强突破四：上限 18000、倍率 400%
    req = apply_action_result(req, res_wave)
    req = expire_xianyun(req, 'a4_icd')
    res_xiao = calculate_action(
        req.model_copy(update={'caster_index': 1, 'active_index': 1, 'action': xiao_high_plunge()})
    )
    a4_usage = next(u for u in res_xiao.damages[0].buff_usages if u.name == '细想应是洞中仙')
    assert a4_usage.values['additive_base_damage'] > 0
    assert a4_usage.values['additive_base_damage'] <= 18000


def test_battle_skill_cancel_cd_reduction_c1_and_persist_hits():
    # 验证：1 命 2 次充能、鹤云幻化未释放冲击波到期减 3 秒冷却、重击紧接普攻缩短前摇
    battle = simulate_battle(
        BattleRequest(
            party=[
                PartyMember(character=load_character('xianyun'), constellation=1),
            ],
            equipment_states={'xianyun': {'energy': 70}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(action='normal'),
                        ActionCommand(action='charged_attack'),
                        ActionCommand(action='skill'),
                        Wait(frames=230),
                        ActionCommand(action='skill'),
                        ActionCommand(action='skill'),
                        ActionCommand(action='skill'),
                        ActionCommand(action='high_plunge'),
                        ActionCommand(action='burst'),
                        Wait(frames=400),
                    ]
                )
            ],
            damage_mode='expected',
            log_mode='full',
            seed=0,
        )
    )
    assert battle.completed
    # 第 1 次战技未放冲击波到期应触发状态过期与减冷却
    assert any(log.kind == 'state_expire' and log.details.get('key') == 'xianyun.skill_state' for log in battle.logs)
    # 爆发期间应有 1 次初始治疗 + 至少 2 次持续治疗
    heals = [log for log in battle.logs if log.kind == 'healing']
    assert len(heals) >= 3


def _starts(battle, actor_id, action):
    return [log.frame for log in battle.logs
            if log.kind == 'action_start' and log.actor == actor_id and log.details.get('action') == action
            and not log.details.get('background')]


def test_battle_adeptal_assistance_airborne_jump_for_party_and_xiao_frames():
    """仙力助推期间其他角色的跳跃 9 帧接高空下落（长柄武器，gcsim 通用 Jump），魈改用 XY / XYX 下落帧；
    闲云爆发治疗溢出开启的芙宁娜停不了的圆舞从溢出这一帧起每 2 秒治疗。"""
    from gi_simulator import Swap
    from gi_simulator.catalog.characters import FURINA, HUTAO, XIAO
    battle = simulate_battle(
        BattleRequest(
            party=[
                PartyMember(character=load_character('xianyun'), constellation=0),
                PartyMember(character=load_character('hutao'), constellation=0),
                PartyMember(character=load_character('xiao'), constellation=0),
                PartyMember(character=load_character('furina'), constellation=0),
            ],
            equipment_states={'xianyun': {'energy': 70}, 'xiao': {'energy': 70}},
            rotations=[Rotation(steps=[
                ActionCommand(action='burst'),
                Swap(actor='hutao'),
                ActionCommand(action='jump'),
                ActionCommand(action='high_plunge'),
                Swap(actor='xiao'),
                ActionCommand(action='jump'),
                ActionCommand(action='high_plunge'),
                ActionCommand(action='burst'),
                ActionCommand(action='jump'),
                ActionCommand(action='high_plunge'),
                Wait(frames=60),
            ])],
            damage_mode='expected',
            log_mode='full',
            seed=0,
        )
    )
    assert battle.completed
    for actor in (HUTAO.character_id, XIAO.character_id):
        jumps, plunges = _starts(battle, actor, 'jump'), _starts(battle, actor, 'high_plunge')
        assert [p - j for j, p in zip(jumps, plunges)] == [9] * len(jumps)
    xiao_plunges = _starts(battle, XIAO.character_id, 'high_plunge')
    xiao_hits = [log.frame for log in battle.logs if log.kind == 'damage' and log.actor == XIAO.character_id
                 and log.details.get('action') == 'high_plunge']
    # 只有仙力助推为 XY（46 帧命中），同时处于靖妖傩舞为 XYX（47 帧命中）。
    assert [h - s for s, h in zip(xiao_plunges, xiao_hits)] == [46, 47]
    burst_heal = min(log.frame for log in battle.logs if log.kind == 'healing' and log.actor == CHARACTER_ID)
    waltz = [log.frame for log in battle.logs if log.kind == 'healing' and log.actor == FURINA.character_id]
    assert waltz and waltz[0] == burst_heal + 120


def test_heal_tick_is_not_a_burst_cast():
    # Only actions that cast the Burst may start with "burst" (equipment such as Noblesse Oblige keys off it).
    from gi_simulator import ActionRequest, PartyMember, load_character
    from gi_simulator.equipment.common import cast_kind
    from gi_simulator.skills.xianyun import cast_burst, cast_heal_tick
    party = [PartyMember(character=load_character('xianyun'))]
    assert cast_kind(ActionRequest(party=party, action=cast_burst())) == 'burst'
    assert cast_kind(ActionRequest(party=party, action=cast_heal_tick())) is None
