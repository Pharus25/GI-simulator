"""P15 弓第三批 A（曚云之月、落霞、竭泽、王下近侍、鹮穿之喙）单元测试。"""
from copy import deepcopy

import pytest
from enka.enums.gi import Element, FightPropType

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
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.catalog.characters import AMBER, BARBARA, BENNETT, FARUZAN, FISCHL, RAIDENSHOGUN, XIANGLING, YAEMIKO, YELAN, YOIMIYA, ZHONGLI
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.weapons.end_of_the_line.definition import SOURCE as EOTL_SOURCE
from gi_simulator.equipment.weapons.end_of_the_line.mechanics import expire_endoftheline
from gi_simulator.equipment.weapons.fading_twilight.definition import SOURCE as FT_SOURCE
from gi_simulator.equipment.weapons.fading_twilight.mechanics import expire_fading_twilight
from gi_simulator.equipment.weapons.ibis_piercer.definition import SOURCE as IBIS_SOURCE
from gi_simulator.equipment.weapons.ibis_piercer.mechanics import expire_ibis_piercer
from gi_simulator.equipment.weapons.kings_squire.definition import SOURCE as KS_SOURCE
from gi_simulator.equipment.weapons.kings_squire.mechanics import expire_kings_squire
from gi_simulator.extensions.registry import equipment, resolve
from gi_simulator.models.weapons import WeaponBuild
from gi_simulator.skills.amber.definition import DEFINITION as AMBER_DEF
from gi_simulator.skills.faruzan.definition import DEFINITION as FARUZAN_DEF
from gi_simulator.skills.fischl.definition import DEFINITION as FISCHL_DEF
from gi_simulator.skills.yelan.definition import DEFINITION as YELAN_DEF
from gi_simulator.skills.yoimiya.definition import DEFINITION as YOIMIYA_DEF


def _member(identity, weapon_key, refinement=1):
    return PartyMember(
        character=load_character(identity.key),
        weapon=load_weapon(weapon_key, refinement=refinement),
    )


def _battle_member(identity, weapon_key, refinement=1):
    return PartyMember(
        character=load_character(identity.key),
        weapon=WeaponBuild(key=weapon_key, refinement=refinement),
    )


def _damage_logs(res, *, actor=None, skill_contains=None, action_prefix=None):
    logs = [e for e in res.logs if e.kind == 'damage']
    if actor is not None:
        logs = [e for e in logs if e.actor == actor]
    if skill_contains is not None:
        logs = [e for e in logs if skill_contains in e.details.get('skill', '')]
    if action_prefix is not None:
        logs = [e for e in logs if e.details.get('action', '').startswith(action_prefix)]
    return logs


def _expected_dmg_bonus_scaled(base_dmg, current_mult, bonus):
    """独立算式：根据当前总增伤乘区精确计算加入 bonus 后的期望伤害。"""
    return base_dmg * ((current_mult + bonus) / current_mult)


# ---------------------------------------------------------------------------
# 通用：R1~R5 参数、描述模板校验、passive_summary 与机制 ID
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('key', 'r1_expected', 'r5_expected'),
    [
        ('mouunsmoon', [0.12, 40.0], [0.24, 80.0]),
        ('fadingtwilight', [6.0, 10.0, 14.0], [12.0, 20.0, 28.0]),
        ('endoftheline', [80.0], [160.0]),
        ('kingssquire', [60.0, 100.0], [140.0, 180.0]),
        ('ibispiercer', [40.0], [80.0]),
    ],
)
def test_refinement_parameters_and_description_validation(key, r1_expected, r5_expected):
    reg = equipment()[f'weapon:{key}']
    validator = resolve(reg.passive_validator)
    summary_builder = resolve(reg.summary_builder)
    mechanisms = resolve(reg.mechanisms_loader)
    record, *_ = read_weapon_data(key)

    assert validator(record['r1'], 1) == pytest.approx(r1_expected)
    assert validator(record['r5'], 5) == pytest.approx(r5_expected)

    summary = summary_builder(r1_expected)
    assert isinstance(summary, dict)
    expected_ids = {
        'mouunsmoon': {'burst_damage'},
        'fadingtwilight': {'damage', 'cycle'},
        'endoftheline': {'cast', 'proc'},
        'kingssquire': {'teachings', 'proc'},
        'ibispiercer': {'stacks', 'expiry'},
    }[key]
    assert {mech['id'].removeprefix(f'weapon:{key}.') for mech in mechanisms} == expected_ids
    for mech in mechanisms:
        assert mech['id'].startswith(f'weapon:{key}.')
        assert callable(resolve(mech['implementation']))

    tampered = deepcopy(record['r1'])
    tampered['description'] = '已篡改描述'
    with pytest.raises(ValueError):
        validator(tampered, 1)


# ---------------------------------------------------------------------------
# 1. 曚云之月 mouunsmoon
# ---------------------------------------------------------------------------


def _eq_effect(res, identity, source):
    return res.final_state['equipment'][str(identity.character_id)]['effects'][source]


def test_mouunsmoon_burst_bonus_and_cap():
    # 40 + 70 + 60 + 60 = 230 能量：R1 27.6%，R5 55.2%（对比西风猎弓，同 4 元素队伍避免夜兰突破一干扰）
    for refinement, expected_bonus in ((1, 230 * 0.0012), (5, 230 * 0.0024)):
        base_party = [
            _member(ZHONGLI, 'favoniuslance', 1),
            _member(YELAN, 'favoniuswarbow', 1),
            _member(BENNETT, 'skywardblade', 1),
            _member(YOIMIYA, 'theviridescenthunt', 1),
        ]
        party = [
            _member(ZHONGLI, 'favoniuslance', 1),
            _member(YELAN, 'mouunsmoon', refinement),
            _member(BENNETT, 'skywardblade', 1),
            _member(YOIMIYA, 'theviridescenthunt', 1),
        ]
        base_req = ActionRequest(party=base_party, caster_index=1, active_index=1, action=YELAN_DEF.damage('burst'))
        base_res = calculate_action(base_req).damages[0]
        full_req = ActionRequest(party=party, caster_index=1, active_index=1, action=YELAN_DEF.damage('burst'))
        full_burst = calculate_action(full_req).damages[0].expected
        assert full_burst == pytest.approx(
            _expected_dmg_bonus_scaled(base_res.expected, base_res.breakdown.damage_bonus_multiplier, expected_bonus)
        )

        # 反例：元素战技不受曚云之月加成
        base_skill = calculate_action(ActionRequest(party=base_party, caster_index=1, active_index=1, action=YELAN_DEF.damage('skill'))).damages[0].expected
        full_skill = calculate_action(ActionRequest(party=party, caster_index=1, active_index=1, action=YELAN_DEF.damage('skill'))).damages[0].expected
        assert full_skill == pytest.approx(base_skill)

    # 90 + 90 + 80 + 80 = 340 能量：超过上限时封顶（R1 40%，R5 80%）；对照 40 + 60 + 80 + 80 = 260 能量同武器无共鸣队伍
    for refinement, low_bonus, cap_bonus in ((1, 260 * 0.0012, 0.40), (5, 260 * 0.0024, 0.80)):
        low_party = [
            _member(ZHONGLI, 'favoniuslance', 1),
            _member(BENNETT, 'skywardblade', 1),
            _member(BARBARA, 'prototypeamber', 1),
            _member(FARUZAN, 'mouunsmoon', refinement),
        ]
        cap_party = [
            _member(RAIDENSHOGUN, 'favoniuslance', 1),
            _member(YAEMIKO, 'prototypeamber', 1),
            _member(XIANGLING, 'favoniuslance', 1),
            _member(FARUZAN, 'mouunsmoon', refinement),
        ]
        low_req = ActionRequest(party=low_party, caster_index=3, active_index=3, action=FARUZAN_DEF.damage('burst_damage'))
        low_res = calculate_action(low_req).damages[0]
        full_req = ActionRequest(party=cap_party, caster_index=3, active_index=3, action=FARUZAN_DEF.damage('burst_damage'))
        full_burst = calculate_action(full_req).damages[0].expected
        assert full_burst == pytest.approx(
            _expected_dmg_bonus_scaled(low_res.expected, low_res.breakdown.damage_bonus_multiplier, cap_bonus - low_bonus)
        )


# ---------------------------------------------------------------------------
# 2. 落霞 fadingtwilight
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'bonuses'), [(1, (0.06, 0.10, 0.14)), (5, (0.12, 0.20, 0.28))])
def test_fadingtwilight_cycle_explicit_r1_and_r5(refinement, bonuses):
    req = ActionRequest(party=[_member(FISCHL, 'fadingtwilight', refinement)], action=FISCHL_DEF.damage('normal_attack_1'))

    # 开局为夕暮（cycle 0），本次命中仍使用切换前状态（bonuses[0]），命中后切至流霞（cycle 1）
    r0 = calculate_action(req)
    req = apply_action_result(req, r0)
    assert req.equipment_states[FISCHL.character_id].effect(FT_SOURCE).cycle == 1

    # 冷却中再次命中不切换（仍用流霞 bonuses[1]）
    r_icd = calculate_action(req)
    assert r_icd.damages[0].expected == pytest.approx(
        _expected_dmg_bonus_scaled(r0.damages[0].expected, r0.damages[0].breakdown.damage_bonus_multiplier, bonuses[1] - bonuses[0])
    )
    assert req.equipment_states[FISCHL.character_id].effect(FT_SOURCE).cycle == 1

    # 未命中（hit=False）即使冷却就绪也不切换
    req_ready = expire_fading_twilight(req, FISCHL.character_id)
    r_miss = calculate_action(req_ready.model_copy(update={'hit': False}))
    assert r_miss.equipment_states == req_ready.equipment_states
    req_ready = apply_action_result(req_ready, r_miss)
    assert req_ready.equipment_states[FISCHL.character_id].effect(FT_SOURCE).cycle == 1

    # 冷却就绪命中 -> 这次用流霞，命中后切到朝晖（cycle 2）
    r1 = calculate_action(req_ready)
    assert r1.damages[0].expected == pytest.approx(r_icd.damages[0].expected)
    req_ready = apply_action_result(req_ready, r1)
    assert req_ready.equipment_states[FISCHL.character_id].effect(FT_SOURCE).cycle == 2

    # 再过冷却后命中 -> 这次用朝晖（bonuses[2]），命中后回到夕暮（cycle 0）
    req_ready = expire_fading_twilight(req_ready, FISCHL.character_id)
    r2 = calculate_action(req_ready)
    assert r2.damages[0].expected == pytest.approx(
        _expected_dmg_bonus_scaled(r0.damages[0].expected, r0.damages[0].breakdown.damage_bonus_multiplier, bonuses[2] - bonuses[0])
    )
    req_ready = apply_action_result(req_ready, r2)
    assert req_ready.equipment_states[FISCHL.character_id].effect(FT_SOURCE).cycle == 0


def test_fadingtwilight_offfield_oz_and_420_frame_boundary():
    party = [
        _battle_member(FISCHL, 'fadingtwilight', refinement=1),
        _battle_member(YOIMIYA, 'mouunsmoon', refinement=1),
    ]
    res_dur = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='normal_attack_1'), ActionCommand(action='normal_attack_1')])],
        damage_mode='expected',
        log_mode='full',
    ))
    n_hits = _damage_logs(res_dur, actor=FISCHL.character_id)
    action_gap = n_hits[1].frame - n_hits[0].frame

    # 第 1 发命中于 hit_frame；第 2 发命中于 hit_frame + 420（仍在冷却，不切换）
    res_420 = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1'),
            Wait(frames=420 - action_gap),
            ActionCommand(action='normal_attack_1'),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    hits_420 = _damage_logs(res_420, actor=FISCHL.character_id)
    assert hits_420[1].frame == hits_420[0].frame + 420
    assert _eq_effect(res_420, FISCHL, FT_SOURCE)['cycle'] == 1

    # 第 2 发命中于 hit_frame + 421 -> 冷却刚结束，切换至 cycle 2（朝晖）
    res_421 = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1'),
            Wait(frames=421 - action_gap),
            ActionCommand(action='normal_attack_1'),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    hits_421 = _damage_logs(res_421, actor=FISCHL.character_id)
    assert hits_421[1].frame == hits_421[0].frame + 421
    assert _eq_effect(res_421, FISCHL, FT_SOURCE)['cycle'] == 2

    # 后台奥兹命中也能切换状态
    res_oz = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='yoimiya'),
            Wait(frames=500),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    oz_hits = _damage_logs(res_oz, actor=FISCHL.character_id, skill_contains='奥兹')
    assert len(oz_hits) == 8
    assert _eq_effect(res_oz, FISCHL, FT_SOURCE)['cycle'] == 2


# ---------------------------------------------------------------------------
# 3. 竭泽 endoftheline
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'mult'), [(1, 80.0), (5, 160.0)])
def test_endoftheline_explicit_r1_r5_and_non_triggers(refinement, mult):
    party = [_member(YOIMIYA, 'endoftheline', refinement), _member(FISCHL, 'fadingtwilight', 1)]

    # 反例 1：未施放战技前攻击命中不触发
    res_before = calculate_action(ActionRequest(party=party, action=YOIMIYA_DEF.damage('normal_attack_1_hit_1')))
    assert res_before.equipment_states == {}

    # 反例 2：后台施放战技不触发
    req_off = ActionRequest(party=party, caster_index=0, active_index=1, action=YOIMIYA_DEF.action('skill'))
    assert calculate_action(req_off).equipment_states == {}

    # 正例：前台施放战技激活「沿洄」
    req = ActionRequest(party=party, action=YOIMIYA_DEF.action('skill'))
    req = apply_action_result(req, calculate_action(req))
    st = req.equipment_states[YOIMIYA.character_id].effect(EOTL_SOURCE)
    assert st.active is True
    assert st.effect_icd_ready is False
    assert st.proc_count == 0

    # 反例 3：未命中（hit=False）不触发
    r_miss = calculate_action(req.model_copy(update={'action': YOIMIYA_DEF.damage('normal_attack_1_hit_1'), 'hit': False}))
    assert r_miss.equipment_states == req.equipment_states

    # 反例 4：后台攻击命中不触发
    r_off_hit = calculate_action(req.model_copy(update={'active_index': 1, 'action': YOIMIYA_DEF.damage('normal_attack_1_hit_1')}))
    assert r_off_hit.equipment_states == req.equipment_states

    # 3 次命中：2s 间隔内不触发，间隔结束触发至 3 次后移除沿洄
    for expected_count in (1, 2, 3):
        r_hit = calculate_action(req.model_copy(update={'action': YOIMIYA_DEF.damage('normal_attack_1_hit_1')}))
        req = apply_action_result(req, r_hit)
        st = req.equipment_states[YOIMIYA.character_id].effect(EOTL_SOURCE)
        assert st.proc_count == expected_count
        if expected_count < 3:
            assert st.active is True
            assert st.dmg_icd_ready is False
            # 2s 间隔内再次命中不触发
            assert calculate_action(req.model_copy(update={'action': YOIMIYA_DEF.damage('normal_attack_1_hit_1')})).equipment_states == req.equipment_states
            req = expire_endoftheline(req, YOIMIYA.character_id, window='dmg_icd')
        else:
            assert st.active is False

    # 验证单次伤害倍率（R1 80% / R5 160%，物理，无附着）
    from gi_simulator.equipment.weapons.end_of_the_line.mechanics import flowrider_proc_damage
    dmg_skill = flowrider_proc_damage(party[0].weapon)
    assert dmg_skill.multiplier == pytest.approx(mult / 100.0)
    assert dmg_skill.element == Element.NONE


def test_endoftheline_battle_boundaries_and_3_procs():
    party = [_battle_member(YOIMIYA, 'endoftheline', refinement=1)]

    # 1) 连续普攻应触发 3 次，间隔 >= 120 帧，命中延迟 +1 帧，且不自我触发第 4 次
    res = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            *(ActionCommand(action='normal') for _ in range(18)),
            Wait(frames=60),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    procs = _damage_logs(res, skill_contains='竭泽·网破')
    assert len(procs) == 3
    # 每次触发都落在「上次触发的命中 + 121 帧起的第一段普攻命中」后 1 帧（2 秒间隔在到期帧仍生效）
    hits = [e.frame for e in _damage_logs(res, actor=YOIMIYA.character_id) if '竭泽' not in e.details['skill']]
    trigger = hits[0]
    expected_procs = [trigger + 1]
    for _ in range(2):
        trigger = next(f for f in hits if f >= trigger + 121)
        expected_procs.append(trigger + 1)
    assert [e.frame for e in procs] == expected_procs
    assert _eq_effect(res, YOIMIYA, EOTL_SOURCE)['active'] is False

    # 独立算式验证伤害期望
    dummy_req = ActionRequest(
        party=[_member(YOIMIYA, 'endoftheline', refinement=1)],
        action=Skill(name='dummy', multiplier=80.0, element=Element.NONE),
    )
    expected_proc = calculate_action(dummy_req).damages[0].expected
    for p in procs:
        assert p.details['element'] == 'none'
        assert p.details['expected'] == pytest.approx(expected_proc)

    # 2) 2 秒（120 帧）伤害间隔边界：第 120 帧命中不触发，第 121 帧命中触发
    probe_single = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='skill'), ActionCommand(action='normal')])],
        damage_mode='expected',
        log_mode='full',
    ))
    single_hits = _damage_logs(probe_single, actor=YOIMIYA.character_id, action_prefix='normal')
    first_arrow = single_hits[0].frame
    end_after_n1 = max(e.frame for e in probe_single.logs)

    skill_only = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='skill')])],
        damage_mode='expected',
        log_mode='full',
    ))
    skill_end = max(e.frame for e in skill_only.logs)
    n1_delay_from_start = first_arrow - skill_end

    # 第 1 发 normal_attack_1 在 skill_end 开始；第 2 发在 first_arrow + 120 - n1_delay_from_start 开始
    w_120 = (first_arrow + 120) - end_after_n1 - n1_delay_from_start - 12
    res_120 = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            Wait(frames=w_120),
            ActionCommand(action='normal'),
            Wait(frames=5),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    procs_120 = _damage_logs(res_120, skill_contains='竭泽·网破')
    n_hits_120 = _damage_logs(res_120, actor=YOIMIYA.character_id, action_prefix='normal')
    assert n_hits_120[2].frame == first_arrow + 120
    # 第 2 发 normal 第 1 箭在 first_arrow + 120 命中，仍在 120 帧间隔内不触发；第 2 箭（>= +121）触发
    assert [p.frame for p in procs_120] == [first_arrow + 1, n_hits_120[3].frame + 1]

    w_121 = w_120 + 1
    res_121 = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            Wait(frames=w_121),
            ActionCommand(action='normal'),
            Wait(frames=5),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    procs_121 = _damage_logs(res_121, skill_contains='竭泽·网破')
    assert [p.frame for p in procs_121] == [first_arrow + 1, first_arrow + 121 + 1]

    # 3) 15 秒（900 帧）沿洄持续时间边界：skill 在第 0 帧施放，第 900 帧命中仍触发，第 901 帧命中失效
    probe_wait = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=100), ActionCommand(action='normal')])],
        damage_mode='expected',
        log_mode='full',
    ))
    wait_offset = _damage_logs(probe_wait, actor=YOIMIYA.character_id, action_prefix='normal')[0].frame - 100
    w_900 = 900 - wait_offset
    res_900 = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=w_900),
            ActionCommand(action='normal'),
            Wait(frames=5),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    assert _damage_logs(res_900, actor=YOIMIYA.character_id, action_prefix='normal')[0].frame == 900
    assert [p.frame for p in _damage_logs(res_900, skill_contains='竭泽·网破')] == [901]

    res_901 = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=w_900 + 1),
            ActionCommand(action='normal'),
            Wait(frames=5),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    assert _damage_logs(res_901, skill_contains='竭泽·网破') == []

    # 4) 12 秒（720 帧）沿洄冷却边界：使用战技冷却仅 10 秒的夜兰，先打完 3 次耗尽沿洄，再分别在第 720 帧与第 721 帧施放 skill
    yelan_party = [_battle_member(YELAN, 'endoftheline', refinement=1)]
    res_3 = simulate_battle(BattleRequest(
        party=yelan_party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            *(ActionCommand(action='normal') for _ in range(14)),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    end_3 = max(e.frame for e in res_3.logs)
    assert len(_damage_logs(res_3, skill_contains='竭泽·网破')) == 3
    res_cd_fail = simulate_battle(BattleRequest(
        party=yelan_party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            *(ActionCommand(action='normal') for _ in range(14)),
            Wait(frames=720 - end_3),
            ActionCommand(action='skill'),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    assert _eq_effect(res_cd_fail, YELAN, EOTL_SOURCE)['active'] is False

    res_cd_ok = simulate_battle(BattleRequest(
        party=yelan_party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            *(ActionCommand(action='normal') for _ in range(14)),
            Wait(frames=721 - end_3),
            ActionCommand(action='skill'),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    assert _eq_effect(res_cd_ok, YELAN, EOTL_SOURCE)['active'] is True


# ---------------------------------------------------------------------------
# 4. 王下近侍 kingssquire
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'em', 'mult'), [(1, 60.0, 100.0), (5, 140.0, 180.0)])
def test_kingssquire_explicit_r1_r5_and_triggers(refinement, em, mult):
    party = [_member(YOIMIYA, 'kingssquire', refinement), _member(FISCHL, 'fadingtwilight', 1)]

    # 反例 1：普攻不触发
    assert calculate_action(ActionRequest(party=party, action=YOIMIYA_DEF.damage('normal_attack_1_hit_1'))).equipment_states == {}

    # 反例 2：后台施放战技不触发
    assert calculate_action(ActionRequest(party=party, caster_index=0, active_index=1, action=YOIMIYA_DEF.action('skill'))).equipment_states == {}

    # 正例：前台施放战技获得森林教诲（EM +60 / +140）
    req = ActionRequest(party=party, action=YOIMIYA_DEF.action('skill'))
    base_em = resolve_member_stats(req, 0)['elemental_mastery']
    req = apply_action_result(req, calculate_action(req))
    assert resolve_member_stats(req, 0)['elemental_mastery'] == pytest.approx(base_em + em)
    assert req.equipment_states[YOIMIYA.character_id].effect(KS_SOURCE).icd_ready is False

    # 冷却中施放爆发不重新触发
    assert calculate_action(req.model_copy(update={'action': YOIMIYA_DEF.action('burst')})).equipment_states == req.equipment_states

    # 冷却完成后，施放爆发同样触发
    req_cd = expire_kings_squire(expire_kings_squire(req, YOIMIYA.character_id, 'teachings'), YOIMIYA.character_id, 'icd')
    req_cd = apply_action_result(req_cd, calculate_action(req_cd.model_copy(update={'action': YOIMIYA_DEF.action('burst')})))
    assert resolve_member_stats(req_cd, 0)['elemental_mastery'] == pytest.approx(base_em + em)

    from gi_simulator.equipment.weapons.kings_squire.mechanics import teach_proc_damage
    dmg_skill = teach_proc_damage(party[0].weapon)
    assert dmg_skill.multiplier == pytest.approx(mult / 100.0)
    assert dmg_skill.element == Element.NONE


def test_kingssquire_battle_expiry_switch_and_cooldown_boundaries():
    party = [
        _battle_member(YOIMIYA, 'kingssquire', refinement=1),
        _battle_member(FISCHL, 'fadingtwilight', refinement=1),
    ]
    dummy_req = ActionRequest(
        party=[_member(YOIMIYA, 'kingssquire', refinement=1)],
        action=Skill(name='dummy', multiplier=100.0, element=Element.NONE),
    )
    expected_proc = calculate_action(dummy_req).damages[0].expected

    # 1) 不切人：第 0 帧施放 skill，第 720 帧到期触发（先移除增益），第 721 帧造成物理伤害且只触发一次
    res_exp = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=730),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    procs_exp = _damage_logs(res_exp, skill_contains='迷宫之王的教导')
    assert len(procs_exp) == 1
    assert procs_exp[0].frame == 721
    assert procs_exp[0].details['expected'] == pytest.approx(expected_proc)
    assert _eq_effect(res_exp, YOIMIYA, KS_SOURCE)['active'] is False

    # 2) 切人提前移除并触发（1 帧后命中），且 720 帧时不会再重复触发
    res_swap = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='fischl'),
            Wait(frames=730),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    procs_swap = _damage_logs(res_swap, skill_contains='迷宫之王的教导')
    assert len(procs_swap) == 1
    # 切人在第 43 帧完成（宵宫战技 → 切人），伤害 1 帧后命中；与 gcsim 宵宫队对照中退场伤害的帧一致
    assert procs_swap[0].frame == 44
    assert procs_swap[0].details['expected'] == pytest.approx(expected_proc)

    # 3) 20 秒（1200 帧）冷却边界：第 1200 帧施放爆发不触发，第 1201 帧施放爆发触发
    skill_only = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='skill')])],
        damage_mode='expected',
        log_mode='full',
    ))
    skill_end = max(e.frame for e in skill_only.logs)

    res_1200 = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=1200 - skill_end),
            ActionCommand(action='burst'),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    assert _eq_effect(res_1200, YOIMIYA, KS_SOURCE)['active'] is False

    res_1201 = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=1201 - skill_end),
            ActionCommand(action='burst'),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    assert _eq_effect(res_1201, YOIMIYA, KS_SOURCE)['active'] is True


# ---------------------------------------------------------------------------
# 5. 鹮穿之喙 ibispiercer
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'em_per_stack'), [(1, 40.0), (5, 80.0)])
def test_ibispiercer_explicit_r1_r5_and_non_triggers(refinement, em_per_stack):
    party = [_member(AMBER, 'ibispiercer', refinement), _member(FISCHL, 'fadingtwilight', 1)]
    req = ActionRequest(party=party, action=AMBER_DEF.damage('charged_attack'))
    base_em = resolve_member_stats(req, 0)['elemental_mastery']

    # 反例：普攻、战技、后台重击、未命中均不叠层
    assert calculate_action(req.model_copy(update={'action': AMBER_DEF.damage('normal_attack_1')})).equipment_states == {}
    assert calculate_action(req.model_copy(update={'action': AMBER_DEF.action('skill')})).equipment_states == {}
    assert calculate_action(req.model_copy(update={'active_index': 1})).equipment_states == {}
    assert calculate_action(req.model_copy(update={'hit': False})).equipment_states == {}

    # 第 1 次重击命中 -> 1 层
    req = apply_action_result(req, calculate_action(req))
    assert resolve_member_stats(req, 0)['elemental_mastery'] == pytest.approx(base_em + em_per_stack)

    # 0.5s 间隔内再次重击命中 -> 不叠层
    assert calculate_action(req).equipment_states == req.equipment_states

    # 间隔结束后第 2 次重击命中 -> 2 层
    req = expire_ibis_piercer(req, AMBER.character_id, 'icd')
    req = apply_action_result(req, calculate_action(req))
    assert resolve_member_stats(req, 0)['elemental_mastery'] == pytest.approx(base_em + 2 * em_per_stack)

    # 间隔结束后第 3 次重击命中 -> 维持 2 层上限
    req = expire_ibis_piercer(req, AMBER.character_id, 'icd')
    req = apply_action_result(req, calculate_action(req))
    assert req.equipment_states[AMBER.character_id].effect(IBIS_SOURCE).stacks == 2
    assert resolve_member_stats(req, 0)['elemental_mastery'] == pytest.approx(base_em + 2 * em_per_stack)


def test_ibispiercer_battle_icd_and_expiry_boundaries():
    party = [_battle_member(AMBER, 'ibispiercer', refinement=1)]
    # 探测安柏满蓄力瞄准射击的命中帧
    probe = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='charged_attack[hold=1]')])],
        damage_mode='expected',
        log_mode='full',
    ))
    ca_hit = _damage_logs(probe, actor=AMBER.character_id)[0].frame
    ca_end = max(e.frame for e in probe.logs)

    # 1) 6 秒（360 帧）持续时间边界：第 ca_hit + 360 帧仍有效，第 ca_hit + 361 帧清零
    # 2 层验证：连续两次蓄力射击，第 2 次命中时应从 1 层叠到 2 层
    res_2stacks = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack[hold=1]'),
            ActionCommand(action='charged_attack[hold=1]'),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    assert _eq_effect(res_2stacks, AMBER, IBIS_SOURCE)['stacks'] == 2

    # 6s 边界：第 1 发命中于 ca_hit，等待到 ca_hit + 360 帧时依然为 1 层（若再Wait 1帧至 ca_hit + 361 帧则清零）
    res_360 = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack[hold=1]'),
            Wait(frames=(ca_hit + 360) - ca_end),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    assert _eq_effect(res_360, AMBER, IBIS_SOURCE)['stacks'] == 1

    res_361 = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack[hold=1]'),
            Wait(frames=(ca_hit + 361) - ca_end),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    assert _eq_effect(res_361, AMBER, IBIS_SOURCE)['stacks'] == 0

    # 2) 0.5 秒（30 帧）触发间隔边界：使用两次不蓄力瞄准射击（charged_attack[hold=0]，第 25 帧命中/结束）精确控制在 30 帧 vs 31 帧命中
    res_icd_30 = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack[hold=0]'),
            Wait(frames=5),
            ActionCommand(action='charged_attack[hold=0]'),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    icd_30_hits = _damage_logs(res_icd_30, actor=AMBER.character_id)
    assert icd_30_hits[1].frame - icd_30_hits[0].frame == 30
    assert _eq_effect(res_icd_30, AMBER, IBIS_SOURCE)['stacks'] == 1

    res_icd_31 = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack[hold=0]'),
            Wait(frames=6),
            ActionCommand(action='charged_attack[hold=0]'),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    icd_31_hits = _damage_logs(res_icd_31, actor=AMBER.character_id)
    assert icd_31_hits[1].frame - icd_31_hits[0].frame == 31
    assert _eq_effect(res_icd_31, AMBER, IBIS_SOURCE)['stacks'] == 2
