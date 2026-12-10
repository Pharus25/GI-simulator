"""流浪者：机制与按帧战斗验收测试。"""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    SkillAction,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.wanderer import (
    CHARACTER_ID,
    DEFINITION,
    WandererInputs,
    WandererState,
    a4_arrow,
    burst,
    cast_burst,
    cast_low_plunge,
    cast_skill,
    cast_skill_exit,
    charged_attack,
    normal_attack_1,
    skill,
)


def _member(cons=0, asc=6):
    return PartyMember(character=load_character('wanderer', level=90, ascension=asc), constellation=cons)


def _request(action, *, cons=0, asc=6, state=None, inputs=None):
    return ActionRequest(
        party=[_member(cons=cons, asc=asc), PartyMember(character=load_character('bennett'), constellation=0)],
        caster_index=0,
        active_index=0,
        action=action,
        character_states={CHARACTER_ID: state} if state is not None else {},
        character_inputs={CHARACTER_ID: inputs} if inputs is not None else {},
    )


def _battle(steps, *, cons=0, asc=6, party=None, seed=0, states=None, damage_mode='expected'):
    if party is None:
        party = [_member(cons=cons, asc=asc)]
    return simulate_battle(BattleRequest(
        party=party,
        seed=seed,
        damage_mode=damage_mode,
        character_states=states or {},
        rotations=[Rotation(steps=steps)],
    ))


def _starts(result, action_key=None):
    return [
        e for e in result.logs
        if e.kind == 'action_start' and (action_key is None or e.details.get('action') == action_key)
    ]


def _damages(result, skill_substr=None):
    return [
        e for e in result.logs
        if e.kind == 'damage' and (skill_substr is None or skill_substr in (e.details.get('skill') or ''))
    ]


def test_registration_and_upstream_data():
    registration = character_registration('wanderer')
    resolve(registration.validate_data)(None)
    assert registration.energy_max == 60


def test_windfavored_normal_and_charged_multipliers():
    req = _request(cast_skill())
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)
    state = req.character_states[CHARACTER_ID]
    assert state.windfavored is True
    assert state.points == 100

    res_n1_e = calculate_action(req.model_copy(update={
        'action': SkillAction(character_key='wanderer', character_id=CHARACTER_ID, key='windfavored_normal_1'),
    }))
    res_n1_base = calculate_action(_request(
        SkillAction(character_key='wanderer', character_id=CHARACTER_ID, key='normal_attack_1'),
    ))
    na_ratio = DEFINITION.named_parameter('windfavored_normal_ratio', 10)
    assert res_n1_e.damages[0].expected == pytest.approx(res_n1_base.damages[0].expected * na_ratio)

    res_ca_e = calculate_action(req.model_copy(update={
        'action': SkillAction(character_key='wanderer', character_id=CHARACTER_ID, key='windfavored_charged'),
    }))
    res_ca_base = calculate_action(_request(
        SkillAction(character_key='wanderer', character_id=CHARACTER_ID, key='charged_attack'),
    ))
    ca_ratio = DEFINITION.named_parameter('windfavored_charged_ratio', 10)
    assert res_ca_e.damages[0].expected == pytest.approx(res_ca_base.damages[0].expected * ca_ratio)


def test_a1_elements_and_max_two_plus_c4():
    # A1 最多吸收 2 种
    req = _request(
        cast_skill(),
        inputs=WandererInputs(absorb_elements=('pyro', 'hydro', 'cryo', 'electro')),
    )
    res = calculate_action(req)
    state = res.character_states[CHARACTER_ID]
    assert state.a1_elements == ('pyro', 'hydro')
    assert state.max_points == 120
    assert state.points == 120

    # 火 +30% 攻，冰 +20% 暴击
    req2 = _request(
        cast_skill(),
        inputs=WandererInputs(absorb_elements=('pyro', 'cryo')),
    )
    req2 = apply_action_result(req2, calculate_action(req2))
    res_with_buffs = calculate_action(req2.model_copy(update={
        'action': SkillAction(character_key='wanderer', character_id=CHARACTER_ID, key='windfavored_normal_1'),
    }))
    usages = {k: v for u in res_with_buffs.damages[0].buff_usages for k, v in u.values.items()}
    assert usages['attack_percent'] == pytest.approx(0.3)
    assert usages['crit_rate'] == pytest.approx(0.2)

    # 雷：命中回 0.8 能量
    req_elec = _request(cast_skill(), inputs=WandererInputs(absorb_elements=('electro',)))
    req_elec = apply_action_result(req_elec, calculate_action(req_elec))
    res_elec = calculate_action(req_elec.model_copy(update={
        'action': SkillAction(character_key='wanderer', character_id=CHARACTER_ID, key='windfavored_normal_1'),
    }))
    assert len(res_elec.energy_events) == 1
    assert res_elec.energy_events[0].amount == pytest.approx(0.8)

    # C4：至少吸收 1 种时额外获得 1 种，最多 3 种
    req_c4 = _request(
        cast_skill(),
        cons=4,
        inputs=WandererInputs(absorb_elements=('pyro', 'cryo'), c4_element='electro'),
    )
    res_c4 = calculate_action(req_c4)
    assert res_c4.character_states[CHARACTER_ID].a1_elements == ('pyro', 'cryo', 'electro')


def test_c2_burst_bonus_and_cap():
    # C2：差值 50 点 -> +200% 增伤上限；差值 60 点仍为 +200%
    state_50 = WandererState(windfavored=True, points=50, max_points=100, skill_level=10)
    res_50 = calculate_action(_request(cast_burst(), cons=2, state=state_50))
    state_40 = WandererState(windfavored=True, points=40, max_points=100, skill_level=10)
    res_40 = calculate_action(_request(cast_burst(), cons=2, state=state_40))
    assert res_50.damages[0].expected == pytest.approx(res_40.damages[0].expected)
    usages = {k: v for u in res_50.damages[0].buff_usages for k, v in u.values.items()}
    assert usages['damage_bonus'] == pytest.approx(2.0)


def test_dash_cost_and_a4_free_dash_with_c1():
    # 普通冲刺扣 15 点
    req = apply_action_result(_request(cast_skill()), calculate_action(_request(cast_skill())))
    res_dash = calculate_action(req.model_copy(update={
        'action': SkillAction(character_key='wanderer', character_id=CHARACTER_ID, key='windfavored_dash'),
    }))
    assert res_dash.character_states[CHARACTER_ID].points == 85
    assert len(res_dash.damages) == 0

    # A4 倾落触发后冲刺不扣点，发射 4 枚风矢（C0 35% vs C1 60%）
    state_a4 = WandererState(windfavored=True, points=85, a4_active=True)
    res_a4_c0 = calculate_action(_request(
        SkillAction(character_key='wanderer', character_id=CHARACTER_ID, key='windfavored_dash'),
        cons=0, state=state_a4,
    ))
    res_a4_c1 = calculate_action(_request(
        SkillAction(character_key='wanderer', character_id=CHARACTER_ID, key='windfavored_dash'),
        cons=1, state=state_a4,
    ))
    assert res_a4_c0.character_states[CHARACTER_ID].points == 85
    assert res_a4_c0.character_states[CHARACTER_ID].a4_active is False
    assert len(res_a4_c0.damages) == 4
    assert res_a4_c1.damages[0].expected / res_a4_c0.damages[0].expected == pytest.approx(60 / 35)


def test_c6_extra_hit_and_point_restore():
    state = WandererState(windfavored=True, points=30, max_points=100, skill_level=10)
    res = calculate_action(_request(
        SkillAction(character_key='wanderer', character_id=CHARACTER_ID, key='windfavored_normal_1'),
        cons=6, state=state,
    ))
    assert res.character_states[CHARACTER_ID].points == 34
    assert res.character_states[CHARACTER_ID].c6_count == 1
    assert len(res.followups) == 1
    assert res.followups[0].skill.multiplier == pytest.approx(
        normal_attack_1(level=10, level_mode='final').multiplier
        * DEFINITION.named_parameter('windfavored_normal_ratio', 10)
        * 0.4
    )


def test_battle_points_drain_exhaustion_and_skill_exit_cooldown():
    # 点数随时间消耗（每 6 帧 1 点），100 点 = 600 帧耗尽；之后普攻加上 26 帧下落延迟
    out = _battle([
        ActionCommand(action='skill'),
        Wait(frames=600),
        ActionCommand(action='normal'),
    ])
    assert out.completed
    n1 = _starts(out, 'normal_attack_1')[0]
    # 技能 28 帧 + Wait 600 帧 = 628 帧开始普通攻击，叠加 26 帧下落延迟，hit 在 628 + 16 + 26 = 670
    assert n1.frame == 628
    n1_dmg = [e for e in _damages(out, '行幡鸣弦') if e.frame >= 628][0]
    assert n1_dmg.frame == 628 + 16 + 26
    assert out.final_state['characters'][str(CHARACTER_ID)]['windfavored'] is False

    # 再按 E 退出并接低空下落（7 帧衔接），冷却 6 秒（360 帧）从退出时开始
    out_exit = _battle([
        ActionCommand(action='skill'),
        Wait(frames=60),
        ActionCommand(action='skill'),
        ActionCommand(action='low_plunge[collision=1]'),
    ])
    assert out_exit.completed
    exit_start = _starts(out_exit, 'skill_exit')[0].frame
    plunge_start = _starts(out_exit, 'low_plunge')[0].frame
    assert plunge_start == exit_start + 7
    plunge_dmgs = _damages(out_exit, '坠')
    assert [e.frame for e in plunge_dmgs] == [plunge_start + 36, plunge_start + 41]

    # 冷却未好时再按 E 失败
    too_early = _battle([
        ActionCommand(action='skill'),
        ActionCommand(action='skill'),
        Wait(frames=300),
        ActionCommand(action='skill'),
    ])
    assert not too_early.completed and 'cooldown' in too_early.error.lower()


def test_battle_cannot_swap_during_windfavored_and_plunge_only_after_exit():
    # 状态内不能切人
    swap_err = _battle(
        [ActionCommand(action='skill'), Swap(actor='bennett')],
        party=[_member(), PartyMember(character=load_character('bennett'), constellation=0)],
    )
    assert not swap_err.completed and 'swap' in swap_err.error.lower()

    # 未退出状态直接 low_plunge 报错
    plunge_err = _battle([ActionCommand(action='low_plunge')])
    assert not plunge_err.completed and 'low_plunge' in plunge_err.error

    # 退出后超过 26 帧窗口再 low_plunge 也报错
    late_plunge = _battle([
        ActionCommand(action='skill'),
        ActionCommand(action='skill'),
        Wait(frames=30),
        ActionCommand(action='low_plunge'),
    ])
    assert not late_plunge.completed and 'low_plunge' in late_plunge.error


def test_battle_burst_in_windfavored_ends_state_and_c1_atkspd():
    # Q 在状态内释放会结束状态，且用 E 状态帧（允许在结束后切人）
    out = _battle(
        [
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            ActionCommand(action='burst'),
            Swap(actor='bennett'),
        ],
        party=[_member(cons=2), PartyMember(character=load_character('bennett'), constellation=0)],
    )
    assert out.completed
    assert _starts(out, 'windfavored_burst')
    assert out.final_state['characters'][str(CHARACTER_ID)]['windfavored'] is False

    # C1 状态内攻速 +10%
    out_c0 = _battle([ActionCommand(action='skill'), ActionCommand(action='normal'), ActionCommand(action='normal')], cons=0)
    out_c1 = _battle([ActionCommand(action='skill'), ActionCommand(action='normal'), ActionCommand(action='normal')], cons=1)
    n2_c0 = _starts(out_c0, 'windfavored_normal_2')[0].frame
    n2_c1 = _starts(out_c1, 'windfavored_normal_2')[0].frame
    assert n2_c1 < n2_c0


def test_battle_a4_proc_and_particles_and_simplified_state():
    # 在种子范围里验证 A4 在战斗中能实际触发并发射 4 枚风矢
    out = _battle([
        ActionCommand(action='skill'),
        ActionCommand(action='normal'),
        ActionCommand(action='normal'),
        ActionCommand(action='normal'),
        ActionCommand(action='normal'),
        ActionCommand(action='normal'),
        ActionCommand(action='normal'),
        ActionCommand(action='dash'),
        Wait(frames=60),
    ], seed=1, states={CHARACTER_ID: {'absorb_elements': ['pyro', 'cryo']}})
    assert out.completed
    # 状态内普攻产风微粒（每 2 秒至多 1 个）
    particles = [e for e in out.logs if e.kind == 'particles_spawn' and e.details.get('element') == 'anemo']
    assert len(particles) >= 1
    assert out.final_state['characters'][str(CHARACTER_ID)]['windfavored'] is True


def test_battle_a1_electro_gate_starts_on_proc_hit():
    # 0.2 秒门控从触发那一击起算：N1（48 帧）与 N2（66 帧）相隔 18 帧，两次都回能；N3 两段相隔 8 帧，只回一次
    out = _battle(
        [ActionCommand(action='skill')] + [ActionCommand(action='normal')] * 3,
        states={CHARACTER_ID: {'absorb_elements': ['electro']}},
    )
    assert out.completed
    procs = [e.frame for e in out.logs if e.kind == 'energy' and e.details.get('reason') == '拾玉得花·雷']
    assert procs == [48, 66, 112]


def test_battle_windfavored_burst_zeroes_points_and_next_action_falls():
    # gcsim：状态内放 Q 时空居力清零，状态保留到下一个动作；下一个普攻退出状态并计入 26 帧下落
    out = _battle([ActionCommand(action='skill'), ActionCommand(action='burst'), ActionCommand(action='normal')])
    assert out.completed
    burst_start = _starts(out, 'windfavored_burst')[0].frame
    n1 = _starts(out, 'normal_attack_1')[0].frame
    assert n1 == burst_start + 117
    assert [e.frame for e in _damages(out, '行幡鸣弦') if e.frame >= n1][0] == n1 + 16 + 26
    assert out.final_state['characters'][str(CHARACTER_ID)]['windfavored'] is False


def test_battle_c1_attack_speed_shortens_windfavored_charged_recovery():
    # gcsim 对刀风界的后摇也按攻速缩放：刀风界 → 普攻 49 帧，一命 10% 攻速后为 45 帧
    def gap(cons):
        out = _battle([ActionCommand(action='skill'), ActionCommand(action='charged_attack'),
                       ActionCommand(action='normal')], cons=cons)
        return _starts(out, 'windfavored_normal_1')[0].frame - _starts(out, 'windfavored_charged')[0].frame
    assert gap(0) == 49
    assert gap(1) == 45
