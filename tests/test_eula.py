"""优菈：单步显式规则、固定夹具校验与按帧战斗机制验收测试。"""
import pathlib
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HitContext,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    make_followup_request,
    simulate_battle,
    SimulationRequest,
)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.eula import (
    CHARACTER_ID,
    DEFINITION,
    EulaHitInputs,
    EulaState,
    burst,
    cast_burst,
    cast_charged_attack,
    cast_high_plunge,
    cast_icewhirl_brand,
    cast_lightfall_sword,
    cast_low_plunge,
    cast_normal_attack,
    cast_skill,
    cast_skill_hold,
    charged_attack,
    charged_spin,
    expire,
    icewhirl_brand,
    lightfall_sword,
    normal_attack,
    plunge_attack,
    shattered_lightfall_sword,
    skill,
    skill_hold,
)

FIXTURES = pathlib.Path(__file__).parent / 'fixtures' / 'eula'


def _member(constellation=0, ascension=6, level=None):
    lvl = level if level is not None else {6: 90, 4: 70, 1: 40, 0: 20}[ascension]
    return PartyMember(character=load_character('eula', level=lvl, ascension=ascension), constellation=constellation)


def _request(action, *, constellation=0, ascension=6, state=None, party=None, caster_index=0, active_index=0,
             hit_contexts=None):
    return ActionRequest(
        party=party or [_member(constellation=constellation, ascension=ascension)],
        caster_index=caster_index,
        active_index=active_index,
        action=action,
        character_states={CHARACTER_ID: state} if state is not None else {},
        hit_contexts=hit_contexts,
    )


def test_registration_and_upstream_data():
    reg = character_registration('eula')
    assert reg.key == 'eula'
    assert reg.energy_max == 80
    assert reg.constellation_id == 5101
    validate = resolve(reg.validate_data)
    validate(None)
    validate(FIXTURES)


def test_action_builders_and_talent_upgrades():
    assert len(normal_attack(1, level=10)) == 1
    assert len(normal_attack(3, level=10)) == 2
    assert len(normal_attack(5, level=10)) == 2
    assert charged_spin(level=10).damage_type == 'charged'
    assert charged_attack(level=10).damage_type == 'charged'
    assert plunge_attack('high', level=10).damage_type == 'plunge'
    assert skill(level=10).element.name == 'CRYO'
    assert skill_hold(level=10).damage_type == 'skill'
    assert icewhirl_brand(level=10).damage_type == 'skill'
    assert burst(level=10).element.name == 'CRYO'
    assert lightfall_sword(level=10).element.name == 'NONE'
    assert lightfall_sword(level=10).damage_type == 'burst'
    assert shattered_lightfall_sword(level=10).multiplier == pytest.approx(lightfall_sword(level=10).multiplier * 0.5)
    assert shattered_lightfall_sword(level=10).damage_type == 'burst'

    with pytest.raises(ValueError):
        normal_attack(6, level=10)
    with pytest.raises(ValueError):
        plunge_attack('mid', level=10)
    with pytest.raises(ValueError):
        cast_lightfall_sword(stacks=31)
    with pytest.raises(ValueError):
        calculate_action(_request(DEFINITION.action('unknown_action', 10)))

    # C3 提升爆发等级，C5 提升战技等级
    assert DEFINITION.talent_level('combat3', 10, 3, 'base') == 13
    assert DEFINITION.talent_level('combat2', 10, 3, 'base') == 10
    assert DEFINITION.talent_level('combat2', 10, 5, 'base') == 13
    assert DEFINITION.talent_level('combat3', 13, 3, 'base') == 15
    assert DEFINITION.talent_level('combat3', 10, 3, 'final') == 10


def test_grimheart_stacking_def_bonus_and_icd():
    eula = _member()
    base_def = resolve_member_stats(_request(cast_skill(), party=[eula]), 0)['defense']

    # 未命中不获得冷酷之心
    miss_res = calculate_action(_request(cast_skill(), party=[eula], hit_contexts=[HitContext(hit=False)]))
    assert miss_res.character_states[CHARACTER_ID].grimheart_stacks == 0

    # 点按命中：+1 层冷酷之心、进入 0.3 秒间隔、防御力 +30%
    req1 = _request(cast_skill(), party=[eula])
    res1 = calculate_action(req1)
    st1 = res1.character_states[CHARACTER_ID]
    assert st1.grimheart_stacks == 1
    assert st1.grimheart_icd_ready is False
    req2_in_icd = apply_action_result(req1, res1)
    def_1 = resolve_member_stats(req2_in_icd, 0)['defense']
    assert def_1 == pytest.approx(base_def * 1.3)

    # 间隔内再次点按不叠层
    res_blocked = calculate_action(req2_in_icd)
    assert res_blocked.character_states[CHARACTER_ID].grimheart_stacks == 1

    # 间隔到期后点按叠至 2 层，防御力 +60%；再叠不超过 2 层
    req2 = expire(req2_in_icd, 'grimheart_icd')
    res2 = calculate_action(req2)
    assert res2.character_states[CHARACTER_ID].grimheart_stacks == 2
    req3 = expire(apply_action_result(req2, res2), 'grimheart_icd')
    def_2 = resolve_member_stats(req3, 0)['defense']
    assert def_2 == pytest.approx(base_def * 1.6)
    res3 = calculate_action(req3)
    assert res3.character_states[CHARACTER_ID].grimheart_stacks == 2

    # 冷酷之心到期清零
    req_expired = expire(apply_action_result(req3, res3), 'grimheart')
    assert req_expired.character_states[CHARACTER_ID].grimheart_stacks == 0
    assert resolve_member_stats(req_expired, 0)['defense'] == pytest.approx(base_def)


def test_skill_hold_icewhirl_shred_a1_and_c1():
    # 0 层冷酷之心长按：无冰涡之剑、无一命、无突破一
    res0 = calculate_action(_request(cast_skill_hold(), constellation=1, state=EulaState(grimheart_stacks=0)))
    assert res0.followups == []
    assert [e for e in res0.applied_effects if e.effect_id == 'eula.c1'] == []

    # 1 层冷酷之心长按（1 命）：1 柄冰涡之剑，无残缺光降之剑，一命持续 12 秒
    res1 = calculate_action(_request(cast_skill_hold(), constellation=1, state=EulaState(grimheart_stacks=1)))
    assert [f.skill.source.key for f in res1.followups] == ['icewhirl_brand']
    c1_1 = [e for e in res1.applied_effects if e.effect_id == 'eula.c1']
    assert len(c1_1) == 1 and c1_1[0].duration == 12.0

    # 2 层冷酷之心长按（突破零不触发残缺光降之剑）
    res_a0 = calculate_action(_request(cast_skill_hold(), ascension=0, state=EulaState(grimheart_stacks=2)))
    assert [f.skill.source.key for f in res_a0.followups] == ['icewhirl_brand', 'icewhirl_brand']

    # 2 层冷酷之心长按（突破六、1 命）：2 柄冰涡之剑 + 1 残缺光降之剑，一命持续 18 秒
    req2 = _request(cast_skill_hold(), constellation=1, state=EulaState(grimheart_stacks=2))
    res2 = calculate_action(req2)
    assert res2.character_states[CHARACTER_ID].grimheart_stacks == 0
    assert [f.skill.source.key for f in res2.followups] == [
        'icewhirl_brand', 'icewhirl_brand', 'shattered_lightfall_sword',
    ]
    c1_2 = [e for e in res2.applied_effects if e.effect_id == 'eula.c1']
    assert len(c1_2) == 1 and c1_2[0].duration == 18.0
    assert c1_2[0].buff.elemental_damage_bonus[next(iter(c1_2[0].buff.elemental_damage_bonus))] == pytest.approx(0.3)

    # 逐项执行追击：第一柄冰涡之剑命中后施加 25% 双减抗（7 秒），第二柄冰涡之剑与残缺光降之剑吃到减抗
    after_hold = apply_action_result(req2, res2)
    f1_req = make_followup_request(after_hold, res2.followups[0])
    f1_res = calculate_action(f1_req)
    shred = [e for e in f1_res.applied_effects if e.effect_id == 'eula.res_shred']
    assert len(shred) == 1 and shred[0].duration == 7.0

    after_f1 = apply_action_result(f1_req, f1_res)
    f2_res = calculate_action(make_followup_request(after_f1, res2.followups[1]))
    # 第二柄冰涡之剑吃到 25% 冰抗降低（敌人默认 10% 抗性 → -15%，抗性乘区 1.075 / 0.9）
    assert f2_res.damages[0].expected / f1_res.damages[0].expected == pytest.approx(1.075 / 0.9)

    after_f2 = apply_action_result(make_followup_request(after_f1, res2.followups[1]), f2_res)
    a1_res = calculate_action(make_followup_request(after_f2, res2.followups[2]))
    # 残缺光降之剑吃到 1 命 +30% 物伤与 -25% 物抗
    assert a1_res.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.3)
    assert a1_res.damages[0].breakdown.resistance_multiplier == pytest.approx(1.075)


def test_burst_a4_lightfall_stacks_c4_and_c6_explicit():
    eula_c0 = _member(constellation=0)
    # 施放爆发：突破四赋予 1 层冷酷之心，开启光降之剑充能（0 命初始 0 层）
    req_q = _request(cast_burst(), party=[eula_c0])
    res_q = calculate_action(req_q)
    st_q = res_q.character_states[CHARACTER_ID]
    assert st_q.grimheart_stacks == 1
    assert st_q.lightfall_active is True
    assert st_q.lightfall_stacks == 0

    # 普攻三段（两击）：同动作间隔内只记首击（explicit 下需到期推进间隔）
    req_na = apply_action_result(req_q, res_q).model_copy(update={'action': cast_normal_attack(3)})
    res_na = calculate_action(req_na)
    assert res_na.character_states[CHARACTER_ID].lightfall_stacks == 1

    # 重击与下落攻击不积蓄光降之剑能量
    req_ca = expire(apply_action_result(req_na, res_na), 'lightfall_stack_icd').model_copy(
        update={'action': cast_charged_attack()},
    )
    res_ca = calculate_action(req_ca)
    assert res_ca.character_states[CHARACTER_ID].lightfall_stacks == 1

    # 独立校验 10 层光降之剑引爆伤害（base + 10 * per_stack）
    req_det = _request(cast_lightfall_sword(stacks=10), party=[eula_c0])
    res_det = calculate_action(req_det)
    base_mult = DEFINITION.parameter('combat3', 'param2', 10)
    per_stack = DEFINITION.named_parameter('lightfall_stack_multiplier', 10)
    atk = resolve_member_stats(req_det, 0)['attack']
    expected_non_crit = (
        atk * (base_mult + 10 * per_stack)
        * res_det.damages[0].breakdown.damage_bonus_multiplier
        * res_det.damages[0].breakdown.defense_multiplier
        * res_det.damages[0].breakdown.resistance_multiplier
    )
    assert res_det.damages[0].non_critical == pytest.approx(expected_non_crit)

    # 四命：敌人血量低于 50% 时光降之剑与残缺光降之剑增伤 +25%，爆发初段不受影响
    eula_c4 = _member(constellation=4)
    q_low = calculate_action(_request(cast_burst(), party=[eula_c4], state=EulaState(c4_enemy_below_half=True)))
    assert q_low.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0)
    lf_high = calculate_action(_request(
        cast_lightfall_sword(stacks=5), party=[eula_c4], state=EulaState(c4_enemy_below_half=False),
    ))
    lf_low = calculate_action(_request(
        cast_lightfall_sword(stacks=5), party=[eula_c4], state=EulaState(c4_enemy_below_half=True),
    ))
    assert lf_low.damages[0].breakdown.damage_bonus_multiplier - lf_high.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(0.25)
    a1_low = calculate_action(_request(
        DEFINITION.action('shattered_lightfall_sword', 10), party=[eula_c4], state=EulaState(c4_enemy_below_half=True),
    ))
    assert a1_low.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.25)

    # 六命：初始 5 层，命中时确认 c6_extra_stack=True 额外 +1 层（共 +2 层）
    eula_c6 = _member(constellation=6)
    req_q6 = _request(cast_burst(), party=[eula_c6])
    res_q6 = calculate_action(req_q6)
    assert res_q6.character_states[CHARACTER_ID].lightfall_stacks == 5
    req_na6 = apply_action_result(req_q6, res_q6).model_copy(update={
        'action': cast_normal_attack(1),
        'hit_contexts': [HitContext(hit=True, character_inputs={CHARACTER_ID: EulaHitInputs(c6_extra_stack=True)})],
    })
    res_na6 = calculate_action(req_na6)
    assert res_na6.character_states[CHARACTER_ID].lightfall_stacks == 7


def test_battle_standard_combo_a4_c2_early_swap_and_c6():
    # 1. 标准手法 E -> Q -> N4 -> hold E -> N4 -> 光降之剑自动在爆发第 600 帧引爆
    #    同时验证突破四重置战技冷却（E 后紧接 Q -> N4 -> hold E 在 4 秒内可顺利施放）
    eula = _member(constellation=0)
    steps = [
        ActionCommand(action='skill'),
        ActionCommand(action='burst'),
        ActionCommand(action='normal'),
        ActionCommand(action='normal'),
        ActionCommand(action='normal'),
        ActionCommand(action='normal'),
        ActionCommand(action='skill_hold'),
        ActionCommand(action='normal'),
        ActionCommand(action='normal'),
        ActionCommand(action='normal'),
        ActionCommand(action='normal'),
        Wait(frames=240),
    ]
    res = simulate_battle(BattleRequest(
        party=[eula],
        equipment_states={'eula': {'energy': 80}},
        rotations=[Rotation(steps=steps)],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert res.completed, res.error
    burst_start = next(
        e.frame for e in res.logs if e.kind == 'action_start' and e.details.get('action') == 'burst'
    )
    lf_hits = [e for e in res.logs if e.kind == 'damage' and e.details.get('action') == 'lightfall_sword']
    a1_hits = [e for e in res.logs if e.kind == 'damage' and e.details.get('action') == 'shattered_lightfall_sword']
    ice_hits = [e for e in res.logs if e.kind == 'damage' and e.details.get('action') == 'icewhirl_brand']
    assert len(ice_hits) == 2
    assert len(a1_hits) == 1
    assert len(lf_hits) == 1
    assert lf_hits[0].frame == burst_start + 600
    # 校验叠层：不闪避时 hold E(49)+N1(77+30=107) 与残缺光降之剑(108) 触发 0.1 秒叠层间隔，计 13 层；
    # 长按后接冲刺错开间隔则计满 14 层。
    lf_expire = next(
        e for e in res.logs if e.kind == 'state_expire' and e.details.get('key') == 'eula.lightfall'
    )
    assert lf_expire.details['stacks'] == 13
    assert lf_expire.details['reason'] == 'duration'

    dash_steps = [*steps[:7], ActionCommand(action='dash'), *steps[7:]]
    dash_res = simulate_battle(BattleRequest(
        party=[eula],
        equipment_states={'eula': {'energy': 80}},
        rotations=[Rotation(steps=dash_steps)],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert dash_res.completed, dash_res.error
    dash_expire = next(
        e for e in dash_res.logs if e.kind == 'state_expire' and e.details.get('key') == 'eula.lightfall'
    )
    assert dash_expire.details['stacks'] == 14

    # 2. 二命：长按战技冷却缩短为 4 秒（240 帧），长按后等 4.5 秒可立即再施放
    c2_res = simulate_battle(BattleRequest(
        party=[_member(constellation=2)],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill_hold'),
            Wait(frames=270),
            ActionCommand(action='skill'),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert c2_res.completed, c2_res.error
    assert sum(
        1 for e in c2_res.logs
        if e.kind == 'action_start' and e.details.get('action') in ('skill', 'skill_hold')
    ) == 2

    # 3. 退场提前引爆：退场后 35 帧引爆光降之剑，且后台不吃班尼特鼓舞领域攻击力
    bennett = PartyMember(character=load_character('bennett', level=90, ascension=6), constellation=5)
    swap_res = simulate_battle(BattleRequest(
        party=[bennett, _member(constellation=0)],
        equipment_states={'bennett': {'energy': 60}, 'eula': {'energy': 80}},
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Swap(actor='eula'),
            ActionCommand(action='burst'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            Swap(actor='bennett'),
            Wait(frames=120),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert swap_res.completed, swap_res.error
    swap_back = [e.frame for e in swap_res.logs if e.kind == 'swap'][-1]
    early_lf = [e for e in swap_res.logs if e.kind == 'damage' and e.details.get('action') == 'lightfall_sword']
    assert len(early_lf) == 1
    assert early_lf[0].frame == swap_back + 35
    lf_sw = next(
        e for e in swap_res.logs if e.kind == 'state_expire' and e.details.get('key') == 'eula.lightfall'
    )
    assert lf_sw.details['reason'] == 'switch' and lf_sw.details['stacks'] == 2

    # 4. 六命：同种子确定性，初始 5 层且总层数高于 0 命
    c6_a = simulate_battle(BattleRequest(
        party=[_member(constellation=6)],
        equipment_states={'eula': {'energy': 80}},
        rotations=[Rotation(steps=steps)],
        damage_mode='expected', log_mode='full', seed=42,
    ))
    c6_b = simulate_battle(BattleRequest(
        party=[_member(constellation=6)],
        equipment_states={'eula': {'energy': 80}},
        rotations=[Rotation(steps=steps)],
        damage_mode='expected', log_mode='full', seed=42,
    ))
    assert c6_a.completed and c6_b.completed
    assert c6_a.total_damage == pytest.approx(c6_b.total_damage)
    lf_c6 = next(
        e for e in c6_a.logs if e.kind == 'state_expire' and e.details.get('key') == 'eula.lightfall'
    )
    assert lf_c6.details['stacks'] >= 18  # 至少 5 初始 + 13 次基础

    # 5. 下落碰撞参数与状态 JSON 往返
    plunge_res = simulate_battle(BattleRequest(
        party=[eula],
        rotations=[Rotation(steps=[ActionCommand(action='high_plunge[collision=1]')])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert plunge_res.completed, plunge_res.error
    plunge_hits = [e.frame for e in plunge_res.logs if e.kind == 'damage']
    assert plunge_hits == [31, 41]
    roundtrip = EulaState.model_validate_json(EulaState(grimheart_stacks=2, lightfall_stacks=14).model_dump_json())
    assert roundtrip.grimheart_stacks == 2 and roundtrip.lightfall_stacks == 14
