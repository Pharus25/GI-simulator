"""魈：单步显式规则、固定夹具校验、可解释性与按帧战斗机制验收测试。"""
import copy
import json
import pathlib
import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
    apply_action_result, calculate_action, initialize_health, load_character,
    simulate_battle,
)
from gi_simulator.engine.action_log import TraceCollector
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.xiao import (
    CHARACTER_ID, DEFINITION, XiaoInputs, XiaoState,
    advance_a1, cast_burst, cast_burst_drain, cast_high_plunge, cast_low_plunge, cast_skill,
    charged_attack, end_burst, expire_xiao, high_plunge, low_plunge, normal_attack,
    plunge_attack, skill,
)

FIXTURES = pathlib.Path(__file__).parent / 'fixtures' / 'xiao'


def _member(constellation=0, ascension=6, level=None):
    lvl = level if level is not None else {6: 90, 4: 70, 1: 40, 0: 20}[ascension]
    return PartyMember(character=load_character('xiao', level=lvl, ascension=ascension), constellation=constellation)


def _request(action, *, constellation=0, ascension=6, state=None, inputs=None, party=None,
             caster_index=0, active_index=0, health_ratios=None):
    req = ActionRequest(
        party=party or [_member(constellation=constellation, ascension=ascension)],
        caster_index=caster_index, active_index=active_index, action=action,
        character_states={CHARACTER_ID: state} if state is not None else {},
        character_inputs={CHARACTER_ID: inputs} if inputs is not None else {},
    )
    if health_ratios is not None:
        req = initialize_health(req, health_ratios)
    return req


def test_registration_and_upstream_data(tmp_path):
    reg = character_registration('xiao')
    assert reg.key == 'xiao'
    assert reg.energy_max == 70
    assert reg.constellation_id == 2601
    validate = resolve(reg.validate_data)
    validate(None)
    validate(FIXTURES)

    # 校验上游描述/常量变化时明确失败
    broken = tmp_path / 'broken'
    for rel in ('ChineseSimplified/talents/xiao.json', 'ChineseSimplified/constellations/xiao.json', 'stats/talents.json'):
        target = broken / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text((FIXTURES / rel).read_text())
    stats_path = broken / 'stats' / 'talents.json'
    stats_data = json.loads(stats_path.read_text())
    stats_data['xiao']['combat3']['param5'] = [80] * 15
    stats_path.write_text(json.dumps(stats_data))
    with pytest.raises(ValueError, match='burst energy'):
        validate(broken)


def test_action_builders_talent_upgrades_and_invalid_actions():
    assert len(normal_attack(1, level=10)) == 2
    assert len(normal_attack(4, level=10)) == 2
    assert len(normal_attack(6, level=10)) == 1
    assert charged_attack(level=10).damage_type == 'charged'
    assert plunge_attack('high', level=10).damage_type == 'plunge'
    assert skill(level=10).element == Element.ANEMO
    assert DEFINITION.talent_level('combat2', 10, 3, 'base') == 13
    assert DEFINITION.talent_level('combat3', 10, 5, 'base') == 13
    with pytest.raises(ValueError):
        normal_attack(7, level=10)
    with pytest.raises(ValueError):
        plunge_attack('mid', level=10)
    with pytest.raises(ValueError, match='Unsupported Xiao action'):
        calculate_action(_request(DEFINITION.action('invalid_action', 10)))
    with pytest.raises(ValueError, match='collision'):
        calculate_action(_request(cast_high_plunge(collision=2)))
    with pytest.raises(ValueError, match='not active'):
        calculate_action(_request(cast_burst_drain()))


def test_burst_conversion_cannot_be_overridden_and_a1_ramp_explicit():
    # 爆发期间：普攻/重击/下落转为风伤并获得爆发伤害加成 + 突破一 5%~25% 全伤
    from gi_simulator import Buff
    probe_buff = Buff(name='probe', elemental_damage_bonus={Element.ANEMO: 50, Element.PYRO: 30})
    xiao = PartyMember(character=load_character('xiao', level=90, ascension=6), buffs=[probe_buff])
    req_phys = _request(cast_high_plunge(collision=1), party=[xiao])
    phys = calculate_action(req_phys)
    assert len(phys.damages) == 2
    assert [d.breakdown.damage_bonus_multiplier for d in phys.damages] == pytest.approx([1.0, 1.0])

    req_q = _request(cast_burst(), party=[xiao])
    res_q = calculate_action(req_q)
    assert res_q.damages == []
    st = res_q.character_states[CHARACTER_ID]
    assert st.burst_active is True and st.burst_level == 10 and st.a1_stacks == 1

    # 1 层突破一（5%）+ 10 级爆发（95.2%）+ 50% 风伤 = +150.2% 增伤，且附魔不被班尼特 6 命覆盖
    from gi_simulator.skills.bennett.definition import DEFINITION as BENNETT_DEF
    bennett_c6 = PartyMember(character=load_character('bennett', level=90, ascension=6), constellation=6)
    req_b = _request(BENNETT_DEF.action('burst', 10), party=[xiao, bennett_c6], caster_index=1, active_index=0)
    res_b = calculate_action(req_b)
    req_field = apply_action_result(req_b, res_b).model_copy(
        update={'action': BENNETT_DEF.action('field_tick', 10), 'caster_index': 1, 'active_index': 0})
    res_tick = calculate_action(req_field)
    # 班尼特 6 命给场上长柄武器提供火附魔与 +15% 火伤；魈未开大时普攻转火（+30% + 15% = 1.45），开大后转风不可覆盖
    req_after_bennett = apply_action_result(req_field, res_tick)
    na_pyro = calculate_action(req_after_bennett.model_copy(
        update={'action': DEFINITION.action('normal_attack_1', 10), 'caster_index': 0, 'active_index': 0}))
    assert [d.breakdown.damage_bonus_multiplier for d in na_pyro.damages] == pytest.approx([1.45, 1.45])

    res_xiao_q = calculate_action(req_after_bennett.model_copy(
        update={'action': cast_burst(), 'caster_index': 0, 'active_index': 0}))
    req_in_q = apply_action_result(req_after_bennett, res_xiao_q)
    plunge_q1 = calculate_action(req_in_q.model_copy(
        update={'action': cast_high_plunge(collision=1), 'caster_index': 0, 'active_index': 0}))
    assert [d.breakdown.damage_bonus_multiplier for d in plunge_q1.damages] == pytest.approx(
        [1.0 + 0.50 + 0.952 + 0.05] * 2)

    # 推进突破一至满层（5 层 = +25%），再推进不超过 5 层；退场结束爆发清空
    req_q5 = advance_a1(req_in_q, steps=10)
    assert req_q5.character_states[CHARACTER_ID].a1_stacks == 5
    plunge_q5 = calculate_action(req_q5.model_copy(
        update={'action': cast_high_plunge(), 'caster_index': 0, 'active_index': 0}))
    assert plunge_q5.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.0 + 0.50 + 0.952 + 0.25)

    req_ended = end_burst(req_q5)
    assert req_ended.character_states[CHARACTER_ID].burst_active is False
    assert req_ended.character_states[CHARACTER_ID].a1_stacks == 0

    # 0 突破无突破一
    req_a0 = _request(cast_burst(), ascension=0)
    res_a0 = calculate_action(req_a0)
    assert res_a0.character_states[CHARACTER_ID].a1_stacks == 0


def test_a4_skill_stacking_c2_c4_and_burst_drain_explicit():
    # 突破四：本次战技不吃自己叠加的层数，后续 3 次战技依次 +15%/+30%/+45%，封顶 3 层
    req = _request(cast_skill(), constellation=0, ascension=6)
    bonuses = []
    for expected_stacks in (1, 2, 3, 3):
        res = calculate_action(req)
        bonuses.append(res.damages[0].breakdown.damage_bonus_multiplier)
        assert res.character_states[CHARACTER_ID].a4_stacks == expected_stacks
        req = apply_action_result(req, res).model_copy(update={'action': cast_skill()})
    assert bonuses == pytest.approx([1.0, 1.15, 1.30, 1.45])
    assert expire_xiao(req, 'a4').character_states[CHARACTER_ID].a4_stacks == 0

    # 二命：后台 +25% 元素充能效率，前台无加成
    zhongli = PartyMember(character=load_character('zhongli', level=90, ascension=6))
    xiao_c2 = _member(constellation=2)
    req_on = _request(cast_skill(), party=[xiao_c2, zhongli], caster_index=0, active_index=0)
    req_off = _request(cast_skill(), party=[xiao_c2, zhongli], caster_index=0, active_index=1)
    assert resolve_member_stats(req_off, 0)['energy_recharge'] - resolve_member_stats(req_on, 0)['energy_recharge'] == pytest.approx(0.25)

    # 四命：生命值低于 50% 获得 100% 防御力提升；靖妖傩舞扣血可跨过 50% 阈值
    xiao_c4 = _member(constellation=4)
    req_hp = _request(cast_burst(), party=[xiao_c4], health_ratios={CHARACTER_ID: 0.505})
    def_before = resolve_member_stats(req_hp, 0)['defense']
    res_q = calculate_action(req_hp)
    req_drain = apply_action_result(req_hp, res_q).model_copy(update={'action': cast_burst_drain()})
    res_drain = calculate_action(req_drain)
    after_drain = apply_action_result(req_drain, res_drain)
    hp_state = after_drain.health_states[CHARACTER_ID]
    assert hp_state.current / hp_state.maximum == pytest.approx(0.505 * 0.98)
    def_after = resolve_member_stats(after_drain, 0)['defense']
    assert def_after > def_before * 1.99  # 基础防御 +100%（无额外防御词条时恰好翻倍）


def test_c6_explicit_and_state_json_roundtrip():
    xiao_c6 = _member(constellation=6)
    # 1 目标不触发六命
    req1 = _request(cast_high_plunge(), party=[xiao_c6], state=XiaoState(burst_active=True, a1_stacks=1),
                    inputs=XiaoInputs(plunge_targets=1))
    res1 = calculate_action(req1)
    assert res1.character_states[CHARACTER_ID].c6_active is False

    # 2 目标触发六命并开启无冷却窗口，且临时输入在 apply_action_result 后清除
    req2 = _request(cast_high_plunge(), party=[xiao_c6], state=XiaoState(burst_active=True, a1_stacks=1),
                    inputs=XiaoInputs(plunge_targets=2))
    snapshot_before = req2.model_dump(mode='json')
    res2 = calculate_action(req2)
    assert req2.model_dump(mode='json') == snapshot_before
    assert res2.character_states[CHARACTER_ID].c6_active is True
    assert any(e.key == 'xiao.c6' and e.operation == 'refresh' for e in res2.state_events)
    next_req = apply_action_result(req2, res2)
    assert CHARACTER_ID not in next_req.character_inputs

    # 状态与输入 JSON 往返
    state = res2.character_states[CHARACTER_ID]
    assert XiaoState.model_validate(state.model_dump(mode='json')) == state
    inp = XiaoInputs(plunge_targets=3)
    assert XiaoInputs.model_validate(inp.model_dump(mode='json')) == inp


def test_explainability_and_trace_invariance():
    req = _request(cast_high_plunge(collision=1), constellation=6,
                   state=XiaoState(burst_active=True, a1_stacks=3, a4_stacks=2),
                   inputs=XiaoInputs(plunge_targets=2))
    plain = calculate_action(req)
    traced = calculate_action(req, explanation=TraceCollector('full'))
    assert [d.expected for d in traced.damages] == [d.expected for d in plain.damages]
    ids = {e.mechanism_id for e in traced.trace if e.mechanism_id}
    assert 'character:xiao.c6' in ids
    usages = {u.origin.mechanism_id for u in traced.damages[1].buff_usages if u.origin}
    assert 'character:xiao.burst' in usages
    assert 'character:xiao.a1' in usages


def test_battle_charges_particles_a1_a4_drain_exit_and_c6():
    # 1. C0 仅 2 次战技充能；C1 拥有 3 次充能，非爆发产 3 风球、爆发内不产球
    base_party_c0 = [PartyMember(character=load_character('xiao', level=90, ascension=6), constellation=0)]
    fail_c0 = simulate_battle(BattleRequest(
        party=base_party_c0,
        rotations=[Rotation(steps=[ActionCommand(action='skill'), ActionCommand(action='skill'),
                                   ActionCommand(action='skill')])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert not fail_c0.completed and 'cooldown' in fail_c0.error

    base_party_c1 = [PartyMember(character=load_character('xiao', level=90, ascension=6), constellation=1)]
    ok_c1 = simulate_battle(BattleRequest(
        party=base_party_c1,
        equipment_states={'xiao': {'energy': 70}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            ActionCommand(action='jump'),
            ActionCommand(action='high_plunge[collision=1]'),
            Wait(frames=620),
            ActionCommand(action='skill'),  # 爆发内施放，不产球
            Wait(frames=200),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert ok_c1.completed
    # 前 3 次战技产球共 3 次（每次 3 球），第 4 次在爆发期间不产球
    spawns = [e for e in ok_c1.logs if e.kind == 'particles_spawn' and e.actor == CHARACTER_ID]
    assert len(spawns) == 3 and all(e.details['count'] == 3 and e.details['element'] == 'anemo' for e in spawns)
    # 爆发期间生命流失产生健康事件
    drains = [e for e in ok_c1.logs if e.kind == 'health' and e.details.get('reason') == 'drain']
    assert len(drains) == 14
    # 同种子确定性 + 适配器状态隔离
    ok_c1_repeat = simulate_battle(BattleRequest(
        party=copy.deepcopy(base_party_c1),
        equipment_states={'xiao': {'energy': 70}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            ActionCommand(action='jump'),
            ActionCommand(action='high_plunge[collision=1]'),
            Wait(frames=620),
            ActionCommand(action='skill'),
            Wait(frames=200),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert ok_c1_repeat.total_damage == pytest.approx(ok_c1.total_damage)

    # 2. 退场立即解除靖妖傩舞与停止扣血
    party_switch = [
        PartyMember(character=load_character('xiao', level=90, ascension=6), constellation=2),
        PartyMember(character=load_character('zhongli', level=90, ascension=6), constellation=0),
    ]
    sw = simulate_battle(BattleRequest(
        party=party_switch,
        equipment_states={'xiao': {'energy': 70}},
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Swap(actor='zhongli'),
            Wait(frames=300),
            Swap(actor='xiao'),
            ActionCommand(action='normal'),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert sw.completed
    assert not any(e.kind == 'health' and e.details.get('reason') == 'drain' for e in sw.logs)
    na_logs = [e for e in sw.logs if e.kind == 'damage' and e.actor == CHARACTER_ID]
    assert na_logs and all(e.details['element'] == 'none' for e in na_logs)

    # 3. 六命多目标下落：消耗完 3 次充能后，下落命中 2 目标立刻获得 1 次充能且 1.2 秒内可无冷却连 E
    party_c6 = [PartyMember(character=load_character('xiao', level=90, ascension=6), constellation=6)]
    c6_battle = simulate_battle(BattleRequest(
        party=party_c6,
        equipment_states={'xiao': {'energy': 70}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            ActionCommand(action='jump'),
            ActionCommand(action='high_plunge[targets=2]'),
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert c6_battle.completed
    e_hits = [e for e in c6_battle.logs if e.kind == 'damage' and '风轮两立' in e.details['skill']]
    assert len(e_hits) == 6
