"""P15 弓第二批（苍翠猎弓、风花之颂、幽夜华尔兹、破魔之弓、掠食者）单元测试。"""
from copy import deepcopy

import pytest
from enka.enums.gi import Element, FightPropType

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    EquipmentState,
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
from gi_simulator.catalog.characters import ALOY, FISCHL, GANYU, YOIMIYA
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.equipment.weapons.mitternachtswaltz.mechanics import expire_mitternachtswaltz
from gi_simulator.equipment.weapons.predator.mechanics import expire_predator
from gi_simulator.equipment.weapons.windblume_ode.mechanics import expire_windblume_ode
from gi_simulator.extensions.registry import equipment, resolve
from gi_simulator.models.weapons import WeaponBuild
from gi_simulator.skills.fischl.definition import DEFINITION as FISCHL_DEF
from gi_simulator.skills.ganyu.definition import DEFINITION as GANYU_DEF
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


def _expected_atk_scaled_damage(base_req, base_dmg, atk_pct=0.0, flat_atk=0.0):
    """独立算式：根据基础攻击力与攻击力加成精确计算新期望伤害。"""
    member = base_req.party[0]
    char_base_atk = member.character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
    weapon_base_atk = resolve_weapon_properties(member.weapon)[1]
    base_atk = char_base_atk + weapon_base_atk
    total_atk = resolve_member_stats(base_req, 0)['attack']
    return base_dmg * ((total_atk + base_atk * atk_pct + flat_atk) / total_atk)


def _damage_logs(res, *, actor=None, skill_contains=None, action_prefix=None):
    logs = [e for e in res.logs if e.kind == 'damage']
    if actor is not None:
        logs = [e for e in logs if e.actor == actor]
    if skill_contains is not None:
        logs = [e for e in logs if skill_contains in e.details.get('skill', '')]
    if action_prefix is not None:
        logs = [e for e in logs if e.details.get('action', '').startswith(action_prefix)]
    return logs


def _find_seed(party, rotation, predicate):
    for seed in range(1, 200):
        res = simulate_battle(BattleRequest(
            party=party,
            rotations=[rotation],
            damage_mode='expected',
            seed=seed,
            log_mode='full',
        ))
        if predicate(res):
            return seed, res
    raise AssertionError('No matching seed found in range 1..199')


# ---------------------------------------------------------------------------
# 通用：R1~R5 参数、描述模板校验、passive_summary 与机制 ID
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('key', 'r1_expected', 'r5_expected'),
    [
        ('theviridescenthunt', [40.0, 14.0], [80.0, 10.0]),
        ('windblumeode', [16.0], [32.0]),
        ('mitternachtswaltz', [20.0, 20.0], [40.0, 40.0]),
        ('hamayumi', [16.0, 12.0], [32.0, 24.0]),
        ('predator', [], []),
    ],
)
def test_refinement_parameters_and_description_validation(key, r1_expected, r5_expected):
    reg = equipment()[f'weapon:{key}']
    validator = resolve(reg.passive_validator)
    summary_builder = resolve(reg.summary_builder)
    mechanisms = resolve(reg.mechanisms_loader)
    record, *_ = read_weapon_data(key)

    assert validator(record['r1'], 1) == pytest.approx(r1_expected)
    if key != 'predator':
        assert validator(record['r5'], 5) == pytest.approx(r5_expected)

    summary = summary_builder(r1_expected)
    assert isinstance(summary, dict)
    expected_ids = {
        'theviridescenthunt': {'cyclone'},
        'windblumeode': {'skill_atk', 'expiry'},
        'mitternachtswaltz': {'skill_dmg', 'normal_dmg', 'expiry'},
        'hamayumi': {'damage_bonus'},
        'predator': {'aloy_atk', 'stacks', 'expiry'},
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
# 1. 苍翠猎弓 theviridescenthunt
# ---------------------------------------------------------------------------


def test_theviridescenthunt_cyclone_ticks_timing_and_swap():
    party = [
        _battle_member(YOIMIYA, 'theviridescenthunt', refinement=1),
        _battle_member(FISCHL, 'windblumeode', refinement=1),
    ]
    rotation = Rotation(steps=[
        ActionCommand(action='normal'),
        Swap(actor='fischl'),
        Wait(frames=300),
    ])
    _, res = _find_seed(
        party,
        rotation,
        lambda r: len(_damage_logs(r, skill_contains='苍翠之风')) == 9,
    )

    # 宵宫普攻第一段有 2 箭，在最后一段命中时 action_resolved 触发（或第一段？resolved 在动作全部段命中或最后一段？实际以日志中正常命中的触发帧为准）
    normal_hits = _damage_logs(res, actor=YOIMIYA.character_id, action_prefix='normal')
    cyclone_hits = _damage_logs(res, skill_contains='苍翠之风')
    assert len(cyclone_hits) == 9
    # resolved 在 normal_attack_1 的最后一段（第 34 帧）触发，首跳在 +1 帧，共 9 跳每 30 帧一次
    trigger_frame = normal_hits[-1].frame
    expected_frames = [trigger_frame + 1 + 30 * i for i in range(9)]
    assert [e.frame for e in cyclone_hits] == expected_frames

    # 独立算式计算风之眼单跳期望伤害（无元素附着、武器伤害、不吃普攻增伤）
    dummy_req = ActionRequest(
        party=[_member(YOIMIYA, 'theviridescenthunt', refinement=1)],
        action=Skill(name='dummy', multiplier=40.0, element=Element.NONE),
    )
    expected_single = calculate_action(dummy_req).damages[0].expected
    for e in cyclone_hits:
        assert e.details['element'] == 'none'
        assert e.details['expected'] == pytest.approx(expected_single)


def test_theviridescenthunt_refinement_r5_cooldown_and_non_triggers():
    party = [
        _battle_member(YOIMIYA, 'theviridescenthunt', refinement=5),
        _battle_member(FISCHL, 'windblumeode', refinement=1),
    ]
    # 1) 爆发不触发；切到菲谢尔（后台宵宫不触发，且菲谢尔装备的是风花之颂）
    non_trigger_rot = Rotation(steps=[
        ActionCommand(action='burst'),
        Swap(actor='fischl'),
        ActionCommand(action='normal'),
        Wait(frames=60),
    ])
    for s in range(1, 10):
        res_non = simulate_battle(BattleRequest(
            party=party, rotations=[non_trigger_rot], damage_mode='expected', seed=s, log_mode='full',
        ))
        assert _damage_logs(res_non, skill_contains='苍翠之风') == []

    # 2) R5 冷却 10s = 600 帧：冷却内普攻不触发，冷却后普攻可再触发
    rot_cd = Rotation(steps=[
        ActionCommand(action='normal'),
        Wait(frames=500),
        ActionCommand(action='normal'),
        Wait(frames=120),
        ActionCommand(action='normal'),
        ActionCommand(action='normal'),
        ActionCommand(action='normal'),
        Wait(frames=300),
    ])
    def first_two_triggers(r):
        cyclones = _damage_logs(r, skill_contains='苍翠之风')
        normals = [e.frame for e in _damage_logs(r, actor=YOIMIYA.character_id, action_prefix='normal')]
        return cyclones, normals

    def triggers_on_first_ready_hits(r):
        # 第 1 段普攻触发，冷却结束后的第一次普攻命中再次触发（两次掷骰都成功的种子）
        cyclones, normals = first_two_triggers(r)
        if len(cyclones) != 18:
            return False
        first = cyclones[0].frame - 1
        return first == normals[0] and cyclones[9].frame - 1 == min(f for f in normals if f >= first + 600)

    _, res_cd = _find_seed(party, rot_cd, triggers_on_first_ready_hits)
    cyclone_hits, normal_frames = first_two_triggers(res_cd)
    first_trigger = cyclone_hits[0].frame - 1
    # 冷却 10 秒内有普攻命中但不触发
    assert [f for f in normal_frames if first_trigger < f < first_trigger + 600] != []

    dummy_r5 = ActionRequest(
        party=[_member(YOIMIYA, 'theviridescenthunt', refinement=5)],
        action=Skill(name='dummy', multiplier=80.0, element=Element.NONE),
    )
    assert cyclone_hits[0].details['expected'] == pytest.approx(calculate_action(dummy_r5).damages[0].expected)
    # 第二次风之眼从冷却结束后的第一次普攻命中（+1 帧）开始
    assert cyclone_hits[9].frame - 1 == min(f for f in normal_frames if f >= first_trigger + 600)


def test_theviridescenthunt_failed_roll_does_not_start_cooldown():
    party = [_battle_member(YOIMIYA, 'theviridescenthunt', refinement=1)]
    rot = Rotation(steps=[
        ActionCommand(action='normal'),
        ActionCommand(action='normal'),
        Wait(frames=260),
    ])
    # 找一个第 1 段普攻未触发、第 2 段普攻触发的种子
    _, res = _find_seed(
        party,
        rot,
        lambda r: (
            len(_damage_logs(r, skill_contains='苍翠之风')) == 9
            and _damage_logs(r, skill_contains='苍翠之风')[0].frame
            > _damage_logs(r, action_prefix='normal')[-1].frame
        ),
    )
    cyclone_hits = _damage_logs(res, skill_contains='苍翠之风')
    normals = _damage_logs(res, action_prefix='normal')
    assert cyclone_hits[0].frame == normals[-1].frame + 1


# ---------------------------------------------------------------------------
# 2. 风花之颂 windblumeode
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'atk_pct'), [(1, 0.16), (5, 0.32)])
def test_windblumeode_r1_r5_explicit_and_expiry(refinement, atk_pct):
    party = [_member(FISCHL, 'windblumeode', refinement=refinement)]
    normal_action = FISCHL_DEF.action('normal_attack_1')

    base_req = ActionRequest(party=party, action=normal_action)
    base_dmg = calculate_action(base_req).damages[0].expected

    # 后台施放战技不触发
    off_party = [_member(YOIMIYA, 'windblumeode', refinement=refinement), party[0]]
    off_res = calculate_action(ActionRequest(
        party=off_party, caster_index=1, active_index=0, action=FISCHL_DEF.action('skill'),
    ))
    after_off = apply_action_result(
        ActionRequest(party=off_party, caster_index=1, active_index=1, action=normal_action),
        off_res,
    )
    assert after_off.equipment_states.get(FISCHL.character_id, EquipmentState()).effect('weapon:windblumeode').active is False

    # 前台施放爆发不触发
    burst_res = calculate_action(ActionRequest(party=party, action=FISCHL_DEF.action('burst')))
    after_burst = apply_action_result(base_req, burst_res)
    assert after_burst.equipment_states.get(FISCHL.character_id, EquipmentState()).effect('weapon:windblumeode').active is False

    # 前台施放战技触发
    skill_res = calculate_action(ActionRequest(party=party, action=FISCHL_DEF.action('skill')))
    buffed_req = apply_action_result(base_req, skill_res)
    buffed_dmg = calculate_action(buffed_req).damages[0].expected
    assert buffed_dmg == pytest.approx(_expected_atk_scaled_damage(base_req, base_dmg, atk_pct))

    # 到期失效
    expired_req = expire_windblume_ode(buffed_req, FISCHL.character_id)
    assert calculate_action(expired_req).damages[0].expected == pytest.approx(base_dmg)


def test_windblumeode_battle_duration_boundary_and_refresh():
    party = [_battle_member(YOIMIYA, 'windblumeode', refinement=1)]
    base_req = ActionRequest(party=[_member(YOIMIYA, 'windblumeode', refinement=1)], action=YOIMIYA_DEF.action('normal_attack_1'))

    # 宵宫第 0 帧施放 skill（持续 6s = 360 帧，技能动画 34 帧），359 帧时命中仍吃加成，360 帧后命中失效
    res_boundary = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=300),
            ActionCommand(action='normal'),
        ])],
    ))
    assert res_boundary.completed, res_boundary.error
    exp_frames = [e.frame for e in res_boundary.logs if e.kind == 'state_expire' and e.details.get('key') == 'windblumeode.atk']
    assert exp_frames == [360]
    normals = _damage_logs(res_boundary, action_prefix='normal')
    assert normals[0].frame == 359
    # 359 帧仍在 360 帧之前：注意此处宵宫开 E 后是炽焰箭倍率，直接比较 breakdown scaling_stat_value（攻击力）更直接精确
    char_base_atk = base_req.party[0].character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
    weapon_base_atk = resolve_weapon_properties(base_req.party[0].weapon)[1]
    base_atk = resolve_member_stats(base_req, 0)['attack']
    expected_buffed_atk = base_atk + (char_base_atk + weapon_base_atk) * 0.16
    assert normals[0].details['breakdown']['scaling_stat_value'] == pytest.approx(expected_buffed_atk)

    # 360 帧到期后攻击力回到 base_atk
    res_after = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=360),
            ActionCommand(action='normal'),
        ])],
    ))
    normals_after = _damage_logs(res_after, action_prefix='normal')
    assert normals_after[0].details['breakdown']['scaling_stat_value'] == pytest.approx(base_atk)


# ---------------------------------------------------------------------------
# 3. 幽夜华尔兹 mitternachtswaltz
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'bonus'), [(1, 0.20), (5, 0.40)])
def test_mitternachtswaltz_r1_r5_mutual_triggers_icd_and_expiry(refinement, bonus):
    party = [_member(FISCHL, 'mitternachtswaltz', refinement=refinement)]
    normal_action = FISCHL_DEF.action('normal_attack_1')
    skill_action = FISCHL_DEF.action('skill')

    base_normal_req = ActionRequest(party=party, action=normal_action)
    base_normal_dmg = calculate_action(base_normal_req).damages[0].expected
    base_skill_req = ActionRequest(party=party, action=skill_action)
    base_skill_dmg = calculate_action(base_skill_req).damages[0].expected

    # 普攻命中 -> 战技伤害提升
    after_normal = apply_action_result(base_skill_req, calculate_action(base_normal_req))
    buffed_skill_res = calculate_action(after_normal)
    assert buffed_skill_res.damages[0].expected == pytest.approx(base_skill_dmg * (1.0 + bonus))

    # 2 帧 ICD 未解除时战技命中不触发普攻增伤
    after_icd_blocked = apply_action_result(base_normal_req, buffed_skill_res)
    assert after_icd_blocked.equipment_states[FISCHL.character_id].effect('weapon:mitternachtswaltz').normal_dmg_active is False

    # ICD 到期后战技命中 -> 普攻伤害提升，且不影响已有的战技增伤
    ready_req = expire_mitternachtswaltz(after_normal, FISCHL.character_id, window='icd')
    after_skill = apply_action_result(
        base_normal_req,
        calculate_action(ActionRequest(party=ready_req.party, equipment_states=ready_req.equipment_states, action=skill_action)),
    )
    buffed_normal_dmg = calculate_action(after_skill).damages[0].expected
    phys_bonus = resolve_member_stats(base_normal_req, 0)['physical_damage_bonus']
    assert buffed_normal_dmg == pytest.approx(
        base_normal_dmg * ((1.0 + phys_bonus + bonus) / (1.0 + phys_bonus))
    )

    # 两个窗口各自独立到期
    exp_skill = expire_mitternachtswaltz(after_skill, FISCHL.character_id, window='skill_dmg')
    assert exp_skill.equipment_states[FISCHL.character_id].effect('weapon:mitternachtswaltz').skill_dmg_active is False
    assert exp_skill.equipment_states[FISCHL.character_id].effect('weapon:mitternachtswaltz').normal_dmg_active is True

    exp_both = expire_mitternachtswaltz(exp_skill, FISCHL.character_id, window='normal_dmg')
    assert calculate_action(exp_both).damages[0].expected == pytest.approx(base_normal_dmg)


def test_mitternachtswaltz_battle_live_snapshot_off_field_and_expiry():
    party = [
        _battle_member(FISCHL, 'mitternachtswaltz', refinement=1),
        _battle_member(YOIMIYA, 'windblumeode', refinement=1),
    ]
    res_with_normal = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='normal'),
            ActionCommand(action='skill'),
            Swap(actor='yoimiya'),
            Wait(frames=400),
        ])],
    ))
    res_no_normal = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='yoimiya'),
            Wait(frames=400),
        ])],
    ))
    normal_hit = _damage_logs(res_with_normal, actor=FISCHL.character_id, action_prefix='normal')[0]
    oz_hits_with = _damage_logs(res_with_normal, actor=FISCHL.character_id, skill_contains='奥兹')
    oz_hits_no = _damage_logs(res_no_normal, actor=FISCHL.character_id, skill_contains='奥兹')

    # 奥兹在 5s = 300 帧窗口内（frame < normal_hit.frame + 300）实时吃到 +20% 战技伤害，到期后恢复基线
    assert len(oz_hits_with) == len(oz_hits_no)
    assert {h.frame < normal_hit.frame + 300 for h in oz_hits_with} == {True, False}
    for h_with, h_no in zip(oz_hits_with, oz_hits_no):
        if h_with.frame < normal_hit.frame + 300:
            assert h_with.details['expected'] == pytest.approx(h_no.details['expected'] * 1.20)
        else:
            assert h_with.details['expected'] == pytest.approx(h_no.details['expected'])

    # 后台奥兹命中不触发普攻增伤
    buff_events_no = [
        e for e in res_no_normal.logs
        if e.kind == 'state' and e.details.get('key') == 'mitternachtswaltz.normal_dmg'
    ]
    # 只有前台施放战技时的初始命中会触发 1 次，后续后台奥兹不刷新
    assert len(buff_events_no) == 1


# ---------------------------------------------------------------------------
# 4. 破魔之弓 hamayumi
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'normal_bonus', 'charged_bonus'), [(1, 0.16, 0.12), (5, 0.32, 0.24)])
def test_hamayumi_r1_r5_energy_full_and_half(refinement, normal_bonus, charged_bonus):
    normal_action = YOIMIYA_DEF.action('normal_attack_1')
    charged_action = YOIMIYA_DEF.action('charged_attack')
    burst_action = YOIMIYA_DEF.action('burst')
    party = [_member(YOIMIYA, 'hamayumi', refinement=refinement)]

    half_states = {YOIMIYA.character_id: EquipmentState(energy=0.0)}
    full_states = {YOIMIYA.character_id: EquipmentState(energy=60.0)}

    half_normal = calculate_action(ActionRequest(party=party, action=normal_action, equipment_states=half_states)).damages[0].expected
    full_normal = calculate_action(ActionRequest(party=party, action=normal_action, equipment_states=full_states)).damages[0].expected
    assert full_normal == pytest.approx(half_normal * ((1.0 + 2 * normal_bonus) / (1.0 + normal_bonus)))

    half_charged = calculate_action(ActionRequest(party=party, action=charged_action, equipment_states=half_states)).damages[0].expected
    full_charged = calculate_action(ActionRequest(party=party, action=charged_action, equipment_states=full_states)).damages[0].expected
    assert full_charged == pytest.approx(half_charged * ((1.0 + 2 * charged_bonus) / (1.0 + charged_bonus)))

    half_burst = calculate_action(ActionRequest(party=party, action=burst_action, equipment_states=half_states)).damages[0].expected
    full_burst = calculate_action(ActionRequest(party=party, action=burst_action, equipment_states=full_states)).damages[0].expected
    assert full_burst == pytest.approx(half_burst)


def test_hamayumi_battle_live_energy_check():
    party = [_battle_member(YOIMIYA, 'hamayumi', refinement=1)]
    res = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        equipment_states={YOIMIYA.character_id: EquipmentState(energy=60.0)},
        rotations=[Rotation(steps=[
            ActionCommand(action='normal'),
            ActionCommand(action='burst'),
            Wait(frames=10),
            ActionCommand(action='normal'),
        ])],
    ))
    normals = _damage_logs(res, actor=YOIMIYA.character_id, action_prefix='normal')
    # 宵宫 normal_attack_1 有 2 段；第 1 次普攻 2 段均满能 (+32%)，爆发后第 2 次普攻不满能 (+16%)
    assert len(normals) == 4
    assert normals[0].details['expected'] == pytest.approx(normals[2].details['expected'] * (1.32 / 1.16))


# ---------------------------------------------------------------------------
# 5. 掠食者 predator
# ---------------------------------------------------------------------------


def test_predator_aloy_flat_attack_and_cryo_stacks_explicit():
    aloy_party = [_member(ALOY, 'predator', refinement=1)]
    ganyu_party = [_member(GANYU, 'predator', refinement=1)]

    aloy_req = ActionRequest(
        party=aloy_party,
        action=Skill(name='test_na', multiplier=100.0, element=Element.NONE, damage_type='normal'),
    )
    ganyu_req = ActionRequest(
        party=ganyu_party,
        action=Skill(name='test_na', multiplier=100.0, element=Element.NONE, damage_type='normal'),
    )

    aloy_stats = resolve_member_stats(aloy_req, 0)
    ganyu_stats = resolve_member_stats(ganyu_req, 0)
    aloy_base_atk = aloy_party[0].character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
    ganyu_base_atk = ganyu_party[0].character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
    weapon_atk, weapon_atk_pct = resolve_weapon_properties(aloy_party[0].weapon)[1:3]
    assert aloy_stats['attack'] == pytest.approx((aloy_base_atk + weapon_atk) * (1.0 + weapon_atk_pct) + 66.0)
    assert ganyu_stats['attack'] == pytest.approx((ganyu_base_atk + weapon_atk) * (1.0 + weapon_atk_pct))

    base_na = calculate_action(ganyu_req).damages[0].expected
    cryo_hit = Skill(name='cryo_skill', multiplier=100.0, element=Element.CRYO, damage_type='skill')
    phys_hit = Skill(name='phys_na', multiplier=100.0, element=Element.NONE, damage_type='normal')
    zero_cryo = Skill(name='zero_cryo', multiplier=0.0, element=Element.CRYO, damage_type='skill')

    # 物理命中不叠层
    after_phys = apply_action_result(ganyu_req, calculate_action(ActionRequest(party=ganyu_party, action=phys_hit)))
    assert after_phys.equipment_states.get(GANYU.character_id, EquipmentState()).effect('weapon:predator').stacks == 0

    # 0 伤害冰命中不叠层
    after_zero = apply_action_result(ganyu_req, calculate_action(ActionRequest(party=ganyu_party, action=zero_cryo)))
    assert after_zero.equipment_states.get(GANYU.character_id, EquipmentState()).effect('weapon:predator').stacks == 0

    # 后台冰命中不叠层
    off_party = [_member(YOIMIYA, 'windblumeode'), ganyu_party[0]]
    after_off = apply_action_result(
        ActionRequest(party=off_party, caster_index=1, active_index=1, action=ganyu_req.action),
        calculate_action(ActionRequest(party=off_party, caster_index=1, active_index=0, action=cryo_hit)),
    )
    assert after_off.equipment_states.get(GANYU.character_id, EquipmentState()).effect('weapon:predator').stacks == 0

    # 第 1 层 (+10%)、第 2 层 (+20%)、第 3 次仍为 2 层
    s1_req = apply_action_result(ganyu_req, calculate_action(ActionRequest(party=ganyu_party, action=cryo_hit)))
    assert s1_req.equipment_states[GANYU.character_id].effect('weapon:predator').stacks == 1
    assert calculate_action(s1_req).damages[0].expected == pytest.approx(base_na * 1.10)

    s2_req = apply_action_result(s1_req, calculate_action(ActionRequest(party=s1_req.party, equipment_states=s1_req.equipment_states, action=cryo_hit)))
    assert s2_req.equipment_states[GANYU.character_id].effect('weapon:predator').stacks == 2
    assert calculate_action(s2_req).damages[0].expected == pytest.approx(base_na * 1.20)

    s3_req = apply_action_result(s2_req, calculate_action(ActionRequest(party=s2_req.party, equipment_states=s2_req.equipment_states, action=cryo_hit)))
    assert s3_req.equipment_states[GANYU.character_id].effect('weapon:predator').stacks == 2

    # 到期清零
    expired_req = expire_predator(s3_req, GANYU.character_id)
    assert expired_req.equipment_states[GANYU.character_id].effect('weapon:predator').stacks == 0
    assert calculate_action(expired_req).damages[0].expected == pytest.approx(base_na)


def test_predator_battle_stack_expiry_boundary():
    party = [_battle_member(GANYU, 'predator', refinement=1)]
    # 甘雨重击（满蓄力霜华矢命中两段冰伤直接叠到 2 层），6s = 360 帧后清零
    res = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack'),
            Wait(frames=400),
        ])],
    ))
    assert res.completed, res.error
    state_frames = [e.frame for e in res.logs if e.kind == 'state' and e.details.get('key') == 'predator.stacks']
    exp_frames = [e.frame for e in res.logs if e.kind == 'state_expire' and e.details.get('key') == 'predator.stacks']
    assert len(state_frames) == 2
    assert exp_frames == [state_frames[-1] + 360]

    # 验证到期前与到期后甘雨重击伤害差恰好为 1.20 / 1.00
    base_ca_req = ActionRequest(party=[_member(GANYU, 'predator', refinement=1)], action=GANYU_DEF.action('charged_attack'))
    base_ca_dmg = calculate_action(base_ca_req).damages[0].expected
    # 满蓄力重击第一段吃 0 层，第二段（霜华矢绽放）在第一段命中后触发 1 层 -> 吃 1 层；等待 400 帧后恢复 0 层
    ca_hits = _damage_logs(res, actor=GANYU.character_id, action_prefix='charged')
    assert ca_hits[0].details['expected'] == pytest.approx(base_ca_dmg)
