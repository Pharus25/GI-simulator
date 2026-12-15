"""P15 弓第四批 A（缀花之翎、冷寂迸音、罗网勾针、虹蛇的雨弦、霜雪誓约）单元测试。"""
from copy import deepcopy

import pytest
from enka.enums.gi import Element, FightPropType

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Reaction,
    ReactionEvent,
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
from gi_simulator.catalog.characters import (
    AMBER,
    COLUMBINA,
    FISCHL,
    JAHODA,
    KEQING,
    TARTAGLIA,
    XIANGLING,
    YOIMIYA,
)
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.runtime import on_event, party_dispatch
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.extensions.registry import equipment, resolve
from gi_simulator.models.actions import HitContext
from gi_simulator.models.weapons import WeaponBuild
from gi_simulator.skills.amber.definition import DEFINITION as AMBER_DEF
from gi_simulator.skills.tartaglia.models import TartagliaState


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
        ('flowerwreathedfeathers', [6.0], [12.0]),
        ('sequenceofsolitude', [40.0], [80.0]),
        ('snarehook', [60.0, 60.0], [120.0, 120.0]),
        ('rainbowserpentsrainbow', [28.0], [56.0]),
        ('covenantoffrostandsnow', [120.0], [240.0]),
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
        'flowerwreathedfeathers': {'aim_stack', 'leave_aim'},
        'sequenceofsolitude': {'proc', 'expiry'},
        'snarehook': {'reaction_em', 'expiry'},
        'rainbowserpentsrainbow': {'off_field_atk', 'expiry'},
        'covenantoffrostandsnow': {'skill_em', 'expiry'},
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
# 1. 缀花之翎 flowerwreathedfeathers
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'per_stack'), [(1, 0.06), (5, 0.12)])
def test_flowerwreathedfeathers_r1_r5_stacking_cap_and_non_charged(refinement, per_stack):
    party = [_member(AMBER, 'flowerwreathedfeathers', refinement=refinement)]
    charged_skill = AMBER_DEF.damage('charged_attack', 10)
    normal_skill = AMBER_DEF.damage('normal_attack_1', 10)

    # 普攻不叠层、不吃重击增伤
    req_norm = ActionRequest(party=party, caster_index=0, action=normal_skill)
    res_norm = calculate_action(req_norm)
    assert res_norm.equipment_states == {}
    assert res_norm.applied_effects == []

    # 显式动作：第 1 次重击叠至 1 层，立刻再打第 2 次（30 帧间隔未解除）仍为 1 层
    req = ActionRequest(party=party, caster_index=0, action=charged_skill)
    res1 = calculate_action(req)
    dmg_1 = res1.damages[0].expected
    base_charged_dmg = dmg_1 / (1.0 + per_stack)

    req_next = apply_action_result(req, res1)
    res_in_icd = calculate_action(req_next)
    assert res_in_icd.damages[0].expected == pytest.approx(dmg_1)

    # 在按帧战斗中连续 7 次瞄准（每次间隔 >30 帧），验证最多 6 层
    battle_res = simulate_battle(BattleRequest(
        party=[_battle_member(AMBER, 'flowerwreathedfeathers', refinement=refinement)],
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='charged_attack'),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    charged_logs = _damage_logs(battle_res, actor=AMBER.character_id, action_prefix='charged_attack')
    assert len(charged_logs) == 7
    assert charged_logs[0].details['expected'] == pytest.approx(base_charged_dmg * (1.0 + per_stack))
    assert charged_logs[5].details['expected'] == pytest.approx(base_charged_dmg * (1.0 + 6 * per_stack))
    assert charged_logs[6].details['expected'] == pytest.approx(base_charged_dmg * (1.0 + 6 * per_stack))


def test_flowerwreathedfeathers_tartaglia_melee_excluded_and_off_field_ignored():
    party = [
        _member(TARTAGLIA, 'flowerwreathedfeathers', refinement=1),
        _member(AMBER, 'flowerwreathedfeathers', refinement=1),
    ]
    melee_req = ActionRequest(
        party=party,
        caster_index=0,
        action=Skill(name='近战重击', element=Element.HYDRO, multiplier=100, damage_type='charged'),
        character_states={TARTAGLIA.character_id: TartagliaState(melee=True)},
    )
    melee_res = calculate_action(melee_req)
    assert melee_res.equipment_states == {}

    # 后台重击不触发
    off_req = ActionRequest(
        party=party,
        caster_index=1,
        active_index=0,
        action=AMBER_DEF.damage('charged_attack', 10),
    )
    off_res = calculate_action(off_req)
    assert off_res.equipment_states == {}


def test_flowerwreathedfeathers_leave_aim_600_frame_boundaries():
    party = [_battle_member(AMBER, 'flowerwreathedfeathers', refinement=1)]
    # 动画自然结束帧 = first_end，离开瞄准倒计时 600 帧在 first_end + 600 帧清零：
    # - Wait(599) 后接 charged_attack：在 first_end + 599 帧开始瞄准，尚未清零，叠到第 2 层
    # - Wait(600) 后接 charged_attack：在 first_end + 600 帧先清零为 0，再开始瞄准变成 1 层
    res_keep = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack'),
            Wait(frames=599),
            ActionCommand(action='charged_attack'),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    logs_keep = _damage_logs(res_keep, actor=AMBER.character_id, action_prefix='charged_attack')
    assert len(logs_keep) == 2
    base_dmg = logs_keep[0].details['expected'] / 1.06
    assert logs_keep[1].details['expected'] == pytest.approx(base_dmg * 1.12)

    res_clear = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack'),
            Wait(frames=600),
            ActionCommand(action='charged_attack'),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    logs_clear = _damage_logs(res_clear, actor=AMBER.character_id, action_prefix='charged_attack')
    assert len(logs_clear) == 2
    assert logs_clear[1].details['expected'] == pytest.approx(base_dmg * 1.06)


# ---------------------------------------------------------------------------
# 2. 冷寂迸音 sequenceofsolitude
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'hp_ratio'), [(1, 0.4), (5, 0.8)])
def test_sequenceofsolitude_r1_r5_proc_and_non_triggers(refinement, hp_ratio):
    party = [
        _battle_member(YOIMIYA, 'sequenceofsolitude', refinement=refinement),
        _battle_member(XIANGLING, 'favoniuslance', refinement=1),
    ]
    res = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='normal'),
            Wait(frames=10),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    normal_logs = _damage_logs(res, actor=YOIMIYA.character_id, action_prefix='normal')
    proc_logs = _damage_logs(res, actor=YOIMIYA.character_id, skill_contains='静发')
    assert len(proc_logs) == 1
    assert proc_logs[0].frame == normal_logs[0].frame + 1

    req = ActionRequest(
        party=[_member(YOIMIYA, 'sequenceofsolitude', refinement=refinement), _member(XIANGLING, 'favoniuslance', 1)],
        caster_index=0,
        action=Skill(name='静发独立校验', scaling_stat='hp', multiplier=hp_ratio * 100, element=Element.NONE),
    )
    expected_proc = calculate_action(req).damages[0].expected
    assert proc_logs[0].details['expected'] == pytest.approx(expected_proc)

    # 未命中不触发
    res_miss = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='normal', hit=False),
            Wait(frames=10),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    assert _damage_logs(res_miss, skill_contains='静发') == []

    # 后台发生反应不触发；在场超绽放/烈绽放不触发
    req_off = ActionRequest(
        party=[_member(YOIMIYA, 'sequenceofsolitude', refinement=refinement), _member(XIANGLING, 'favoniuslance', 1)],
        caster_index=1,
        active_index=1,
        action=Skill(name='切人后', element=Element.PYRO, multiplier=100),
    )
    res_off_react = party_dispatch(
        req_off,
        'on_reaction_damage',
        ReactionEvent(
            source_id=YOIMIYA.character_id,
            reaction=Reaction.OVERLOADED,
            elements=(Element.PYRO, Element.ELECTRO),
        ),
    )
    assert res_off_react.state_changes == []

    req_on = ActionRequest(
        party=[_member(YOIMIYA, 'sequenceofsolitude', refinement=refinement), _member(XIANGLING, 'favoniuslance', 1)],
        caster_index=0,
        active_index=0,
        action=Skill(name='在场', element=Element.PYRO, multiplier=100),
    )
    res_hb = party_dispatch(
        req_on,
        'on_reaction_damage',
        ReactionEvent(
            source_id=YOIMIYA.character_id,
            reaction=Reaction.HYPERBLOOM,
            elements=(Element.DENDRO, Element.HYDRO, Element.ELECTRO),
        ),
    )
    assert res_hb.state_changes == []


def test_sequenceofsolitude_15s_cooldown_boundary():
    party = [_battle_member(YOIMIYA, 'sequenceofsolitude', refinement=1)]
    probe = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[ActionCommand(action='charged_attack'), Wait(frames=10)])],
        damage_mode='expected',
        log_mode='full',
    ))
    first_hit = _damage_logs(probe, action_prefix='charged_attack')[0].frame
    first_end = next(e.frame for e in probe.logs if e.kind == 'action_end' and e.actor == YOIMIYA.character_id)

    # 第 first_hit + 900 帧仍在冷却（不触发第 2 次）
    res_in_cd = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack'),
            Wait(frames=(first_hit + 900) - first_end - first_hit),
            ActionCommand(action='charged_attack'),
            Wait(frames=10),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    assert _damage_logs(res_in_cd, action_prefix='charged_attack')[1].frame == first_hit + 900
    assert len(_damage_logs(res_in_cd, skill_contains='静发')) == 1

    # 第 first_hit + 901 帧冷却就绪（触发第 2 次）
    res_ready = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='charged_attack'),
            Wait(frames=(first_hit + 901) - first_end - first_hit),
            ActionCommand(action='charged_attack'),
            Wait(frames=10),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    assert _damage_logs(res_ready, action_prefix='charged_attack')[1].frame == first_hit + 901
    assert len(_damage_logs(res_ready, skill_contains='静发')) == 2


# ---------------------------------------------------------------------------
# 3. 罗网勾针 snarehook
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'em_val'), [(1, 60.0), (5, 120.0)])
def test_snarehook_r1_r5_off_field_moonsign_and_exclusions(refinement, em_val):
    # 1) 非满辉（仅 1 个月兆角色）后台触发感电：只加 em_val
    party_nascent = [
        _member(KEQING, 'mistsplitterreforged', 1),
        _member(JAHODA, 'snarehook', refinement=refinement),
    ]
    req_nascent = ActionRequest(
        party=party_nascent,
        caster_index=0,
        active_index=0,
        action=Skill(name='placeholder', element=Element.ELECTRO, multiplier=100),
    )
    base_em = resolve_member_stats(req_nascent, 1)['elemental_mastery']

    # 超绽放、烈绽放、持续燃烧跳伤不触发
    for excluded in (
        ReactionEvent(source_id=JAHODA.character_id, reaction=Reaction.HYPERBLOOM, elements=(Element.DENDRO, Element.HYDRO, Element.ELECTRO)),
        ReactionEvent(source_id=JAHODA.character_id, reaction=Reaction.BURGEON, elements=(Element.DENDRO, Element.HYDRO, Element.PYRO)),
        ReactionEvent(source_id=JAHODA.character_id, reaction=Reaction.BURNING, elements=(Element.DENDRO, Element.PYRO), ongoing=True),
    ):
        res_ex = on_event(req_nascent, excluded)
        assert res_ex.state_changes == []

    # 后台触发感电：生效
    res_react = calculate_action(req_nascent.model_copy(update={
        'combat_events': [ReactionEvent(source_id=JAHODA.character_id, reaction=Reaction.ELECTRO_CHARGED, elements=(Element.HYDRO, Element.ELECTRO))],
    }))
    req_after = apply_action_result(req_nascent, res_react)
    assert resolve_member_stats(req_after, 1)['elemental_mastery'] == pytest.approx(base_em + em_val)

    # 2) 月兆·满辉（2 个月兆角色：COLUMBINA + JAHODA）：额外 +em_val（共 2 * em_val）
    party_ascendant = [
        _member(COLUMBINA, 'nocturnescurtaincall', 1),
        _member(JAHODA, 'snarehook', refinement=refinement),
    ]
    req_asc = ActionRequest(
        party=party_ascendant,
        caster_index=0,
        active_index=0,
        action=Skill(name='placeholder', element=Element.HYDRO, multiplier=100),
    )
    base_em_asc = resolve_member_stats(req_asc, 1)['elemental_mastery']
    res_asc = calculate_action(req_asc.model_copy(update={
        'combat_events': [ReactionEvent(source_id=JAHODA.character_id, reaction=Reaction.SWIRL, elements=(Element.ANEMO, Element.HYDRO))],
    }))
    req_asc_after = apply_action_result(req_asc, res_asc)
    assert resolve_member_stats(req_asc_after, 1)['elemental_mastery'] == pytest.approx(base_em_asc + 2.0 * em_val)


def test_snarehook_12s_boundary():
    party = [
        _battle_member(YOIMIYA, 'snarehook', refinement=1),
        _battle_member(COLUMBINA, 'nocturnescurtaincall', 1),
    ]
    res = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            Swap(actor='columbina'),
            ActionCommand(action='skill'),
            Wait(frames=60),
            Swap(actor='yoimiya'),
            ActionCommand(action='charged_attack'),
            Wait(frames=800),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    react_frame = max(
        e.frame for e in res.logs
        if e.kind == 'reaction' and e.actor == YOIMIYA.character_id
    )
    expire_frame = next(
        e.frame for e in res.logs
        if e.kind == 'state_expire' and e.details.get('key') == 'snarehook.em'
    )
    assert expire_frame == react_frame + 721


# ---------------------------------------------------------------------------
# 4. 虹蛇的雨弦 rainbowserpentsrainbow
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'atk_pct'), [(1, 0.28), (5, 0.56)])
def test_rainbowserpentsrainbow_r1_r5_off_field_and_on_field_exclusion(refinement, atk_pct):
    party = [
        _member(FISCHL, 'rainbowserpentsrainbow', refinement=refinement),
        _member(KEQING, 'mistsplitterreforged', 1),
    ]
    oz_skill = Skill(name='奥兹', element=Element.ELECTRO, multiplier=100, damage_type='skill')

    # 1) 在场命中不触发
    req_on = ActionRequest(party=party, caster_index=0, active_index=0, action=oz_skill)
    res_on = calculate_action(req_on)
    assert res_on.equipment_states == {}

    # 2) 后台未命中不触发
    req_miss = ActionRequest(
        party=party, caster_index=0, active_index=1, action=oz_skill,
        hit_contexts=[HitContext(hit=False)],
    )
    res_miss = calculate_action(req_miss)
    assert res_miss.equipment_states == {}

    # 3) 后台命中触发，下一次命中吃到攻击力加成
    req_off = ActionRequest(party=party, caster_index=0, active_index=1, action=oz_skill)
    res_off_1 = calculate_action(req_off)
    assert res_off_1.equipment_states[FISCHL.character_id].effect('weapon:rainbowserpentsrainbow').active is True

    req_off_2 = apply_action_result(req_off, res_off_1)
    res_off_2 = calculate_action(req_off_2)
    assert res_off_2.damages[0].expected == pytest.approx(
        _expected_atk_scaled_damage(req_off, res_off_1.damages[0].expected, index=0, atk_pct=atk_pct)
    )


def test_rainbowserpentsrainbow_8s_boundary():
    party = [
        _battle_member(FISCHL, 'rainbowserpentsrainbow', refinement=1),
        _battle_member(KEQING, 'mistsplitterreforged', 1),
    ]
    res = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='keqing'),
            Wait(frames=120),
            Swap(actor='fischl'),
            Wait(frames=600),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    swap_out = next(e.frame for e in res.logs if e.kind == 'swap' and e.actor == KEQING.character_id)
    swap_back = next(e.frame for e in res.logs if e.kind == 'swap' and e.actor == FISCHL.character_id)
    off_field_hits = [
        e.frame for e in _damage_logs(res, actor=FISCHL.character_id)
        if swap_out <= e.frame < swap_back
    ]
    expire_frame = next(
        e.frame for e in res.logs
        if e.kind == 'state_expire' and e.details.get('key') == 'rainbowserpentsrainbow.atk'
    )
    assert expire_frame == off_field_hits[-1] + 481


# ---------------------------------------------------------------------------
# 5. 霜雪誓约 covenantoffrostandsnow
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'em_val'), [(1, 120.0), (5, 240.0)])
def test_covenantoffrostandsnow_r1_r5_skill_cast_and_non_triggers(refinement, em_val):
    party = [
        _member(YOIMIYA, 'covenantoffrostandsnow', refinement=refinement),
        _member(FISCHL, 'favoniuswarbow', 1),
    ]
    # 1) 后台施放不触发
    req_off = ActionRequest(
        party=party, caster_index=0, active_index=1,
        action=Skill(name='战技', element=Element.PYRO, multiplier=100, damage_type='skill'),
        cast_type='skill',
    )
    assert calculate_action(req_off).equipment_states == {}

    # 2) 在场元素爆发不触发
    req_burst = ActionRequest(
        party=party, caster_index=0, active_index=0,
        action=Skill(name='爆发', element=Element.PYRO, multiplier=100, damage_type='burst'),
        cast_type='burst',
    )
    assert calculate_action(req_burst).equipment_states == {}

    # 3) 在场元素战技施放触发，增加元素精通
    req_skill = ActionRequest(
        party=party, caster_index=0, active_index=0,
        action=Skill(name='战技', element=Element.PYRO, multiplier=100, damage_type='skill'),
        cast_type='skill',
    )
    base_em = resolve_member_stats(req_skill, 0)['elemental_mastery']
    res_skill = calculate_action(req_skill)
    req_after = apply_action_result(req_skill, res_skill)
    assert res_skill.equipment_states[YOIMIYA.character_id].effect('weapon:covenantoffrostandsnow').active is True
    assert resolve_member_stats(req_after, 0)['elemental_mastery'] == pytest.approx(base_em + em_val)


def test_covenantoffrostandsnow_12s_boundary():
    party = [_battle_member(YOIMIYA, 'covenantoffrostandsnow', refinement=1)]
    res = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=800),
        ])],
        damage_mode='expected',
        log_mode='full',
    ))
    cast_frame = next(e.frame for e in res.logs if e.kind == 'action_start' and e.details.get('action') == 'skill')
    expire_frame = next(
        e.frame for e in res.logs
        if e.kind == 'state_expire' and e.details.get('key') == 'covenantoffrostandsnow.em'
    )
    assert expire_frame == cast_frame + 721
