"""林尼机制与按帧战斗验收测试。"""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HealthState,
    HitContext,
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
from gi_simulator.skills.lyney import (
    CHARACTER_ID,
    DEFINITION,
    cast_burst,
    cast_charged_attack,
    cast_skill,
    pyrotechnic_strike,
    skill_hit,
)


def _lyney(cons: int = 0, ascension: int = 6) -> PartyMember:
    return PartyMember(character=load_character('lyney', level=90, ascension=ascension), constellation=cons)


def test_registration_and_upstream_data():
    registration = character_registration('lyney')
    resolve(registration.validate_data)(None)


def test_talent_upgrades_c3_normal_c5_burst():
    base = _lyney(0)
    c3 = _lyney(3)
    c5 = _lyney(5)

    r0 = calculate_action(ActionRequest(party=[base], caster_index=0, active_index=0, action=cast_charged_attack(hold=2)))
    r3 = calculate_action(ActionRequest(party=[c3], caster_index=0, active_index=0, action=cast_charged_attack(hold=2)))
    assert r3.damages[0].expected > r0.damages[0].expected

    e0 = calculate_action(ActionRequest(party=[base], caster_index=0, active_index=0, action=cast_skill()))
    e3 = calculate_action(ActionRequest(party=[c3], caster_index=0, active_index=0, action=cast_skill()))
    assert e3.damages[0].expected == pytest.approx(e0.damages[0].expected)

    q0 = calculate_action(ActionRequest(party=[base], caster_index=0, active_index=0, action=cast_burst()))
    q5 = calculate_action(ActionRequest(party=[c5], caster_index=0, active_index=0, action=cast_burst()))
    assert q5.damages[0].expected > q0.damages[0].expected


def test_prop_arrow_hp_drain_threshold_and_stacking():
    lyney = _lyney(0)
    # 满血发射隐具魔术箭：消耗 20% 生命值上限，获得 1 层隐具余数，召唤 1 顶 hp_drained=True 的帽子
    req = ActionRequest(
        party=[lyney],
        caster_index=0,
        active_index=0,
        action=cast_charged_attack(hold=2),
        health_states={CHARACTER_ID: HealthState(current=10000, maximum=10000)},
    )
    res = calculate_action(req)
    req2 = apply_action_result(req, res)
    assert req2.health_states[CHARACTER_ID].current / req2.health_states[CHARACTER_ID].maximum == pytest.approx(0.8)
    st = req2.character_states[CHARACTER_ID]
    assert st.prop_surplus_stacks == 1
    assert len(st.hats) == 1
    assert st.hats[0].hp_drained is True

    # 低于或等于 60% 时不消耗生命值，也不获得隐具余数，帽子 hp_drained=False
    req_low = ActionRequest(
        party=[lyney],
        caster_index=0,
        active_index=0,
        action=cast_charged_attack(hold=2),
        health_states={CHARACTER_ID: HealthState(current=6000, maximum=10000)},
    )
    res_low = calculate_action(req_low)
    req_low2 = apply_action_result(req_low, res_low)
    assert req_low2.health_states[CHARACTER_ID].current / req_low2.health_states[CHARACTER_ID].maximum == pytest.approx(0.6)
    st_low = req_low2.character_states[CHARACTER_ID]
    assert st_low.prop_surplus_stacks == 0
    assert len(st_low.hats) == 1
    assert st_low.hats[0].hp_drained is False


def test_a1_a4_and_c4_effects():
    bennett = PartyMember(character=load_character('bennett', level=90, ascension=6), constellation=0)
    xiangling = PartyMember(character=load_character('xiangling', level=90, ascension=6), constellation=0)
    lyney_c4 = _lyney(4)

    # A4：1 火 60%，2 火 80%，3 火 100%
    no_aura = calculate_action(ActionRequest(party=[lyney_c4], caster_index=0, active_index=0,
                                             action=cast_charged_attack(hold=1), hit_contexts=[HitContext(enemy_auras=set())]))
    pyro_1 = calculate_action(ActionRequest(party=[lyney_c4], caster_index=0, active_index=0,
                                            action=cast_charged_attack(hold=1), hit_contexts=[HitContext(enemy_auras={'pyro'})]))
    pyro_2 = calculate_action(ActionRequest(party=[lyney_c4, bennett], caster_index=0, active_index=0,
                                            action=cast_charged_attack(hold=1), hit_contexts=[HitContext(enemy_auras={'pyro'})]))
    pyro_3 = calculate_action(ActionRequest(party=[lyney_c4, bennett, xiangling], caster_index=0, active_index=0,
                                            action=cast_charged_attack(hold=1), hit_contexts=[HitContext(enemy_auras={'pyro'})]))
    assert pyro_1.damages[0].expected > no_aura.damages[0].expected
    assert pyro_2.damages[0].expected > pyro_1.damages[0].expected
    assert pyro_3.damages[0].expected > pyro_2.damages[0].expected

    # C4：火元素重击命中施加 -20% 火抗（6 秒）
    assert any(eff.effect_id == 'lyney.c4' and eff.duration == 6.0 for eff in pyro_1.applied_effects)

    # A1：hp_drained 帽子礼花术弹倍率 +80% 且命中回 3 能量
    plain_hat = calculate_action(ActionRequest(
        party=[lyney_c4], caster_index=0, active_index=0,
        action=DEFINITION.action('pyrotechnic_strike', 10, 'final'),
    ))
    a1_hat = calculate_action(ActionRequest(
        party=[lyney_c4], caster_index=0, active_index=0,
        action=DEFINITION.action('pyrotechnic_strike_a1', 10, 'final'),
    ))
    assert a1_hat.damages[0].expected > plain_hat.damages[0].expected
    assert any(ev.amount == pytest.approx(3.0) for ev in a1_hat.energy_events)
    assert not any(ev.amount == pytest.approx(3.0) for ev in plain_hat.energy_events)


def test_skill_consumes_stacks_heals_and_explodes_hats():
    lyney = _lyney(0)
    req = ActionRequest(
        party=[lyney],
        caster_index=0,
        active_index=0,
        action=cast_charged_attack(hold=2),
        health_states={CHARACTER_ID: HealthState(current=10000, maximum=10000)},
    )
    req = apply_action_result(req, calculate_action(req))
    res_e = calculate_action(req.model_copy(update={'action': cast_skill()}))
    assert res_e.damages[0].expected > skill_hit(level=10, level_mode='final', stacks=0).multiplier
    assert len(res_e.healings) == 1
    assert len(res_e.followups) == 1
    assert '惊险演出' in res_e.followups[0].skill.name


def test_battle_c1_c2_c6_burst_and_furina_coupling():
    # 1. C6 隐具魔术箭额外发射礼花术弹·重奏，C1 召唤 2 顶帽子，爆发期间按 E 提前引爆
    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('bennett'), constellation=5),
            PartyMember(character=load_character('lyney'), constellation=6),
        ],
        equipment_states={'bennett': {'energy': 60}, 'lyney': {'energy': 60}},
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Swap(actor='lyney'),
            Wait(frames=120),  # 触发 2 命叠层
            ActionCommand(action='charged_attack'),
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),  # 怪笑帽帽猫期间按 E 提前引爆（不进冷却）
            ActionCommand(action='skill'),  # 普通 E 引爆两顶帽子
            Wait(frames=60),
        ])],
        damage_mode='expected',
        log_mode='full',
        seed=1,
    ))
    assert battle.completed
    lyney_dmg = battle.damage_by_skill
    assert '礼花术弹·重奏' in lyney_dmg
    assert '迫牌易位式 · 灵息之刺伤害' in lyney_dmg
    assert '大魔术·灵迹巡游 · 引爆礼花伤害' in lyney_dmg
    assert '眩惑光戏法 · 技能伤害' in lyney_dmg
    # 爆发期间第 101 帧按 E 提前解除，第 112 帧的巡游伤害不应发生
    assert '大魔术·灵迹巡游 · 技能伤害' not in lyney_dmg

    # 2. 芙宁娜血量联动：林尼隐具魔术箭扣血触发芙宁娜气氛值变化
    furina_battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('furina'), constellation=0),
            PartyMember(character=load_character('lyney'), constellation=0),
        ],
        equipment_states={'furina': {'energy': 60}, 'lyney': {'energy': 60}},
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Swap(actor='lyney'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='skill'),
            Wait(frames=60),
        ])],
        damage_mode='expected',
        log_mode='full',
        seed=1,
    ))
    assert furina_battle.completed
    furina_state = furina_battle.final_state['characters']['10000089']
    assert furina_state['fanfare'] > 0


def test_hooks_ignore_raw_skill_actions():
    """原始 ``Skill`` 动作没有 ``key``，林尼的命中钩子（突破一）不应报错。"""
    from gi_simulator.models.skill import Skill
    raw = Skill(name='外部伤害', multiplier=100, element='pyro', damage_type='charged')
    result = calculate_action(ActionRequest(action=raw, party=[_lyney(cons=6)]))
    assert result.damages


def test_battle_a4_reads_the_pyro_left_by_earlier_hits():
    from gi_simulator.skills.lyney.definition import A4_NAME
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('lyney'))], log_mode='full',
        rotations=[Rotation(steps=[ActionCommand(action='charged_attack'), ActionCommand(action='charged_attack'),
                                   Wait(frames=60)])]))
    assert out.completed, out.error
    boosted = [any(u['name'] == A4_NAME for u in e.details['buff_usages'])
               for e in out.logs if e.kind == 'damage' and e.actor == CHARACTER_ID]
    # 首段命中时敌人没有火附着，反应前判断不生效；之后敌人一直带火。
    assert not boosted[0] and boosted[-1]
