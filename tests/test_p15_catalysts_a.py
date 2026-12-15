"""P15 法器第二批 A（宗室秘法录、匣里日月、暗巷的酒与诗、嘟嘟可故事集、证誓之明瞳）单元测试。"""
from copy import deepcopy

import pytest
from enka.enums.gi import Element, FightPropType

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HitContext,
    PartyMember,
    Rotation,
    Skill,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.catalog.characters import BARBARA, MONA, YOIMIYA
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.equipment.weapons.dodoco_tales.mechanics import expire_dodoco_tales
from gi_simulator.equipment.weapons.oathsworn_eye.mechanics import expire_oathsworn_eye
from gi_simulator.equipment.weapons.solar_pearl.mechanics import expire_solar_pearl
from gi_simulator.equipment.weapons.wine_and_song.mechanics import expire_wine_and_song
from gi_simulator.extensions.registry import equipment, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.weapons import WeaponBuild
from gi_simulator.skills.mona.definition import DEFINITION as MONA_DEF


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


def _dummy_skill(damage_type='normal', element=Element.HYDRO, *, reaction_damage=None):
    return Skill(
        name='测试命中',
        multiplier=100,
        element=element,
        damage_type=damage_type,
        reaction_damage=reaction_damage,
    )


def _damage_logs(res, *, actor=None, action_prefix=None):
    logs = [e for e in res.logs if e.kind == 'damage']
    if actor is not None:
        logs = [e for e in logs if e.actor == actor]
    if action_prefix is not None:
        logs = [e for e in logs if e.details.get('action', '').startswith(action_prefix)]
    return logs


def _expected_atk_scaled_damage(base_req, base_dmg, index=0, atk_pct=0.0):
    member = base_req.party[index]
    char_base_atk = member.character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
    weapon_base_atk = resolve_weapon_properties(member.weapon)[1]
    base_atk = char_base_atk + weapon_base_atk
    total_atk = resolve_member_stats(base_req, index)['attack']
    return base_dmg * ((total_atk + base_atk * atk_pct) / total_atk)


# ---------------------------------------------------------------------------
# 通用：R1~R5 参数、描述模板校验、passive_summary 与机制 ID
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('key', 'r1_expected', 'r5_expected'),
    [
        ('royalgrimoire', [8.0], [16.0]),
        ('solarpearl', [20.0, 20.0], [40.0, 40.0]),
        ('wineandsong', [14.0, 20.0], [22.0, 40.0]),
        ('dodocotales', [16.0, 8.0], [32.0, 16.0]),
        ('oathsworneye', [24.0], [48.0]),
    ],
)
def test_refinement_parameters_and_description_validation(key, r1_expected, r5_expected):
    reg = equipment()[f'weapon:{key}']
    validator = resolve(reg.passive_validator)
    summary_builder = resolve(reg.summary_builder)
    mechanisms = resolve(reg.mechanisms_loader)
    from gi_simulator.data.weapons import read_weapon_data

    record, *_ = read_weapon_data(key)
    assert validator(record['r1'], 1) == pytest.approx(r1_expected)
    assert validator(record['r5'], 5) == pytest.approx(r5_expected)

    summary = summary_builder(r1_expected)
    assert isinstance(summary, dict)

    expected_ids = {
        'royalgrimoire': {'stacks', 'expiry'},
        'solarpearl': {'skill_burst_dmg', 'normal_dmg', 'expiry'},
        'wineandsong': {'attack', 'expiry'},
        'dodocotales': {'charged_dmg', 'attack', 'expiry'},
        'oathsworneye': {'er', 'expiry'},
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
# 1. 宗室秘法录 royalgrimoire
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'crit_per_stack'), [(1, 8.0), (5, 16.0)])
def test_royalgrimoire_r1_r5_stacks_cap_and_crit_clear(refinement, crit_per_stack):
    party = [_member(MONA, 'royalgrimoire', refinement=refinement)]
    base_req = ActionRequest(action=_dummy_skill(), party=party, caster_index=0, active_index=0)
    base_cr = resolve_member_stats(base_req, 0)['crit_rate']

    # 非暴击命中可叠层（至多 5 层），期间模拟 0.3s 限频结束（这里用按帧战斗或直接构造无冷却状态）
    # 先测试未暴击 1 次后暴击率增加 crit_per_stack，暴击后立即清空
    req = ActionRequest(
        action=_dummy_skill(),
        party=party,
        caster_index=0,
        active_index=0,
        hit_contexts=[HitContext(hit=True, critical=False)],
    )
    res1 = calculate_action(req)
    req2 = apply_action_result(req, res1)
    assert resolve_member_stats(req2, 0)['crit_rate'] == pytest.approx(base_cr + crit_per_stack / 100)

    # 暴击后立即清空层数
    crit_req = req2.model_copy(update={'hit_contexts': [HitContext(hit=True, critical=True)]})
    res_crit = calculate_action(crit_req)
    req_cleared = apply_action_result(crit_req, res_crit)
    assert resolve_member_stats(req_cleared, 0)['crit_rate'] == pytest.approx(base_cr)


def test_royalgrimoire_icd_and_max_stacks_in_battle():
    # 按帧战斗下：expected 模式 hit_context.critical=False，莫娜在 0.3 秒（18 帧）限频内不重复叠层，最多叠到 5 层
    party = [_battle_member(MONA, 'royalgrimoire', refinement=1)]
    rot = Rotation(steps=[ActionCommand(action='normal'), Wait(frames=20)] * 6)
    res = simulate_battle(BattleRequest(
        party=party,
        rotations=[rot],
        damage_mode='expected',
        log_mode='full',
    ))
    dmg_logs = _damage_logs(res, actor=MONA.character_id)
    # 6 次间隔超过 18 帧的未暴击命中后，最后一次命中应达到上限 5 层（+40% 暴击率，即 0.40）
    last_usages = {u['name']: u['values'].get('crit_rate') for u in dmg_logs[-1].details.get('buff_usages', [])}
    assert last_usages['宗室秘法录·专注'] == pytest.approx(0.40)


# ---------------------------------------------------------------------------
# 2. 匣里日月 solarpearl
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'bonus'), [(1, 0.20), (5, 0.40)])
def test_solarpearl_r1_r5_normal_and_skill_burst_mutual_buffs(refinement, bonus):
    party = [
        _member(MONA, 'solarpearl', refinement=refinement),
        _member(YOIMIYA, 'thestringless', refinement=1),
    ]
    base_skill_req = ActionRequest(
        action=_dummy_skill(damage_type='skill'), party=party, caster_index=0, active_index=0,
    )
    base_burst_req = ActionRequest(
        action=_dummy_skill(damage_type='burst'), party=party, caster_index=0, active_index=0,
    )
    base_normal_req = ActionRequest(
        action=_dummy_skill(damage_type='normal'), party=party, caster_index=0, active_index=0,
    )
    base_charged_req = ActionRequest(
        action=_dummy_skill(damage_type='charged'), party=party, caster_index=0, active_index=0,
    )

    base_skill_dmg = calculate_action(base_skill_req).damages[0].expected
    base_burst_dmg = calculate_action(base_burst_req).damages[0].expected
    base_normal_dmg = calculate_action(base_normal_req).damages[0].expected
    base_charged_dmg = calculate_action(base_charged_req).damages[0].expected

    # 1) 普攻未命中不触发
    miss_req = base_normal_req.model_copy(update={'hit_contexts': [HitContext(hit=False)]})
    miss_after = apply_action_result(miss_req, calculate_action(miss_req))
    assert calculate_action(miss_after.model_copy(update={'action': _dummy_skill('skill')})).damages[0].expected == pytest.approx(base_skill_dmg)

    # 2) 后台普攻不触发
    off_req = base_normal_req.model_copy(update={'active_index': 1, 'hit_contexts': [HitContext(hit=True)]})
    off_after = apply_action_result(off_req, calculate_action(off_req))
    assert calculate_action(off_after.model_copy(update={'action': _dummy_skill('skill'), 'active_index': 0})).damages[0].expected == pytest.approx(base_skill_dmg)

    # 3) 前台普攻命中：本次不吃，之后战技与爆发增伤 +bonus，重击不吃
    hit_normal = base_normal_req.model_copy(update={'hit_contexts': [HitContext(hit=True)]})
    res_normal = calculate_action(hit_normal)
    assert res_normal.damages[0].expected == pytest.approx(base_normal_dmg)
    after_normal = apply_action_result(hit_normal, res_normal)

    res_skill = calculate_action(after_normal.model_copy(update={'action': _dummy_skill('skill')}))
    res_burst = calculate_action(after_normal.model_copy(update={'action': _dummy_skill('burst')}))
    res_charged = calculate_action(after_normal.model_copy(update={'action': _dummy_skill('charged')}))

    skill_mult = res_skill.damages[0].breakdown.damage_bonus_multiplier
    burst_mult = res_burst.damages[0].breakdown.damage_bonus_multiplier
    assert res_skill.damages[0].expected == pytest.approx(base_skill_dmg * (skill_mult / (skill_mult - bonus)))
    assert res_burst.damages[0].expected == pytest.approx(base_burst_dmg * (burst_mult / (burst_mult - bonus)))
    assert res_charged.damages[0].expected == pytest.approx(base_charged_dmg)

    # 4) 战技命中：之后普攻增伤 +bonus
    hit_skill = after_normal.model_copy(update={
        'action': _dummy_skill('skill'),
        'hit_contexts': [HitContext(hit=True)],
    })
    after_skill = apply_action_result(hit_skill, calculate_action(hit_skill))
    res_normal2 = calculate_action(after_skill.model_copy(update={'action': _dummy_skill('normal')}))
    normal_mult = res_normal2.damages[0].breakdown.damage_bonus_multiplier
    assert res_normal2.damages[0].expected == pytest.approx(base_normal_dmg * (normal_mult / (normal_mult - bonus)))

    # 5) 显式到期：各自独立到期
    expired1 = expire_solar_pearl(after_skill, MONA.character_id, window='skill_burst_dmg')
    assert calculate_action(expired1.model_copy(update={'action': _dummy_skill('skill')})).damages[0].expected == pytest.approx(base_skill_dmg)
    assert calculate_action(expired1.model_copy(update={'action': _dummy_skill('normal')})).damages[0].expected == pytest.approx(res_normal2.damages[0].expected)

    expired2 = expire_solar_pearl(expired1, MONA.character_id, window='normal_dmg')
    assert calculate_action(expired2.model_copy(update={'action': _dummy_skill('normal')})).damages[0].expected == pytest.approx(base_normal_dmg)


def test_solarpearl_boundary_frames_and_reaction_ignored():
    party = [_battle_member(MONA, 'solarpearl', refinement=1)]

    # 探测 normal 和 skill 的命中帧与结束帧
    probe_n = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='normal'), Wait(frames=30)])],
        damage_mode='expected', log_mode='full',
    ))
    n_hit = _damage_logs(probe_n, action_prefix='normal')[0].frame
    n_end = next(e.frame for e in probe_n.logs if e.kind == 'action_end' and e.actor == MONA.character_id)

    probe_s = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=120)])],
        damage_mode='expected', log_mode='full',
    ))
    s_hit = _damage_logs(probe_s, action_prefix='skill')[0].frame
    s_base_mult = _damage_logs(probe_s, action_prefix='skill')[0].details['breakdown']['damage_bonus_multiplier']

    # 普攻命中在 n_hit，6 秒（360 帧）后：n_hit + 360 仍生效，n_hit + 361 失效
    wait_active = (n_hit + 360) - n_end - s_hit
    res_active = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='normal'), Wait(frames=wait_active), ActionCommand(action='skill'), Wait(frames=120)])],
        damage_mode='expected', log_mode='full',
    ))
    skill_active = _damage_logs(res_active, action_prefix='skill')[0]
    assert skill_active.frame == n_hit + 360
    assert skill_active.details['breakdown']['damage_bonus_multiplier'] == pytest.approx(s_base_mult + 0.20)

    res_expired = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='normal'), Wait(frames=wait_active + 1), ActionCommand(action='skill'), Wait(frames=120)])],
        damage_mode='expected', log_mode='full',
    ))
    skill_expired = _damage_logs(res_expired, action_prefix='skill')[0]
    assert skill_expired.frame == n_hit + 361
    assert skill_expired.details['breakdown']['damage_bonus_multiplier'] == pytest.approx(s_base_mult)

    # 反应伤害（月感电 / 剧变反应）不触发匣里日月
    req = ActionRequest(
        action=_dummy_skill('normal', element=Element.ELECTRO, reaction_damage=Reaction.LUNAR_CHARGED),
        party=[_member(MONA, 'solarpearl', refinement=1)],
        caster_index=0, active_index=0,
    )
    after_react = apply_action_result(req, calculate_action(req))
    base_s = calculate_action(ActionRequest(action=_dummy_skill('skill'), party=[_member(MONA, 'solarpearl', refinement=1)], caster_index=0, active_index=0)).damages[0].expected
    assert calculate_action(after_react.model_copy(update={'action': _dummy_skill('skill')})).damages[0].expected == pytest.approx(base_s)


# ---------------------------------------------------------------------------
# 3. 暗巷的酒与诗 wineandsong
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'atk_pct'), [(1, 0.20), (5, 0.40)])
def test_wineandsong_r1_r5_sprint_and_off_field(refinement, atk_pct):
    party = [
        _member(MONA, 'wineandsong', refinement=refinement),
        _member(YOIMIYA, 'thestringless', refinement=1),
    ]
    base_req = ActionRequest(action=_dummy_skill(), party=party, caster_index=0, active_index=0)
    base_dmg = calculate_action(base_req).damages[0].expected

    # 后台/非冲刺动作不触发
    skill_req = ActionRequest(
        action=MONA_DEF.action('skill'), party=party, caster_index=0, active_index=0,
    )
    after_skill = apply_action_result(skill_req, calculate_action(skill_req))
    assert calculate_action(after_skill.model_copy(update={'action': _dummy_skill()})).damages[0].expected == pytest.approx(base_dmg)

    # 前台 torrent（莫娜替代冲刺「虚实流动」）触发攻击力 +atk_pct
    from gi_simulator.models import SkillAction
    dash_req = ActionRequest(
        action=SkillAction(character_id=MONA.character_id, character_key=MONA.key, key='torrent', level=1),
        party=party, caster_index=0, active_index=0,
    )
    after_dash = apply_action_result(dash_req, calculate_action(dash_req))
    expected = _expected_atk_scaled_damage(base_req, base_dmg, index=0, atk_pct=atk_pct)
    assert calculate_action(after_dash.model_copy(update={'action': _dummy_skill()})).damages[0].expected == pytest.approx(expected)

    # 到期清除
    expired = expire_wine_and_song(after_dash, MONA.character_id)
    assert calculate_action(expired.model_copy(update={'action': _dummy_skill()})).damages[0].expected == pytest.approx(base_dmg)


def test_wineandsong_boundary_frames():
    party = [_battle_member(BARBARA, 'wineandsong', refinement=1)]
    probe_dash = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='dash'), Wait(frames=30)])],
        damage_mode='expected', log_mode='full',
    ))
    dash_end = next(e.frame for e in probe_dash.logs if e.kind == 'action_end' and e.actor == BARBARA.character_id)

    probe_n = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='normal'), Wait(frames=30)])],
        damage_mode='expected', log_mode='full',
    ))
    n_hit = _damage_logs(probe_n, action_prefix='normal')[0].frame
    base_dmg = _damage_logs(probe_n, action_prefix='normal')[0].details['amount']

    # dash 在第 0 帧触发，5s = 300 帧：第 300 帧仍生效，第 301 帧失效
    wait_active = 300 - dash_end - n_hit
    res_active = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='dash'), Wait(frames=wait_active), ActionCommand(action='normal'), Wait(frames=30)])],
        damage_mode='expected', log_mode='full',
    ))
    hit_active = _damage_logs(res_active, action_prefix='normal')[0]
    assert hit_active.frame == 300
    assert '暗巷的酒与诗·变化万端' in [u['name'] for u in hit_active.details.get('buff_usages', [])]

    res_expired = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='dash'), Wait(frames=wait_active + 1), ActionCommand(action='normal'), Wait(frames=30)])],
        damage_mode='expected', log_mode='full',
    ))
    hit_expired = _damage_logs(res_expired, action_prefix='normal')[0]
    assert hit_expired.frame == 301
    assert hit_expired.details['amount'] == pytest.approx(base_dmg)


# ---------------------------------------------------------------------------
# 4. 嘟嘟可故事集 dodocotales
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'charged_bonus', 'atk_pct'), [(1, 0.16, 0.08), (5, 0.32, 0.16)])
def test_dodocotales_r1_r5_normal_and_charged_triggers(refinement, charged_bonus, atk_pct):
    party = [
        _member(MONA, 'dodocotales', refinement=refinement),
        _member(YOIMIYA, 'thestringless', refinement=1),
    ]
    base_normal_req = ActionRequest(action=_dummy_skill('normal'), party=party, caster_index=0, active_index=0)
    base_charged_req = ActionRequest(action=_dummy_skill('charged'), party=party, caster_index=0, active_index=0)
    base_skill_req = ActionRequest(action=_dummy_skill('skill'), party=party, caster_index=0, active_index=0)

    base_normal_dmg = calculate_action(base_normal_req).damages[0].expected
    base_charged_dmg = calculate_action(base_charged_req).damages[0].expected
    base_skill_dmg = calculate_action(base_skill_req).damages[0].expected

    # 1) 后台普攻不触发
    off_req = base_normal_req.model_copy(update={'active_index': 1, 'hit_contexts': [HitContext(hit=True)]})
    off_after = apply_action_result(off_req, calculate_action(off_req))
    assert calculate_action(off_after.model_copy(update={'action': _dummy_skill('charged'), 'active_index': 0})).damages[0].expected == pytest.approx(base_charged_dmg)

    # 2) 前台普攻命中：重击增伤 +charged_bonus，战技不吃
    hit_normal = base_normal_req.model_copy(update={'hit_contexts': [HitContext(hit=True)]})
    after_normal = apply_action_result(hit_normal, calculate_action(hit_normal))
    res_charged = calculate_action(after_normal.model_copy(update={'action': _dummy_skill('charged')}))
    charged_mult = res_charged.damages[0].breakdown.damage_bonus_multiplier
    assert res_charged.damages[0].expected == pytest.approx(base_charged_dmg * (charged_mult / (charged_mult - charged_bonus)))
    assert calculate_action(after_normal.model_copy(update={'action': _dummy_skill('skill')})).damages[0].expected == pytest.approx(base_skill_dmg)

    # 3) 前台重击命中：本次吃重击增伤（不吃自己触发的攻击力），之后攻击力提升 +atk_pct
    hit_charged = after_normal.model_copy(update={
        'action': _dummy_skill('charged'),
        'hit_contexts': [HitContext(hit=True)],
    })
    res_hit_charged = calculate_action(hit_charged)
    assert res_hit_charged.damages[0].expected == pytest.approx(res_charged.damages[0].expected)
    after_charged = apply_action_result(hit_charged, res_hit_charged)

    expected_normal_with_atk = _expected_atk_scaled_damage(base_normal_req, base_normal_dmg, index=0, atk_pct=atk_pct)
    assert calculate_action(after_charged.model_copy(update={'action': _dummy_skill('normal')})).damages[0].expected == pytest.approx(expected_normal_with_atk)

    # 4) 到期清除
    ex1 = expire_dodoco_tales(after_charged, MONA.character_id, window='charged_dmg')
    ex2 = expire_dodoco_tales(ex1, MONA.character_id, window='attack')
    assert calculate_action(ex2.model_copy(update={'action': _dummy_skill('charged')})).damages[0].expected == pytest.approx(base_charged_dmg)
    assert calculate_action(ex2.model_copy(update={'action': _dummy_skill('normal')})).damages[0].expected == pytest.approx(base_normal_dmg)


def test_dodocotales_boundary_frames():
    party = [_battle_member(MONA, 'dodocotales', refinement=1)]
    probe_n = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='normal'), Wait(frames=30)])],
        damage_mode='expected', log_mode='full',
    ))
    n_hit = _damage_logs(probe_n, action_prefix='normal')[0].frame
    n_end = next(e.frame for e in probe_n.logs if e.kind == 'action_end' and e.actor == MONA.character_id)

    probe_c = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='charged_attack'), Wait(frames=50)])],
        damage_mode='expected', log_mode='full',
    ))
    c_hit = _damage_logs(probe_c, action_prefix='charged_attack')[0].frame
    c_base_mult = _damage_logs(probe_c, action_prefix='charged_attack')[0].details['breakdown']['damage_bonus_multiplier']

    wait_active = (n_hit + 360) - n_end - c_hit
    res_active = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='normal'), Wait(frames=wait_active), ActionCommand(action='charged_attack'), Wait(frames=50)])],
        damage_mode='expected', log_mode='full',
    ))
    c_active = _damage_logs(res_active, action_prefix='charged_attack')[0]
    assert c_active.frame == n_hit + 360
    assert c_active.details['breakdown']['damage_bonus_multiplier'] == pytest.approx(c_base_mult + 0.16)

    res_expired = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='normal'), Wait(frames=wait_active + 1), ActionCommand(action='charged_attack'), Wait(frames=50)])],
        damage_mode='expected', log_mode='full',
    ))
    c_expired = _damage_logs(res_expired, action_prefix='charged_attack')[0]
    assert c_expired.frame == n_hit + 361
    assert c_expired.details['breakdown']['damage_bonus_multiplier'] == pytest.approx(c_base_mult)


# ---------------------------------------------------------------------------
# 5. 证誓之明瞳 oathsworneye
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'er_bonus'), [(1, 0.24), (5, 0.48)])
def test_oathsworneye_r1_r5_skill_cast_and_off_field(refinement, er_bonus):
    party = [
        _member(MONA, 'oathsworneye', refinement=refinement),
        _member(YOIMIYA, 'thestringless', refinement=1),
    ]
    base_req = ActionRequest(action=_dummy_skill(), party=party, caster_index=0, active_index=0)
    base_er = resolve_member_stats(base_req, 0)['energy_recharge']

    # 后台施放战技不触发
    off_skill = ActionRequest(action=MONA_DEF.action('skill'), party=party, caster_index=0, active_index=1)
    off_after = apply_action_result(off_skill, calculate_action(off_skill))
    assert resolve_member_stats(off_after, 0)['energy_recharge'] == pytest.approx(base_er)

    # 爆发不触发
    burst_req = ActionRequest(action=MONA_DEF.action('burst'), party=party, caster_index=0, active_index=0)
    after_burst = apply_action_result(burst_req, calculate_action(burst_req))
    assert resolve_member_stats(after_burst, 0)['energy_recharge'] == pytest.approx(base_er)

    # 前台施放战技触发元素充能效率提升
    skill_req = ActionRequest(action=MONA_DEF.action('skill'), party=party, caster_index=0, active_index=0)
    after_skill = apply_action_result(skill_req, calculate_action(skill_req))
    assert resolve_member_stats(after_skill, 0)['energy_recharge'] == pytest.approx(base_er + er_bonus)

    # 到期清除
    expired = expire_oathsworn_eye(after_skill, MONA.character_id)
    assert resolve_member_stats(expired, 0)['energy_recharge'] == pytest.approx(base_er)


def test_oathsworneye_boundary_frames():
    # 利用莫娜突破四（充能效率的 20% 转化为水元素伤害加成）验证战技后第 600 帧仍生效、第 601 帧失效
    party = [_battle_member(MONA, 'oathsworneye', refinement=1)]
    probe_s = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='skill')])],
        damage_mode='expected', log_mode='full',
    ))
    s_end = next(e.frame for e in probe_s.logs if e.kind == 'action_end' and e.actor == MONA.character_id)

    probe_n = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='normal'), Wait(frames=30)])],
        damage_mode='expected', log_mode='full',
    ))
    n_hit = _damage_logs(probe_n, action_prefix='normal')[0].frame
    n_base_mult = _damage_logs(probe_n, action_prefix='normal')[0].details['breakdown']['damage_bonus_multiplier']

    wait_active = 600 - s_end - n_hit
    res_active = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=wait_active), ActionCommand(action='normal'), Wait(frames=30)])],
        damage_mode='expected', log_mode='full',
    ))
    hit_active = _damage_logs(res_active, action_prefix='normal')[0]
    assert hit_active.frame == 600
    # 24% ER * 0.20 = 4.8% = 0.048 水伤加成
    assert hit_active.details['breakdown']['damage_bonus_multiplier'] == pytest.approx(n_base_mult + 0.048)

    res_expired = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=wait_active + 1), ActionCommand(action='normal'), Wait(frames=30)])],
        damage_mode='expected', log_mode='full',
    ))
    hit_expired = _damage_logs(res_expired, action_prefix='normal')[0]
    assert hit_expired.frame == 601
    assert hit_expired.details['breakdown']['damage_bonus_multiplier'] == pytest.approx(n_base_mult)
