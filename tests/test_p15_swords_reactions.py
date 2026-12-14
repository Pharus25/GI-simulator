"""谧音吹哨、引火之源、新枝、黑岩斩刀与西风大剑的机制与战斗测试。"""
import copy

import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    FollowupAction,
    HitContext,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.action_log import TraceCollector
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.weapons.blackcliff.definition import SLASHER_MECHANISMS
from gi_simulator.equipment.weapons.blackcliff.mechanics import expire_blackcliff
from gi_simulator.equipment.weapons.blackcliff.models import BlackcliffInputs, BlackcliffState
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.equipment.weapons.emberwell.definition import MECHANISMS as EMBERWELL_MECHANISMS
from gi_simulator.equipment.weapons.emberwell.mechanics import expire_emberwell
from gi_simulator.equipment.weapons.emberwell.models import EmberwellState
from gi_simulator.equipment.weapons.emberwell.validation import validate_passive as validate_emberwell
from gi_simulator.equipment.weapons.favonius.definition import GREATSWORD_MECHANISMS
from gi_simulator.equipment.weapons.favonius.models import FavoniusInputs
from gi_simulator.equipment.weapons.newbough.definition import MECHANISMS as NEWBOUGH_MECHANISMS
from gi_simulator.equipment.weapons.newbough.mechanics import expire_newbough
from gi_simulator.equipment.weapons.newbough.models import NewboughState
from gi_simulator.equipment.weapons.newbough.validation import validate_passive as validate_newbough
from gi_simulator.equipment.weapons.serenitys_call.definition import MECHANISMS as SERENITY_MECHANISMS
from gi_simulator.equipment.weapons.serenitys_call.mechanics import expire_serenitys_call
from gi_simulator.equipment.weapons.serenitys_call.validation import validate_passive as validate_serenity
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models import EquipmentState, Skill
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.reactions import ReactionDamageResolvedEvent
from gi_simulator.models.weapons import WeaponBuild
from gi_simulator.skills.diluc import actions as diluc_actions
from gi_simulator.skills.kazuha import actions as kazuha_actions
from gi_simulator.skills.keqing import actions as keqing_actions
from gi_simulator.skills.layla import actions as layla_actions
from gi_simulator.skills.traveler_cryo import actions as tc_actions


def _run_event(request, event):
    from gi_simulator.engine.effects import apply_equipment_changes
    from gi_simulator.equipment.runtime import party_dispatch
    from gi_simulator.models.actions import ActionEffects

    updated = request.model_copy(deep=True)
    effects = party_dispatch(updated, 'on_event', event)
    apply_equipment_changes(updated, effects, ActionEffects())
    return updated, effects


def _base_hp(character):
    return next(v.value for k, v in character.stats.items() if k.name == 'FIGHT_PROP_BASE_HP')


def _base_atk(character, weapon):
    return (
        next(v.value for k, v in character.stats.items() if k.name == 'FIGHT_PROP_BASE_ATTACK')
        + resolve_weapon_properties(weapon)[1]
    )


# ---------------------------------------------------------------------------
# 注册、机制索引与 R1~R5 校验
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    'key,identity,mechanisms',
    [
        ('serenityscall', 11433, SERENITY_MECHANISMS),
        ('emberwell', 11436, EMBERWELL_MECHANISMS),
        ('newbough', 11437, NEWBOUGH_MECHANISMS),
        ('blackcliffslasher', 12408, SLASHER_MECHANISMS),
        ('favoniusgreatsword', 12401, GREATSWORD_MECHANISMS),
    ],
)
def test_registrations_mechanisms_and_ranks(key, identity, mechanisms):
    reg = equipment_registration(f'weapon:{key}')
    assert reg.identity == identity
    assert all(m['id'].startswith(f'weapon:{key}.') for m in mechanisms)
    for m in mechanisms:
        assert resolve(m['implementation'])
    for r in range(1, 6):
        w = load_weapon(key, refinement=r)
        assert w.refinement == r


@pytest.mark.parametrize(
    'key,validator',
    [
        ('serenityscall', validate_serenity),
        ('emberwell', validate_emberwell),
        ('newbough', validate_newbough),
    ],
)
def test_validation_rejects_description_change(key, validator):
    record = copy.deepcopy(read_weapon_data(key)[0])
    record['r1']['description'] = '描述已改动'
    with pytest.raises(ValueError, match='changed'):
        validator(record['r1'], 1)


# ---------------------------------------------------------------------------
# 1. 谧音吹哨 serenityscall
# ---------------------------------------------------------------------------


def test_serenitys_call_parameters_moonsign_and_isolation():
    layla = load_character('layla')
    xingqiu = load_character('xingqiu')
    lauma = load_character('lauma')
    columbina = load_character('columbina')

    # 非满辉（只有莱依拉 + 行秋，月兆等级 0）
    req = ActionRequest(
        action=layla_actions.cast_skill(),
        party=[
            PartyMember(character=xingqiu, weapon=load_weapon('serenityscall', refinement=5)),
            PartyMember(character=layla, weapon=load_weapon('serenityscall', refinement=1)),
        ],
        active_index=0,
        caster_index=1,
    )
    snapshot_before = req.model_copy(deep=True)
    # 持续中燃烧不触发
    _, eff_ongoing = _run_event(
        req, ReactionEvent(source_id=layla.id, reaction=Reaction.BURNING, elements=('pyro', 'dendro'), ongoing=True)
    )
    assert eff_ongoing.state_changes == []
    # 他人触发不给莱依拉
    u_other, _ = _run_event(
        req, ReactionEvent(source_id=xingqiu.id, reaction=Reaction.FREEZE, elements=('hydro', 'cryo'))
    )
    assert u_other.equipment_states[xingqiu.id].effects['weapon:serenityscall'].active is True
    assert u_other.equipment_states.get(layla.id) is None
    # 后台莱依拉触发冻结：获得 R1 的 +16% HP，不给队友行秋
    updated, eff = _run_event(
        req, ReactionEvent(source_id=layla.id, reaction=Reaction.FREEZE, elements=('hydro', 'cryo'))
    )
    assert req == snapshot_before
    assert eff.state_events[0].duration == 12
    assert updated.equipment_states[layla.id].effects['weapon:serenityscall'].active is True
    assert updated.equipment_states.get(xingqiu.id) is None

    base_layla = resolve_member_stats(req, 1)['hp']
    buffed_layla = resolve_member_stats(updated, 1)['hp']
    base_xq = resolve_member_stats(req, 0)['hp']
    buffed_xq = resolve_member_stats(updated, 0)['hp']
    assert buffed_layla - base_layla == pytest.approx(_base_hp(layla) * 0.16)
    assert buffed_xq == pytest.approx(base_xq)

    # 满辉（菈乌玛 + 哥伦比娅 = 月兆 2）：R1 额外再加 16%，共 +32%
    asc_req = ActionRequest(
        action=layla_actions.cast_skill(),
        party=[
            PartyMember(character=layla, weapon=load_weapon('serenityscall', refinement=1)),
            PartyMember(character=lauma),
            PartyMember(character=columbina),
        ],
        caster_index=0,
    )
    asc_updated, _ = _run_event(
        asc_req, ReactionEvent(source_id=layla.id, reaction=Reaction.FREEZE, elements=('hydro', 'cryo'))
    )
    asc_base = resolve_member_stats(asc_req, 0)['hp']
    asc_buffed = resolve_member_stats(asc_updated, 0)['hp']
    assert asc_buffed - asc_base == pytest.approx(_base_hp(layla) * 0.32)

    # 到期失效
    expired = expire_serenitys_call(asc_updated, layla.id)
    assert expired.equipment_states[layla.id].effects['weapon:serenityscall'].active is False
    assert resolve_member_stats(expired, 0)['hp'] == pytest.approx(asc_base)


def test_serenitys_call_battle_refresh_and_expiry():
    # 行秋先手挂水，莱依拉施放战技触发首次冻结；随后行秋开爆发普攻持续挂水，莱依拉后台飞星再次触发冻结并刷新 12 秒窗口。
    party = [
        PartyMember(character=load_character('xingqiu')),
        PartyMember(character=load_character('layla'), weapon=load_weapon('serenityscall', refinement=1)),
    ]
    out = simulate_battle(BattleRequest(
        party=party,
        seed=0,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='layla'),
            ActionCommand(action='skill'),
            Wait(frames=60),
            Swap(actor='xingqiu'),
            ActionCommand(action='burst'),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=60),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=900),
        ])],
    ))
    assert out.completed, out.error
    refreshes = [e.frame for e in out.logs if e.kind == 'state' and e.details.get('key') == 'serenityscall.window']
    expiries = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details.get('key') == 'serenityscall.window']
    assert len(refreshes) == 2
    assert expiries == [refreshes[-1] + 720]


# ---------------------------------------------------------------------------
# 2. 引火之源 emberwell
# ---------------------------------------------------------------------------


def test_emberwell_independent_windows_live_stellar_and_isolation():
    kazuha = load_character('kaedeharakazuha')
    tc = load_character('travelercryo')
    kz_weapon = load_weapon('emberwell', refinement=5)
    req = ActionRequest(
        action=kazuha_actions.cast_normal_attack(1),
        party=[
            PartyMember(character=kazuha, weapon=kz_weapon),
            PartyMember(character=tc, weapon=load_weapon('emberwell', refinement=1)),
        ],
        active_index=0,
        caster_index=0,
    )
    snapshot_before = req.model_copy(deep=True)

    # 持续燃烧不触发；星烁反应伤害事件（非触发反应）不触发
    _, eff_ongoing = _run_event(
        req, ReactionEvent(source_id=kazuha.id, reaction=Reaction.BURNING, elements=('pyro', 'dendro'), ongoing=True)
    )
    assert eff_ongoing.state_changes == []
    from gi_simulator.engine.reaction_runtime import build_reaction_request, prepare_reaction_damage
    from gi_simulator.equipment.runtime import party_dispatch

    reaction_res = prepare_reaction_damage(
        req,
        build_reaction_request(req, Reaction.STELLAR_SWIRL, 'anemo', {kazuha.id}),
    ).result
    dmg_event = ReactionDamageResolvedEvent(source_id=kazuha.id, result=reaction_res)
    assert party_dispatch(req, 'on_reaction_damage', dmg_event).state_changes == []

    # 普通扩散只开启攻击力窗口，不开启星烁增伤窗口
    u1, eff1 = _run_event(
        req, ReactionEvent(source_id=kazuha.id, reaction=Reaction.SWIRL, elements=('anemo', 'pyro'))
    )
    assert req == snapshot_before
    assert [e.key for e in eff1.state_events] == ['emberwell.attack']
    st1 = u1.equipment_states[kazuha.id].effects['weapon:emberwell']
    assert st1.attack_active is True and st1.stellar_active is False
    assert u1.equipment_states.get(tc.id) is None

    # 后台星超导同时开启/刷新攻击力与星烁增伤窗口
    u2, eff2 = _run_event(
        u1, ReactionEvent(source_id=tc.id, reaction=Reaction.STELLAR_CONDUCT, elements=('cryo', 'electro'))
    )
    assert [e.key for e in eff2.state_events] == ['emberwell.attack', 'emberwell.stellar']
    st2 = u2.equipment_states[tc.id].effects['weapon:emberwell']
    assert st2.attack_active is True and st2.stellar_active is True

    # R5 攻击力 +32%，攻击力窗口先到期后，星烁窗口依然独立保留
    base_kz_atk = resolve_member_stats(req, 0)['attack']
    buffed_kz_atk = resolve_member_stats(u1, 0)['attack']
    assert buffed_kz_atk - base_kz_atk == pytest.approx(_base_atk(kazuha, kz_weapon) * 0.32)

    u3 = expire_emberwell(u2, tc.id, window='attack')
    assert u3.equipment_states[tc.id].effects['weapon:emberwell'] == EmberwellState(
        attack_active=False, stellar_active=True
    )
    u4 = expire_emberwell(u3, tc.id, window='stellar')
    assert u4.equipment_states[tc.id].effects['weapon:emberwell'] == EmberwellState()


def test_emberwell_live_stellar_bonus_under_snapshot():
    from gi_simulator.engine.reaction_runtime import build_reaction_request, prepare_reaction_damage
    from gi_simulator.engine.snapshots import capture_stat_snapshot

    tc = load_character('travelercryo')
    base_req = ActionRequest(
        action=tc_actions.cast_normal_attack(1),
        party=[PartyMember(character=tc, weapon=load_weapon('emberwell', refinement=1))],
        caster_index=0,
    )
    snap_req = base_req.model_copy(update={'stat_snapshot': capture_stat_snapshot(base_req, 0)})
    live_req, _ = _run_event(
        snap_req, ReactionEvent(source_id=tc.id, reaction=Reaction.STELLAR_CONDUCT, elements=('cryo', 'electro'))
    )

    # 攻击力是 StatMod，锁面板的普通命中不吃快照之后触发的攻击力提升
    assert calculate_action(live_req).damages[0].expected == pytest.approx(calculate_action(snap_req).damages[0].expected)

    # 星烁增伤（ReactBonusMod）在实时结算的反应伤害中生效
    live_reaction_req = live_req.model_copy(update={'stat_snapshot': None})
    r_base = prepare_reaction_damage(
        base_req,
        build_reaction_request(
            base_req, Reaction.STELLAR_CONDUCT, 'cryo', {tc.id},
            origin='direct',
            skill=Skill(name='test', multiplier=100, element='cryo', reaction_damage=Reaction.STELLAR_CONDUCT),
        ),
    ).result
    r_buffed = prepare_reaction_damage(
        live_reaction_req,
        build_reaction_request(
            live_reaction_req, Reaction.STELLAR_CONDUCT, 'cryo', {tc.id},
            origin='direct',
            skill=Skill(name='test', multiplier=100, element='cryo', reaction_damage=Reaction.STELLAR_CONDUCT),
        ),
    ).result
    assert (
        sum(u.values.get('reaction.damage_bonus', 0) for u in r_buffed.contributions[0].buff_usages)
        - sum(u.values.get('reaction.damage_bonus', 0) for u in r_base.contributions[0].buff_usages)
    ) == pytest.approx(0.16)


# ---------------------------------------------------------------------------
# 3. 新枝 newbough
# ---------------------------------------------------------------------------


def test_newbough_cast_stacking_radiance_switch_and_isolation():
    tc = load_character('travelercryo')
    keqing = load_character('keqing')
    tc_weapon = load_weapon('newbough', refinement=1)
    party = [
        PartyMember(character=tc, weapon=tc_weapon),
        PartyMember(character=keqing, weapon=load_weapon('newbough', refinement=5)),
    ]

    # 后台施放战技不开启窗口
    off_cast = ActionRequest(action=tc_actions.cast_skill(), party=party, active_index=1, caster_index=0)
    after_off = apply_action_result(off_cast, calculate_action(off_cast))
    assert after_off.equipment_states.get(tc.id) is None

    # 未开战技窗口命中不叠层
    no_window = ActionRequest(
        action=tc_actions.cast_normal_attack(1),
        party=party,
        caster_index=0,
        hit_contexts=[HitContext(hit=True)],
    )
    after_no_win = apply_action_result(no_window, calculate_action(no_window))
    assert after_no_win.equipment_states.get(tc.id) is None

    # 前台施放战技开启 12s 窗口（同时本次战技命中自身叠 1 层，且本段本身不吃新层 ATK%/EM）
    base_stats = resolve_member_stats(no_window, 0)
    on_cast = ActionRequest(
        action=tc_actions.cast_skill(),
        party=party,
        active_index=0,
        caster_index=0,
        hit_contexts=[HitContext(hit=True)],
    )
    snapshot_before = on_cast.model_copy(deep=True)
    explanation = TraceCollector()
    cast_res = calculate_action(on_cast, explanation=explanation)
    assert on_cast == snapshot_before
    assert explanation.select(source='weapon:newbough')
    after1 = apply_action_result(on_cast, cast_res)
    st1 = after1.equipment_states[tc.id].effects['weapon:newbough']
    assert st1 == NewboughState(skill_active=True, stacks=1, icd_ready=False)
    assert after1.equipment_states.get(keqing.id) is None

    # 常态 R1 1 层（用无 ATK->EM 转化的刻晴验证精确增量）：+4% 攻击力，+20 元素精通
    kq_weapon = load_weapon('newbough', refinement=5)
    kq_req = ActionRequest(
        action=keqing_actions.cast_skill(),
        party=[PartyMember(character=keqing, weapon=kq_weapon)],
        active_index=0,
        caster_index=0,
        hit_contexts=[HitContext(hit=True)],
    )
    kq_base = resolve_member_stats(kq_req, 0)
    kq_after = apply_action_result(kq_req, calculate_action(kq_req))
    kq_stats = resolve_member_stats(kq_after, 0)
    assert kq_stats['attack'] - kq_base['attack'] == pytest.approx(_base_atk(keqing, kq_weapon) * 0.08)
    assert kq_stats['elemental_mastery'] - kq_base['elemental_mastery'] == pytest.approx(40.0)

    # 冰主常态 R1 1 层：+4% 攻击力
    stats1 = resolve_member_stats(after1, 0)
    base_atk_tc = _base_atk(tc, tc_weapon)
    assert stats1['attack'] - base_stats['attack'] == pytest.approx(base_atk_tc * 0.04)

    # 1 秒限频内再次命中不叠层；未命中也不叠层
    hit_icd = after1.model_copy(
        update={'action': tc_actions.cast_normal_attack(1), 'hit_contexts': [HitContext(hit=True)]}
    )
    after_icd_hit = apply_action_result(hit_icd, calculate_action(hit_icd))
    assert after_icd_hit.equipment_states[tc.id].effects['weapon:newbough'].stacks == 1

    after_icd = expire_newbough(after1, tc.id, window='icd')
    hit_miss = after_icd.model_copy(
        update={'action': tc_actions.cast_normal_attack(1), 'hit_contexts': [HitContext(hit=False)]}
    )
    after_miss = apply_action_result(hit_miss, calculate_action(hit_miss))
    assert after_miss.equipment_states[tc.id].effects['weapon:newbough'].stacks == 1

    # 后台命中叠到 2 层、再叠到 3 层上限
    hit_bg = after_icd.model_copy(update={
        'action': tc_actions.cast_normal_attack(1), 'active_index': 1, 'hit_contexts': [HitContext(hit=True)],
    })
    after2 = apply_action_result(hit_bg, calculate_action(hit_bg))
    after2_icd = expire_newbough(after2, tc.id, window='icd')
    hit3 = after2_icd.model_copy(update={'action': tc_actions.cast_normal_attack(2), 'hit_contexts': [HitContext(hit=True)]})
    after3 = apply_action_result(hit3, calculate_action(hit3))
    assert after3.equipment_states[tc.id].effects['weapon:newbough'].stacks == 3

    # 切换到「辉映·星烁」（星超导与星扩散都算）：层数不变，攻击力变为 6%*3=18%，无元素精通，星烁增伤 8%*3=24%
    from gi_simulator.engine.reaction_runtime import build_reaction_request, prepare_reaction_damage

    for rad in (Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL):
        rad_req = after3.model_copy(update={'radiance': {tc.id: rad}})
        rad_stats = resolve_member_stats(rad_req, 0)
        assert rad_stats['attack'] - base_stats['attack'] == pytest.approx(base_atk_tc * 0.18)
        assert rad_stats['elemental_mastery'] == pytest.approx(
            base_stats['elemental_mastery'] + (rad_stats['attack'] - base_stats['attack']) * 0.08
        )

        s_res = prepare_reaction_damage(
            rad_req,
            build_reaction_request(
                rad_req, rad, 'cryo', {tc.id},
                origin='direct',
                skill=Skill(name='test', multiplier=100, element='cryo', reaction_damage=rad),
            ),
        ).result
        s_base = prepare_reaction_damage(
            after3,
            build_reaction_request(
                after3, rad, 'cryo', {tc.id},
                origin='direct',
                skill=Skill(name='test', multiplier=100, element='cryo', reaction_damage=rad),
            ),
        ).result
        assert (
            sum(u.values.get('reaction.damage_bonus', 0) for u in s_res.contributions[0].buff_usages)
            - sum(u.values.get('reaction.damage_bonus', 0) for u in s_base.contributions[0].buff_usages)
        ) == pytest.approx(0.24)

    # 12 秒战技窗口关闭不影响已有 3 层，但阻止再叠层；6 秒层数到期清零
    no_skill = expire_newbough(after3, tc.id, window='skill')
    assert no_skill.equipment_states[tc.id].effects['weapon:newbough'].stacks == 3
    expired_all = expire_newbough(no_skill, tc.id, window='verdant')
    assert expired_all.equipment_states[tc.id].effects['weapon:newbough'].stacks == 0


def test_newbough_counts_holder_reaction_damage_but_not_followup_casts():
    from gi_simulator.engine.reaction_runtime import build_reaction_request, prepare_reaction_damage
    from gi_simulator.equipment.runtime import party_dispatch

    keqing, kazuha = load_character('keqing'), load_character('kaedeharakazuha')
    req = ActionRequest(
        action=kazuha_actions.cast_normal_attack(1),
        party=[PartyMember(character=kazuha, weapon=load_weapon('newbough')), PartyMember(character=keqing)],
        equipment_states={kazuha.id: EquipmentState(effects={'weapon:newbough': NewboughState(skill_active=True)})},
    )

    def stacks_from(source):
        result = prepare_reaction_damage(
            req, build_reaction_request(req, Reaction.STELLAR_SWIRL, 'anemo', {source})).result
        changes = party_dispatch(req, 'on_reaction_damage',
                                 ReactionDamageResolvedEvent(source_id=source, result=result)).state_changes
        return [c.state.stacks for c in changes]

    assert stacks_from(kazuha.id) == [1]
    assert stacks_from(keqing.id) == []

    tick = Skill(name='tick', multiplier=100, element='anemo', damage_type='skill')
    followup = req.model_copy(update={
        'action': tick, 'cast_type': 'skill', 'equipment_states': {}, 'hit_contexts': [HitContext(hit=True)],
        'followup': FollowupAction(skill=tick, reason='tick', phase='after_hit', source_id=kazuha.id)})
    assert apply_action_result(followup, calculate_action(followup)).equipment_states == {}


def test_newbough_battle_icd_and_window_boundaries():
    # 1 秒限频（60 帧）与 6 秒「蓊郁」刷新、12 秒战技窗口到期边界验证。
    tc = load_character('travelercryo')
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=tc, weapon=load_weapon('newbough', refinement=1))],
        seed=0,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=60),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=1000),
        ])],
    ))
    assert out.completed, out.error
    icd_starts = [e.frame for e in out.logs if e.kind == 'state' and e.details.get('key') == 'newbough.icd']
    verdant_exp = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details.get('key') == 'newbough.verdant']
    skill_exp = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details.get('key') == 'newbough.skill']
    assert icd_starts == [19, 140, 200, 363, 539, 715]  # 命中帧；200 为上次叠层后整 60 帧
    assert verdant_exp == [icd_starts[-1] + 360]
    assert len(skill_exp) == 1


# ---------------------------------------------------------------------------
# 4. 黑岩斩刀 blackcliffslasher
# ---------------------------------------------------------------------------


def test_blackcliff_slasher_stacks_and_expiry():
    diluc = load_character('diluc')
    weapon = load_weapon('blackcliffslasher', refinement=1)
    req = ActionRequest(
        action=diluc_actions.cast_normal_attack(1),
        party=[PartyMember(character=diluc, weapon=weapon)],
        caster_index=0,
    )
    base_atk = resolve_member_stats(req, 0)['attack']
    base_weapon_atk = _base_atk(diluc, weapon)

    # 未命中不触发
    miss_req = req.model_copy(update={
        'equipment_inputs': {diluc.id: {'weapon:blackcliffslasher': BlackcliffInputs(enemy_defeated=True)}},
        'hit_contexts': [HitContext(hit=False)],
    })
    assert apply_action_result(miss_req, calculate_action(miss_req)).equipment_states.get(diluc.id) is None

    # 击败敌人叠 1~3 层，第 4 次覆盖第 0 槽
    cur = req
    for expected_stacks in (1, 2, 3, 3):
        hit_req = cur.model_copy(update={
            'equipment_inputs': {diluc.id: {'weapon:blackcliffslasher': BlackcliffInputs(enemy_defeated=True)}},
            'hit_contexts': [HitContext(hit=True)],
        })
        res = calculate_action(hit_req)
        cur = apply_action_result(hit_req, res)
        st = cur.equipment_states[diluc.id].effects['weapon:blackcliffslasher']
        assert isinstance(st, BlackcliffState) and sum(st.slots) == expected_stacks

    assert resolve_member_stats(cur, 0)['attack'] - base_atk == pytest.approx(base_weapon_atk * 0.36)
    after_exp = expire_blackcliff(cur, diluc.id, slot=0, key='blackcliffslasher')
    assert sum(after_exp.equipment_states[diluc.id].effects['weapon:blackcliffslasher'].slots) == 2


# ---------------------------------------------------------------------------
# 5. 西风大剑 favoniusgreatsword
# ---------------------------------------------------------------------------


def test_favonius_greatsword_explicit_and_battle_cooldown():
    diluc = load_character('diluc')
    req = ActionRequest(
        action=diluc_actions.cast_normal_attack(1),
        party=[PartyMember(character=diluc, weapon=load_weapon('favoniusgreatsword', refinement=5))],
        caster_index=0,
        hit_contexts=[HitContext(
            critical=True,
            equipment_inputs={diluc.id: {'weapon:favoniusgreatsword': FavoniusInputs(ready=True, proc=True)}},
        )],
    )
    res = calculate_action(req)
    (ev,) = [e for e in res.energy_events if e.kind == 'particles']
    assert ev.amount == 3 and ev.reason == '西风大剑·顺风而行' and ev.cooldown == 6.0

    # 按帧战斗：R5 6 秒（360 帧）冷却
    out = simulate_battle(BattleRequest(
        party=[PartyMember(
            character=diluc,
            weapon=WeaponBuild(key='favoniusgreatsword', refinement=5, always_proc=True),
        )],
        seed=0,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1'),
            Wait(frames=120),
            ActionCommand(action='normal_attack_1'),  # 冷却中不产球
            Wait(frames=300),
            ActionCommand(action='normal_attack_1'),  # 冷却结束再次产球
            Wait(frames=120),
        ])],
    ))
    assert out.completed, out.error
    spawns = [e.frame for e in out.logs if e.kind == 'particles_spawn' and e.details['element'] == 'neutral']
    assert len(spawns) == 2
    assert spawns == [24, 508]
