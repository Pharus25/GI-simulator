"""宵宫：单步显式规则、固定夹具校验与按帧战斗机制验收测试。"""
import pathlib
import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    HitContext,
    PartyMember,
    Rotation,
    SimulationRequest,
    Skill,
    Swap,
    TraceCollector,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    make_followup_request,
    simulate_battle,
)
from gi_simulator.engine.member_stats import member_panel, resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.yoimiya import (
    CHARACTER_ID,
    DEFINITION,
    YoimiyaHitInputs,
    YoimiyaInputs,
    YoimiyaState,
    aimed_shot,
    aurous_blaze,
    burst,
    c6_kindling_arrow,
    cast_aimed_shot,
    cast_aurous_blaze,
    cast_burst,
    cast_charged_attack,
    cast_high_plunge,
    cast_low_plunge,
    cast_normal_attack,
    cast_plunge_collision,
    cast_skill,
    charged_attack,
    expire,
    high_plunge,
    kindling_arrow,
    low_plunge,
    normal_attack,
    plunge_attack,
)

FIXTURES = pathlib.Path(__file__).parent / 'fixtures' / 'yoimiya'


def _member(constellation=0, ascension=6, level=None, buffs=None):
    lvl = level if level is not None else {6: 90, 4: 70, 1: 40, 0: 20}[ascension]
    return PartyMember(
        character=load_character('yoimiya', level=lvl, ascension=ascension),
        constellation=constellation,
        buffs=buffs or [],
    )


def _request(action, *, constellation=0, ascension=6, state=None, party=None, caster_index=0, active_index=0,
             hit_contexts=None, character_inputs=None):
    return ActionRequest(
        party=party or [_member(constellation=constellation, ascension=ascension)],
        caster_index=caster_index,
        active_index=active_index,
        action=action,
        character_states={CHARACTER_ID: state} if state is not None else {},
        character_inputs=character_inputs or {},
        hit_contexts=hit_contexts,
    )


def test_registration_and_upstream_data():
    reg = character_registration('yoimiya')
    assert reg.key == 'yoimiya'
    assert reg.energy_max == 60
    assert reg.constellation_id == 4901
    validate = resolve(reg.validate_data)
    validate(None)
    validate(FIXTURES)


def test_action_builders_and_talent_upgrades():
    assert len(normal_attack(1, level=10)) == 2
    assert len(normal_attack(2, level=10)) == 1
    assert len(normal_attack(3, level=10)) == 1
    assert len(normal_attack(4, level=10)) == 2
    assert len(normal_attack(5, level=10)) == 1
    assert aimed_shot(level=10).element == Element.NONE
    assert aimed_shot(level=10).damage_type == 'charged'
    assert charged_attack(level=10).element == Element.PYRO
    assert kindling_arrow(level=10).element == Element.PYRO
    assert kindling_arrow(level=10).damage_type == 'charged'
    assert plunge_attack('high', level=10).damage_type == 'plunge'
    assert burst(level=10).element == Element.PYRO
    assert burst(level=10).damage_type == 'burst'
    assert aurous_blaze(level=10).element == Element.PYRO
    assert aurous_blaze(level=10).damage_type == 'burst'
    assert c6_kindling_arrow(1, level=10).multiplier == pytest.approx(normal_attack(1, level=10)[0].multiplier * 1.2)
    assert c6_kindling_arrow(5, level=10).multiplier == pytest.approx(normal_attack(5, level=10)[0].multiplier * 0.6)

    with pytest.raises(ValueError):
        normal_attack(6, level=10)
    with pytest.raises(ValueError):
        plunge_attack('mid', level=10)
    with pytest.raises(ValueError):
        c6_kindling_arrow(0, level=10)
    with pytest.raises(ValueError):
        calculate_action(_request(DEFINITION.action('unknown_action', 10)))
    with pytest.raises(ValueError):
        calculate_action(_request(cast_charged_attack(hold=5)))
    with pytest.raises(ValueError):
        calculate_action(_request(cast_normal_attack(1, travel=-1)))

    # C3 提升战技等级，C5 提升爆发等级
    assert DEFINITION.talent_level('combat2', 10, 3, 'base') == 13
    assert DEFINITION.talent_level('combat3', 10, 3, 'base') == 10
    assert DEFINITION.talent_level('combat3', 10, 5, 'base') == 13
    assert DEFINITION.talent_level('combat2', 13, 3, 'base') == 15
    assert DEFINITION.talent_level('combat2', 10, 3, 'final') == 10


def test_skill_infusion_blazing_multiplier_and_kindling_suppression():
    pyro_cup = [Buff(name='火杯测试', elemental_damage_bonus={Element.PYRO: 46.6})]
    yoi = _member(buffs=pyro_cup)

    # 未开战技：普攻为物理伤害（不吃火杯），且二段蓄力 hold=4 产生 1 + 3 枚焰硝矢
    req_phys = _request(cast_normal_attack(5), party=[yoi])
    res_phys = calculate_action(req_phys)
    assert res_phys.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0)
    assert res_phys.character_states[CHARACTER_ID].a1_stacks == 0

    res_aim4 = calculate_action(_request(cast_charged_attack(hold=4), party=[yoi]))
    assert len(res_aim4.damages) == 4
    assert all(d.breakdown.damage_bonus_multiplier == pytest.approx(1.466) for d in res_aim4.damages)
    res_aim0 = calculate_action(_request(cast_charged_attack(hold=0), party=[yoi]))
    assert res_aim0.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0)

    # 施放战技进入庭火焰硝
    req_e = _request(cast_skill(), party=[yoi])
    res_e = calculate_action(req_e)
    assert res_e.damages == []
    assert res_e.character_states[CHARACTER_ID].skill_active is True

    # 庭火焰硝期间：普攻转为火元素（吃火杯）并乘以 combat2.param4（炽焰箭伤害倍率）
    req_n5 = apply_action_result(req_e, res_e).model_copy(update={'action': cast_normal_attack(5)})
    res_n5 = calculate_action(req_n5)
    assert res_n5.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.466)
    blazing_ratio = DEFINITION.named_parameter('blazing_arrow_ratio', 10)
    expected_n5 = calculate_damage(SimulationRequest(
        character=yoi.character,
        buffs=pyro_cup,
        skill=normal_attack(5, level=10)[0].model_copy(update={
            'source': None,
            'element': Element.PYRO,
            'multiplier': normal_attack(5, level=10)[0].multiplier * blazing_ratio,
        }),
    ))
    assert res_n5.damages[0].expected == pytest.approx(expected_n5.expected)

    # 庭火焰硝期间：二段蓄力无法产生焰硝矢（hold=4 仅打出满蓄力火箭 1 段）
    req_aim_in_e = apply_action_result(req_e, res_e).model_copy(update={'action': cast_charged_attack(hold=4)})
    res_aim_in_e = calculate_action(req_aim_in_e)
    assert len(res_aim_in_e.damages) == 1
    assert res_aim_in_e.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.466)

    # 战技到期后恢复物理普攻
    req_expired = expire(apply_action_result(req_e, res_e), 'skill').model_copy(update={'action': cast_normal_attack(5)})
    assert calculate_action(req_expired).damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0)


def test_a1_stacking_cap_and_a4_teammate_atk_buff():
    yoi = _member()
    teammate = PartyMember(character=load_character('zhongli', level=90, ascension=6))
    party = [yoi, teammate]

    # 突破 0 不叠加袖火百景图，也不触发炎昼风物诗
    res_a0 = calculate_action(_request(
        cast_normal_attack(1), ascension=0, state=YoimiyaState(skill_active=True),
    ))
    assert res_a0.character_states[CHARACTER_ID].a1_stacks == 0

    # 未命中不叠层
    res_miss = calculate_action(_request(
        cast_normal_attack(2), party=party, state=YoimiyaState(skill_active=True),
        hit_contexts=[HitContext(hit=False)],
    ))
    assert res_miss.character_states[CHARACTER_ID].a1_stacks == 0

    # 庭火焰硝期间一段 2 击命中叠 2 层（每层 +2% 火伤）；连续叠满至 10 层封顶
    req = _request(cast_normal_attack(1), party=party, state=YoimiyaState(skill_active=True))
    res = calculate_action(req)
    assert res.character_states[CHARACTER_ID].a1_stacks == 2
    req = apply_action_result(req, res)
    assert member_panel(req, 0)['pyro_damage_bonus'] == pytest.approx(0.04)

    req_cap = _request(cast_normal_attack(1), party=party, state=YoimiyaState(skill_active=True, a1_stacks=9))
    res_cap = calculate_action(req_cap)
    assert res_cap.character_states[CHARACTER_ID].a1_stacks == 10
    assert member_panel(apply_action_result(req_cap, res_cap), 0)['pyro_damage_bonus'] == pytest.approx(0.20)

    # 突破四：施放爆发时按当前袖火百景图层数为其余队友提供 10% + 1%*层 攻击力（不含宵宫自己）
    base_yoi_atk = resolve_member_stats(req_cap, 0)['attack']
    base_zl_atk = resolve_member_stats(req_cap, 1)['attack']
    req_q = apply_action_result(req_cap, res_cap).model_copy(update={'action': cast_burst()})
    res_q = calculate_action(req_q)
    a4_effects = [e for e in res_q.applied_effects if e.effect_id == 'yoimiya.a4']
    assert len(a4_effects) == 1
    assert a4_effects[0].target_index == 1
    assert a4_effects[0].duration == pytest.approx(15.0)
    assert a4_effects[0].buff.attack_percent == pytest.approx(0.20)
    after_q = apply_action_result(req_q, res_q)
    assert resolve_member_stats(after_q, 0)['attack'] == pytest.approx(base_yoi_atk)
    assert resolve_member_stats(after_q, 1)['attack'] > base_zl_atk

    # 袖火百景图到期清零
    req_a1_exp = expire(after_q, 'a1')
    assert req_a1_exp.character_states[CHARACTER_ID].a1_stacks == 0
    assert member_panel(req_a1_exp, 0)['pyro_damage_bonus'] == pytest.approx(0.0)


def test_burst_aurous_blaze_c1_c2_c4_and_c6_explicit():
    yoi_c6 = _member(constellation=6)
    teammate = PartyMember(character=load_character('xingqiu', level=90, ascension=6))
    party = [yoi_c6, teammate]

    # 爆发未命中不施加琉金火光
    res_q_miss = calculate_action(_request(cast_burst(), party=party, hit_contexts=[HitContext(hit=False)]))
    assert res_q_miss.character_states[CHARACTER_ID].aurous_blaze_active is False

    # 一命：爆发命中施加 14 秒琉金火光；二命：火伤暴击给宵宫 6 秒 +25% 火伤
    req_q = _request(cast_burst(), party=party, hit_contexts=[HitContext(hit=True, critical=True)])
    res_q = calculate_action(req_q)
    st_q = res_q.character_states[CHARACTER_ID]
    assert st_q.aurous_blaze_active is True
    ab_event = next(e for e in res_q.state_events if e.key == 'yoimiya.aurous_blaze')
    assert ab_event.duration == pytest.approx(14.0)
    c2_eff = next(e for e in res_q.applied_effects if e.effect_id == 'yoimiya.c2')
    assert c2_eff.duration == pytest.approx(6.0)
    assert c2_eff.buff.elemental_damage_bonus[Element.PYRO] == pytest.approx(0.25)

    # 宵宫自身攻击不触发琉金火光爆炸
    req_self = apply_action_result(req_q, res_q).model_copy(update={'action': cast_normal_attack(2)})
    res_self = calculate_action(req_self)
    assert [f for f in res_self.followups if f.skill.source and f.skill.source.key == 'aurous_blaze'] == []

    # 队友攻击触发琉金火光爆炸，并进入 2 秒间隔、四命发出减战技冷却事件
    teammate_hit = Skill(name='队友普攻', multiplier=100, element=Element.HYDRO, damage_type='normal')
    req_xq = apply_action_result(req_q, res_q).model_copy(update={
        'caster_index': 1, 'active_index': 1, 'action': teammate_hit,
    })
    res_xq = calculate_action(req_xq)
    ab_followups = [f for f in res_xq.followups if f.skill.source and f.skill.source.key == 'aurous_blaze']
    assert len(ab_followups) == 1
    assert any(e.key == 'yoimiya.c4_cd_reduce' for e in res_xq.state_events)
    assert res_xq.character_states[CHARACTER_ID].aurous_blaze_icd_ready is False

    # 间隔内队友再次攻击不触发；间隔到期后再次触发
    req_xq2 = apply_action_result(req_xq, res_xq)
    assert calculate_action(req_xq2).followups == []
    req_xq3 = expire(req_xq2, 'aurous_blaze_icd')
    assert len(calculate_action(req_xq3).followups) == 1

    # 后台琉金火光爆炸暴击同样触发二命
    req_ab = make_followup_request(apply_action_result(req_xq, res_xq), ab_followups[0]).model_copy(update={
        'applied_effects': [],
        'hit_contexts': [HitContext(hit=True, critical=True)],
    })
    res_ab = calculate_action(req_ab)
    assert any(e.effect_id == 'yoimiya.c2' for e in res_ab.applied_effects)

    # 六命：庭火焰硝期间主动普攻发射额外炽焰箭（一段两击合计 * 60% * 炽焰箭倍率）
    req_c6 = _request(
        cast_normal_attack(1), party=party,
        state=YoimiyaState(skill_active=True),
        character_inputs={CHARACTER_ID: YoimiyaInputs(c6_extra_arrow=True)},
    )
    res_c6 = calculate_action(req_c6)
    assert len(res_c6.followups) == 1
    c6_skill = res_c6.followups[0].skill
    assert c6_skill.source.key == 'c6_kindling_1'

    # 执行六命追加炽焰箭：实际倍率含战技炽焰箭系数，且叠加袖火百景图
    req_c6_fu = make_followup_request(apply_action_result(req_c6, res_c6), res_c6.followups[0])
    res_c6_fu = calculate_action(req_c6_fu)
    c3_ratio = DEFINITION.named_parameter('blazing_arrow_ratio', 13)
    assert res_c6_fu.damages[0].breakdown.talent_multiplier == pytest.approx(c3_ratio)
    assert res_c6_fu.damages[0].breakdown.skill_multiplier == pytest.approx(
        normal_attack(1, level=10)[0].multiplier * 2 * 0.6
    )
    assert res_c6_fu.character_states[CHARACTER_ID].a1_stacks == 3  # N1 两击 + C6 一击


def test_state_and_input_round_trip_and_trace_invariance():
    st = YoimiyaState(skill_active=True, a1_stacks=7, aurous_blaze_active=True, aurous_blaze_level=13)
    assert YoimiyaState.model_validate_json(st.model_dump_json()) == st
    inp = YoimiyaInputs(c6_extra_arrow=True)
    assert YoimiyaInputs.model_validate_json(inp.model_dump_json()) == inp
    hinp = YoimiyaHitInputs(blazing_arrow=True)
    assert YoimiyaHitInputs.model_validate_json(hinp.model_dump_json()) == hinp

    req = _request(cast_normal_attack(1), constellation=2, state=YoimiyaState(skill_active=True))
    snapshot_before = req.model_dump(mode='json')
    res_plain = calculate_action(req)
    collector = TraceCollector()
    res_traced = calculate_action(req, explanation=collector)
    assert req.model_dump(mode='json') == snapshot_before
    assert [d.expected for d in res_plain.damages] == pytest.approx([d.expected for d in res_traced.damages])
    assert collector.entries


def test_battle_skill_particles_switch_cancel_aurous_blaze_c4_and_c6():
    def run_battle(cons: int, seed: int = 7):
        return simulate_battle(BattleRequest(
            party=[
                PartyMember(character=load_character('zhongli'), constellation=0),
                PartyMember(character=load_character('xingqiu'), constellation=6),
                PartyMember(character=load_character('yoimiya'), constellation=cons),
            ],
            equipment_states={'xingqiu': {'energy': 80}, 'yoimiya': {'energy': 60}},
            rotations=[Rotation(steps=[
                ActionCommand(action='skill_hold[nostele=1]'),
                Swap(actor='xingqiu'),
                ActionCommand(action='burst'),
                Swap(actor='yoimiya'),
                ActionCommand(action='skill'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                ActionCommand(action='burst'),
                Swap(actor='zhongli'),
                ActionCommand(action='normal'),
                Wait(frames=130),
                ActionCommand(action='normal'),
                Wait(frames=30),
            ])],
            damage_mode='expected', log_mode='full', seed=seed,
        ))

    r0 = run_battle(0, seed=7)
    r0_same = run_battle(0, seed=7)
    assert r0.completed and r0.total_damage == pytest.approx(r0_same.total_damage)

    # 战技期间普攻产球受 2 秒（120 帧）间隔限制
    yoi_particles = [e for e in r0.logs if e.kind == 'particles_spawn' and e.actor == CHARACTER_ID]
    assert len(yoi_particles) >= 2
    for prev, curr in zip(yoi_particles, yoi_particles[1:]):
        assert curr.frame - prev.frame >= 120

    # 切回钟离后退场解除庭火焰硝，钟离普攻间隔 130 帧触发 2 次琉金火光爆炸
    ab_hits = [e for e in r0.logs if e.kind == 'damage' and e.actor == CHARACTER_ID
               and e.details.get('action') == 'aurous_blaze']
    assert len(ab_hits) == 2
    assert ab_hits[1].frame - ab_hits[0].frame >= 120

    # 四命每次爆炸减少战技冷却 72 帧；六命发射额外炽焰箭且伤害高于 0 命
    r6 = run_battle(6, seed=7)
    assert r6.completed
    assert r6.damage_by_character[CHARACTER_ID] > r0.damage_by_character[CHARACTER_ID]
    c6_hits = [e for e in r6.logs if e.kind == 'damage' and e.actor == CHARACTER_ID
               and str(e.details.get('action', '')).startswith('c6_kindling_')]
    assert len(c6_hits) >= 1


def test_battle_aimed_kindling_arrows_and_switch_clears_skill():
    res = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('yoimiya'), constellation=0),
            PartyMember(character=load_character('zhongli'), constellation=0),
        ],
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack[hold=4]'),
            ActionCommand(action='skill'),
            Swap(actor='zhongli'),
            Swap(actor='yoimiya'),
            ActionCommand(action='normal'),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert res.completed
    dmg_logs = [e for e in res.logs if e.kind == 'damage' and e.actor == CHARACTER_ID]
    # hold=4: 满蓄力火箭 1 发（第 149 帧） + 焰硝矢 3 发（第 169 帧）
    assert len(dmg_logs) == 6  # 4 from CA + 2 from N1 (physical after switch)
    assert dmg_logs[0].frame == 149
    assert [e.frame for e in dmg_logs[1:4]] == [169, 169, 169]
    # 退场再切回后庭火焰硝已解除，N1 为物理伤害
    assert dmg_logs[4].details['element'] == 'none'
    assert dmg_logs[5].details['element'] == 'none'


def test_battle_particles_not_awarded_to_reused_execution_id(monkeypatch):
    # 回归：可产球普攻只按 id(execution) 记录时，执行对象回收后 id 被战技结束后的新普攻复用会误产球。
    # 把模块内 id 替换成常量，模拟每次执行都撞上同一个 id。
    from gi_simulator.skills.yoimiya import battle as yoimiya_battle
    monkeypatch.setattr(yoimiya_battle, 'id', lambda obj: 1, raising=False)
    res = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('yoimiya'), constellation=0),
            PartyMember(character=load_character('zhongli'), constellation=0),
        ],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            Swap(actor='zhongli'),
            Wait(frames=150),
            Swap(actor='yoimiya'),
            ActionCommand(action='normal'),
            Wait(frames=60),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert res.completed
    yoi_particles = [e for e in res.logs if e.kind == 'particles_spawn' and e.actor == CHARACTER_ID]
    assert len(yoi_particles) == 1
    # 退场解除庭火焰硝后的普攻为物理伤害，也不能沿用旧执行的炽焰箭标记
    swap_back = max(e.frame for e in res.logs if e.kind == 'damage' and e.actor == CHARACTER_ID)
    last_hits = [e for e in res.logs if e.kind == 'damage' and e.actor == CHARACTER_ID and e.frame == swap_back]
    assert all(e.details['element'] == 'none' for e in last_hits)


@pytest.mark.parametrize('wait, explosions', [(90, 1), (91, 2)])
def test_battle_aurous_blaze_interval_lasts_through_its_expiry_frame(wait, explosions):
    """琉金火光的 2 秒爆炸间隔在到期当帧（第 120 帧）仍算冷却中，第 121 帧的队友命中才再次引发爆炸（gcsim）。"""
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character(k)) for k in ('zhongli', 'yoimiya')],
        equipment_states={'yoimiya': {'energy': 60}},
        rotations=[Rotation(steps=[
            Swap(actor='yoimiya'), ActionCommand(action='burst'), Swap(actor='zhongli'),
            ActionCommand(action='normal'), Wait(frames=wait), ActionCommand(action='normal'), Wait(frames=60)])],
        damage_mode='expected', log_mode='full'))
    assert out.completed, out.error
    teammate = [e.frame for e in out.logs if e.kind == 'damage' and e.actor != CHARACTER_ID]
    assert teammate[1] - teammate[0] == 30 + wait
    blasts = [e.frame for e in out.logs if e.kind == 'damage' and e.actor == CHARACTER_ID
              and e.details.get('action') == 'aurous_blaze']
    assert blasts[0] == teammate[0] + 1
    assert len(blasts) == explosions
