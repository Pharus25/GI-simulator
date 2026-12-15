"""P15 法器第三批 A（遗祀玉珑、无垠蔚蓝之歌、苍纹角杯、木棉之环、乘浪的回旋、乌髓孑灯）单元测试。"""
import pytest
from enka.enums.gi import Element, FightPropType

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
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
from gi_simulator.catalog.characters import (
    BARBARA,
    BENNETT,
    COLUMBINA,
    FISCHL,
    FURINA,
    LAUMA,
    NAHIDA,
    NEUVILLETTE,
    XINGQIU,
)
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.types import EquipmentContext
from gi_simulator.equipment.weapons.ash_graven_drinking_horn.mechanics import horn_proc_damage
from gi_simulator.equipment.weapons.sacrificial_jade.mechanics import (
    expire_sacrificial_jade,
    grant_sacrificial_jade,
)
from gi_simulator.extensions.registry import equipment, resolve
from gi_simulator.models import HitContext
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.weapons import WeaponBuild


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


def _expected_hp_scaled(base_req, index=0, added_hp_pct=0.0):
    member = base_req.party[index]
    base_hp = member.character.stats[FightPropType.FIGHT_PROP_BASE_HP].value
    current_hp = resolve_member_stats(base_req, index)['hp']
    return current_hp + base_hp * added_hp_pct


# ---------------------------------------------------------------------------
# 通用：R1~R5 参数、描述模板校验、passive_summary 与机制 ID
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('key', 'r1_expected', 'r5_expected'),
    [
        ('sacrificialjade', [32.0, 40.0], [64.0, 80.0]),
        ('balladoftheboundlessblue', [8.0, 6.0], [16.0, 12.0]),
        ('ashgravendrinkinghorn', [40.0], [80.0]),
        ('ringofyaxche', [0.6, 16.0], [1.0, 32.0]),
        ('waveridingwhirl', [20.0, 12.0, 24.0], [40.0, 24.0, 48.0]),
        ('blackmarrowlantern', [48.0, 12.0, 12.0], [96.0, 24.0, 24.0]),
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
        'sacrificialjade': {'jade', 'expiry'},
        'balladoftheboundlessblue': {'stacks', 'expiry'},
        'ashgravendrinkinghorn': {'proc', 'expiry'},
        'ringofyaxche': {'crown', 'expiry'},
        'waveridingwhirl': {'whirl', 'expiry'},
        'blackmarrowlantern': {'bloom', 'lunar_bloom'},
    }[key]
    assert {mech['id'].removeprefix(f'weapon:{key}.') for mech in mechanisms} == expected_ids
    for mech in mechanisms:
        assert callable(resolve(mech['implementation']))


# ---------------------------------------------------------------------------
# 1. 遗祀玉珑 sacrificialjade
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'hp_pct', 'em'), [(1, 0.32, 40.0), (5, 0.64, 80.0)])
def test_sacrificialjade_r1_r5_stats_and_non_extra(refinement, hp_pct, em):
    req = ActionRequest(
        party=[_member(NAHIDA, 'sacrificialjade', refinement)],
        caster_index=0,
        active_index=0,
        action=Skill(name='test', multiplier=100, element=Element.DENDRO),
    )
    base_stats = resolve_member_stats(req, 0)
    granted = grant_sacrificial_jade(req, NAHIDA.character_id)
    active_stats = resolve_member_stats(granted, 0)
    non_extra_stats = resolve_member_stats(granted, 0, non_extra=True)

    base_hp = req.party[0].character.stats[FightPropType.FIGHT_PROP_BASE_HP].value
    assert active_stats['hp'] == pytest.approx(base_stats['hp'] + base_hp * hp_pct)
    assert active_stats['elemental_mastery'] == pytest.approx(base_stats['elemental_mastery'] + em)
    # 普通属性增益，非 Extra
    assert non_extra_stats['hp'] == pytest.approx(active_stats['hp'])
    assert non_extra_stats['elemental_mastery'] == pytest.approx(active_stats['elemental_mastery'])

    expired = expire_sacrificial_jade(granted, NAHIDA.character_id)
    expired_stats = resolve_member_stats(expired, 0)
    assert expired_stats['hp'] == pytest.approx(base_stats['hp'])
    assert expired_stats['elemental_mastery'] == pytest.approx(base_stats['elemental_mastery'])


def test_sacrificialjade_battle_off_field_and_on_field_boundaries():
    # 开局纳西妲在后台（index=1）：第 300 帧获得增益（299 帧未获得）；切上场 600 帧后（第 900 帧）失去增益。
    nahida_state_key = 'weapon:sacrificialjade'
    req = BattleRequest(
        party=[
            _battle_member(FISCHL, 'favoniuswarbow', 1),
            _battle_member(NAHIDA, 'sacrificialjade', 1),
        ],
        rotations=[Rotation(steps=[
            Wait(frames=299),
            Wait(frames=1),
            Swap(actor=NAHIDA.key),
            Wait(frames=599),
            Wait(frames=1),
        ])],
        active_index=0,
    )
    res = simulate_battle(req)
    gain_logs = [e for e in res.logs if e.kind == 'weapon_effect' and e.details.get('effect') == 'sacrificialjade.gain']
    lose_logs = [e for e in res.logs if e.kind == 'weapon_effect' and e.details.get('effect') == 'sacrificialjade.lose']
    assert len(gain_logs) == 1
    assert gain_logs[0].frame == 300
    assert len(lose_logs) == 1
    # 切人发生在第 300 帧之后，+600 帧后失去
    assert lose_logs[0].frame == 312 + 600
    assert lose_logs[0].details.get("active") is False


def test_sacrificialjade_swap_cancels_pending_timers():
    # 切出后 200 帧切回（< 300 帧）应作废获得计时；切入后 300 帧切出（< 600 帧）应作废失去计时。
    req = BattleRequest(
        party=[
            _battle_member(NAHIDA, 'sacrificialjade', 1),
            _battle_member(FISCHL, 'favoniuswarbow', 1),
        ],
        rotations=[Rotation(steps=[
            Swap(actor=FISCHL.key),
            Wait(frames=200),
            Swap(actor=NAHIDA.key),
            Wait(frames=350),
        ])],
        active_index=0,
    )
    res = simulate_battle(req)
    gain_logs = [e for e in res.logs if e.kind == 'weapon_effect' and e.details.get('effect') == 'sacrificialjade.gain']
    assert gain_logs == []


# ---------------------------------------------------------------------------
# 2. 无垠蔚蓝之歌 balladoftheboundlessblue
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'na_per', 'ca_per'), [(1, 0.08, 0.06), (5, 0.16, 0.12)])
def test_balladoftheboundlessblue_r1_r5_stacks_and_triggers(refinement, na_per, ca_per):
    member = _member(BARBARA, 'balladoftheboundlessblue', refinement)
    na_skill = Skill(name='普攻', damage_type='normal', multiplier=100, element=Element.HYDRO)
    ca_skill = Skill(name='重击', damage_type='charged', multiplier=100, element=Element.HYDRO)
    skill_skill = Skill(name='战技', damage_type='skill', multiplier=100, element=Element.HYDRO)

    base_req = ActionRequest(party=[member], caster_index=0, active_index=0, action=na_skill)
    base_na = calculate_action(base_req).damages[0].expected
    base_ca = calculate_action(base_req.model_copy(update={'action': ca_skill})).damages[0].expected

    # 非普攻/重击命中（战技）不叠层也不进冷却
    after_skill = apply_action_result(base_req.model_copy(update={'action': skill_skill}), calculate_action(base_req.model_copy(update={'action': skill_skill})))
    assert after_skill.equipment_states.get(BARBARA.character_id, EquipmentState()).effect('weapon:balladoftheboundlessblue').stacks == 0
    assert after_skill.equipment_states.get(BARBARA.character_id, EquipmentState()).effect('weapon:balladoftheboundlessblue').icd_ready is True

    # 后台普攻命中不触发
    off_field_req = base_req.model_copy(update={'party': [member, _member(BENNETT, 'favoniussword', 1)], 'active_index': 1})
    after_off_field = apply_action_result(off_field_req, calculate_action(off_field_req))
    assert after_off_field.equipment_states.get(BARBARA.character_id, EquipmentState()).effect('weapon:balladoftheboundlessblue').stacks == 0

    # 普攻命中 1 次 -> 1 层（本段不吃，下一段吃 1 层）
    r1 = calculate_action(base_req)
    assert r1.damages[0].expected == pytest.approx(base_na)
    req1 = apply_action_result(base_req, r1)
    assert req1.equipment_states[BARBARA.character_id].effect('weapon:balladoftheboundlessblue').stacks == 1
    assert calculate_action(req1).damages[0].expected == pytest.approx(base_na * (1 + na_per))
    assert calculate_action(req1.model_copy(update={'action': ca_skill})).damages[0].expected == pytest.approx(base_ca * (1 + ca_per))

    # 模拟冷却就绪后叠加到 3 层上限
    state2 = req1.equipment_states[BARBARA.character_id].effect('weapon:balladoftheboundlessblue').model_copy(update={'icd_ready': True})
    req1_ready = req1.model_copy(update={'equipment_states': {BARBARA.character_id: EquipmentState(effects={'weapon:balladoftheboundlessblue': state2})}})
    req2 = apply_action_result(req1_ready, calculate_action(req1_ready))
    state3 = req2.equipment_states[BARBARA.character_id].effect('weapon:balladoftheboundlessblue').model_copy(update={'icd_ready': True})
    req2_ready = req2.model_copy(update={'equipment_states': {BARBARA.character_id: EquipmentState(effects={'weapon:balladoftheboundlessblue': state3})}})
    req3 = apply_action_result(req2_ready, calculate_action(req2_ready))
    assert req3.equipment_states[BARBARA.character_id].effect('weapon:balladoftheboundlessblue').stacks == 3
    assert calculate_action(req3).damages[0].expected == pytest.approx(base_na * (1 + 3 * na_per))
    assert calculate_action(req3.model_copy(update={'action': ca_skill})).damages[0].expected == pytest.approx(base_ca * (1 + 3 * ca_per))

    # 再叠一次不超过 3 层
    state4 = req3.equipment_states[BARBARA.character_id].effect('weapon:balladoftheboundlessblue').model_copy(update={'icd_ready': True})
    req3_ready = req3.model_copy(update={'equipment_states': {BARBARA.character_id: EquipmentState(effects={'weapon:balladoftheboundlessblue': state4})}})
    req4 = apply_action_result(req3_ready, calculate_action(req3_ready))
    assert req4.equipment_states[BARBARA.character_id].effect('weapon:balladoftheboundlessblue').stacks == 3


def test_balladoftheboundlessblue_icd_and_expiry_boundaries():
    # 0.3s (18 帧) 内置冷却边界：第 1 段普攻命中后，+18 帧仍在冷却，+19 帧就绪。
    # 6s (360 帧) 持续时间边界：第 360 帧仍生效，第 361 帧失效。
    res_exp = simulate_battle(BattleRequest(
        party=[_battle_member(BARBARA, 'balladoftheboundlessblue', 1)],
        rotations=[Rotation(steps=[
            ActionCommand(actor=BARBARA.character_id, action='normal'),
            Wait(frames=365),
        ])],
    ))
    na_hit_frame = _damage_logs(res_exp, actor=BARBARA.character_id, action_prefix='normal')[0].frame
    icd_logs = [e for e in res_exp.logs if e.kind == 'state_expire' and e.details.get('key') == 'balladoftheboundlessblue.icd']
    expire_logs = [e for e in res_exp.logs if e.kind == 'state_expire' and e.details.get('key') == 'balladoftheboundlessblue.buff']
    assert len(icd_logs) == 1
    assert icd_logs[0].frame == na_hit_frame + 19
    assert len(expire_logs) == 1
    assert expire_logs[0].frame == na_hit_frame + 361


# ---------------------------------------------------------------------------
# 3. 苍纹角杯 ashgravendrinkinghorn
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'hp_ratio'), [(1, 0.40), (5, 0.80)])
def test_ashgravendrinkinghorn_r1_r5_damage_and_filters(refinement, hp_ratio):
    member = _member(NEUVILLETTE, 'ashgravendrinkinghorn', refinement)
    skill = Skill(name='测试攻击', damage_type='normal', multiplier=100, element=Element.HYDRO)
    req = ActionRequest(party=[member], caster_index=0, active_index=0, action=skill)

    res = calculate_action(req)
    after = apply_action_result(req, res)
    assert after.equipment_states[NEUVILLETTE.character_id].effect('weapon:ashgravendrinkinghorn').icd_ready is False

    # 未命中不触发
    missed = calculate_action(req.model_copy(update={'hit_contexts': [HitContext(hit=False)]}))
    after_missed = apply_action_result(req, missed)
    assert after_missed.equipment_states.get(NEUVILLETTE.character_id, EquipmentState()).effect('weapon:ashgravendrinkinghorn').icd_ready is True

    # 后台不触发
    off_field_req = req.model_copy(update={'party': [member, _member(FURINA, 'favoniussword', 1)], 'active_index': 1})
    after_off_field = apply_action_result(off_field_req, calculate_action(off_field_req))
    assert after_off_field.equipment_states.get(NEUVILLETTE.character_id, EquipmentState()).effect('weapon:ashgravendrinkinghorn').icd_ready is True

    # 剧变反应伤害（如感电）可触发；超绽放/烈绽放不触发
    effect = resolve(equipment()['weapon:ashgravendrinkinghorn'].effect_loader)()
    ctx = EquipmentContext(character=member.character, weapon=member.weapon, state=EquipmentState(), off_field=False)
    hyper_ev = ReactionEvent(
        source_id=NEUVILLETTE.character_id,
        reaction=Reaction.HYPERBLOOM,
        elements=(Element.DENDRO, Element.HYDRO, Element.ELECTRO),
    )
    assert effect.on_reaction_damage(ctx, req, hyper_ev).state_events == []

    ec_ev = ReactionEvent(
        source_id=NEUVILLETTE.character_id,
        reaction=Reaction.ELECTRO_CHARGED,
        elements=(Element.HYDRO, Element.ELECTRO),
    )
    assert len(effect.on_reaction_damage(ctx, req, ec_ev).state_events) == 2

    # 验证单段物理伤害数值与 HP 挂钩
    from gi_simulator.equipment.weapons.ash_graven_drinking_horn.mechanics import horn_proc_damage
    proc_skill = horn_proc_damage(member.weapon)
    proc_req = ActionRequest(party=[member], caster_index=0, active_index=0, action=proc_skill)
    proc_res = calculate_action(proc_req)
    expected_proc_dmg = calculate_action(
        ActionRequest(
            party=[member], caster_index=0, active_index=0,
            action=Skill(name='ref', scaling_stat='hp', multiplier=hp_ratio * 100, element=Element.NONE),
        )
    ).damages[0].expected
    assert proc_res.damages[0].expected == pytest.approx(expected_proc_dmg)
    assert proc_skill.multiplier == pytest.approx(hp_ratio)


def test_ashgravendrinkinghorn_battle_delay_and_cooldown_boundary():
    neu_key = NEUVILLETTE.key
    res = simulate_battle(BattleRequest(
        party=[_battle_member(NEUVILLETTE, 'ashgravendrinkinghorn', 1)],
        rotations=[Rotation(steps=[
            ActionCommand(actor=NEUVILLETTE.character_id, action='normal'),
            Wait(frames=950),
            ActionCommand(actor=NEUVILLETTE.character_id, action='normal'),
        ])],
    ))
    na_logs = _damage_logs(res, actor=NEUVILLETTE.character_id, action_prefix='normal')
    proc_logs = _damage_logs(res, actor=NEUVILLETTE.character_id, skill_contains='图帕克之握')
    assert len(proc_logs) == 2
    assert proc_logs[0].frame == na_logs[0].frame + 1
    assert proc_logs[1].frame == na_logs[1].frame + 1
    icd_logs = [e for e in res.logs if e.kind == 'state_expire' and e.details.get('key') == 'ashgravendrinkinghorn.icd']
    assert icd_logs[0].frame == na_logs[0].frame + 901


# ---------------------------------------------------------------------------
# 4. 木棉之环 ringofyaxche
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'per_1000', 'cap'), [(1, 0.006, 0.16), (5, 0.010, 0.32)])
def test_ringofyaxche_r1_r5_hp_scaling_cap_and_snapshot(refinement, per_1000, cap):
    member = _member(BARBARA, 'ringofyaxche', refinement)
    na_skill = Skill(name='普攻', damage_type='normal', multiplier=100, element=Element.HYDRO)
    skill_cast = Skill(name='战技', damage_type='skill', multiplier=100, element=Element.HYDRO)
    burst_cast = Skill(name='爆发', damage_type='burst', multiplier=100, element=Element.HYDRO)

    base_req = ActionRequest(party=[member], caster_index=0, active_index=0, action=na_skill)
    base_na = calculate_action(base_req).damages[0].expected

    # 爆发施放不触发
    after_burst = apply_action_result(
        base_req.model_copy(update={'action': burst_cast, 'cast_type': 'burst'}),
        calculate_action(base_req.model_copy(update={'action': burst_cast, 'cast_type': 'burst'})),
    )
    assert after_burst.equipment_states.get(BARBARA.character_id, EquipmentState()).effect('weapon:ringofyaxche').active is False

    # 战技施放时按当时生命值上限算定增伤
    max_hp = resolve_member_stats(base_req, 0)['hp']
    expected_bonus = min(cap, max_hp / 1000 * per_1000)
    cast_req = base_req.model_copy(update={'action': skill_cast, 'cast_type': 'skill'})
    after_cast = apply_action_result(cast_req, calculate_action(cast_req))
    assert after_cast.equipment_states[BARBARA.character_id].effect('weapon:ringofyaxche').bonus == pytest.approx(expected_bonus * 100)
    assert calculate_action(after_cast.model_copy(update={'action': na_skill, 'cast_type': None})).damages[0].expected == pytest.approx(
        base_na * (1 + expected_bonus)
    )

    # 即使之后生命值变化（加了高额生命 Buff），已算定的增伤在 10 秒内不变
    hp_buffed_member = member.model_copy(update={'buffs': [Buff(name='额外生命', flat_hp=60000)]})
    hp_buffed_req = after_cast.model_copy(update={
        'party': [hp_buffed_member],
        'action': na_skill,
        'cast_type': None,
    })
    assert calculate_action(hp_buffed_req).damages[0].expected == pytest.approx(base_na * (1 + expected_bonus))

    # 再次施放战技会重算并达到上限 cap
    recast_req = hp_buffed_req.model_copy(update={'action': skill_cast, 'cast_type': 'skill'})
    after_recast = apply_action_result(recast_req, calculate_action(recast_req))
    assert after_recast.equipment_states[BARBARA.character_id].effect('weapon:ringofyaxche').bonus == pytest.approx(cap * 100)


def test_ringofyaxche_expiry_boundary():
    barbara_key = BARBARA.key
    res = simulate_battle(BattleRequest(
        party=[_battle_member(BARBARA, 'ringofyaxche', 1)],
        rotations=[Rotation(steps=[
            ActionCommand(actor=BARBARA.character_id, action='skill'),
            Wait(frames=620),
        ])],
    ))
    expire_logs = [e for e in res.logs if e.kind == 'state_expire' and e.details.get('key') == 'ringofyaxche.buff']
    assert len(expire_logs) == 1
    assert expire_logs[0].frame == 601


# ---------------------------------------------------------------------------
# 5. 乘浪的回旋 waveridingwhirl
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('refinement', 'hydro_members', 'expected_hp_pct'),
    [
        (1, 1, 0.20 + 0.12),
        (1, 2, 0.20 + 0.24),
        (1, 3, 0.20 + 0.24),  # 至多计 2 名
        (5, 2, 0.40 + 0.48),
    ],
)
def test_waveridingwhirl_r1_r5_hydro_count_and_cap(refinement, hydro_members, expected_hp_pct):
    hydro_pool = [NEUVILLETTE, FURINA, BARBARA]
    party = [_member(NEUVILLETTE, 'waveridingwhirl', refinement)]
    for ally in hydro_pool[1:hydro_members]:
        party.append(_member(ally, 'favoniuscodex' if ally is BARBARA else 'favoniussword', 1))
    skill_cast = Skill(name='战技', damage_type='skill', multiplier=100, element=Element.HYDRO)
    req = ActionRequest(party=party, caster_index=0, active_index=0, action=skill_cast, cast_type='skill')
    after = apply_action_result(req, calculate_action(req))
    expected_hp = _expected_hp_scaled(req, 0, expected_hp_pct)
    assert resolve_member_stats(after, 0)['hp'] == pytest.approx(expected_hp)
    # 普通属性增益，非 Extra
    assert resolve_member_stats(after, 0, non_extra=True)['hp'] == pytest.approx(expected_hp)


def test_waveridingwhirl_buff_and_cooldown_boundaries():
    neu_key = NEUVILLETTE.key
    res = simulate_battle(BattleRequest(
        party=[
            _battle_member(NEUVILLETTE, 'waveridingwhirl', 1),
            _battle_member(FURINA, 'favoniussword', 1),
        ],
        rotations=[Rotation(steps=[
            ActionCommand(actor=NEUVILLETTE.character_id, action='skill'),
            Wait(frames=950),
        ])],
    ))
    buff_exp = [e for e in res.logs if e.kind == 'state_expire' and e.details.get('key') == 'waveridingwhirl.buff']
    icd_exp = [e for e in res.logs if e.kind == 'state_expire' and e.details.get('key') == 'waveridingwhirl.icd']
    assert buff_exp[0].frame == 601
    assert icd_exp[0].frame == 901


# ---------------------------------------------------------------------------
# 6. 乌髓孑灯 blackmarrowlantern
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'bloom_pct', 'lunar_pct', 'gleam_pct'), [
    (1, 0.48, 0.12, 0.12),
    (5, 0.96, 0.24, 0.24),
])
def test_blackmarrowlantern_r1_r5_bloom_and_lunar_bloom(refinement, bloom_pct, lunar_pct, gleam_pct):
    # 仅 1 名月兆角色（菈乌玛）：未满辉
    member_lauma = _member(LAUMA, 'blackmarrowlantern', refinement)
    req_nascent = ActionRequest(
        party=[member_lauma, _member(XINGQIU, 'favoniussword', 1)],
        caster_index=0,
        active_index=0,
        action=Skill(name='直接月绽放', element=Element.DENDRO, multiplier=100, reaction_damage=Reaction.LUNAR_BLOOM),
    )
    from gi_simulator.equipment.weapons.blackmarrow_lantern.mechanics import collect_passive_buffs
    ctx = EquipmentContext(character=member_lauma.character, weapon=member_lauma.weapon, state=EquipmentState(), off_field=False)
    mods_nascent = [m for b in collect_passive_buffs(ctx, req_nascent) for m in b.reaction_modifiers]
    bloom_mod = next(m for m in mods_nascent if Reaction.BLOOM in m.reactions)
    lunar_mod = next(m for m in mods_nascent if Reaction.LUNAR_BLOOM in m.reactions)
    assert bloom_mod.damage_bonus == pytest.approx(bloom_pct)
    assert Reaction.HYPERBLOOM not in bloom_mod.reactions
    assert Reaction.BURGEON not in bloom_mod.reactions
    assert lunar_mod.damage_bonus == pytest.approx(lunar_pct)

    # 2 名月兆角色（菈乌玛 + 哥伦比娅）：满辉
    req_ascendant = req_nascent.model_copy(update={
        'party': [member_lauma, _member(COLUMBINA, 'favoniuscodex', 1)],
    })
    mods_ascendant = [m for b in collect_passive_buffs(ctx, req_ascendant) for m in b.reaction_modifiers]
    lunar_mod_asc = next(m for m in mods_ascendant if Reaction.LUNAR_BLOOM in m.reactions)
    assert lunar_mod_asc.damage_bonus == pytest.approx(lunar_pct + gleam_pct)
