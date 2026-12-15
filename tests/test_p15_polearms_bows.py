"""三把四星长柄武器（沙中伟贤的对答、寒息、戍望谣歌）与两把四星弓（钢轮弓、黑岩战弓）单元测试。"""
from copy import deepcopy

import pytest

from enka.enums.gi import FightPropType
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    ActionTiming,
    BattleRequest,
    Buff,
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
from gi_simulator.catalog.characters import (
    BENNETT,
    CHONGYUN,
    FISCHL,
    GANYU,
    KAEYA,
    XIANGLING,
    YAOYAO,
    YOIMIYA,
    ZHONGLI,
)
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.reaction_runtime import build_reaction_request, prepare_reaction_damage
from gi_simulator.equipment.runtime import party_dispatch
from gi_simulator.equipment.weapons.blackcliff.definition import (
    MECHANISMS as LONGSWORD_MECHANISMS,
    POLE_MECHANISMS,
    SLASHER_MECHANISMS,
    WARBOW_MECHANISMS,
)
from gi_simulator.equipment.weapons.blackcliff.mechanics import expire_blackcliff
from gi_simulator.equipment.weapons.blackcliff.models import BlackcliffInputs
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.equipment.weapons.compound_bow.mechanics import expire_compound_bow
from gi_simulator.equipment.weapons.dialogues_of_the_desert_sages.mechanics import (
    expire_dialogues_of_the_desert_sages,
)
from gi_simulator.equipment.weapons.frostbreath.mechanics import expire_frostbreath
from gi_simulator.equipment.weapons.song_of_the_vigil.mechanics import expire_song_of_the_vigil
from gi_simulator.extensions.registry import equipment, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.health import HealthState
from gi_simulator.models.reactions import ReactionDamageResolvedEvent
from gi_simulator.models.weapons import WeaponBuild
from gi_simulator.skills.bennett.definition import DEFINITION as BENNETT_DEF
from gi_simulator.skills.xiangling.definition import DEFINITION as XIANGLING_DEF
from gi_simulator.skills.yaoyao.definition import DEFINITION as YAOYAO_DEF
from gi_simulator.skills.yaoyao.models import YaoyaoInputs
from gi_simulator.skills.yoimiya.definition import DEFINITION as YOIMIYA_DEF


def _member(identity, weapon_key, refinement=1):
    return PartyMember(
        character=load_character(identity.key),
        weapon=load_weapon(weapon_key, refinement=refinement),
    )


def _battle_member(identity, weapon_key, refinement=5):
    return PartyMember(
        character=load_character(identity.key),
        weapon=WeaponBuild(key=weapon_key, refinement=refinement),
    )


def _expected_atk_scaled_damage(base_req, base_dmg, atk_pct):
    """独立算式：根据基础总攻击力、基础攻击力与攻击力%加成精确计算新期望伤害。"""
    member = base_req.party[0]
    char_base_atk = member.character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
    weapon_base_atk = resolve_weapon_properties(member.weapon)[1]
    base_atk = char_base_atk + weapon_base_atk
    total_atk = resolve_member_stats(base_req, 0)['attack']
    return base_dmg * ((total_atk + base_atk * atk_pct) / total_atk)


def _shorten_frames(duration, queue, speed):
    """独立算式：按 gcsim AtkSpdAdjust 规则计算攻速缩短后的动作帧数。"""
    factor = min(speed, 0.1 + (speed - 0.1) / 2.0)
    adjusted = duration - int(duration * factor)
    return max(adjusted, min(duration, queue))


# ---------------------------------------------------------------------------
# 通用：R1~R5 参数、描述模板校验、passive_summary 与机制 ID
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ('key', 'r1_expected', 'r5_expected'),
    [
        ('dialoguesofthedesertsages', [8.0], [16.0]),
        ('frostbreath', [20.0, 6.0], [40.0, 12.0]),
        ('songofthevigil', [4.0, 20.0], [8.0, 40.0]),
        ('compoundbow', [4.0, 1.2], [8.0, 2.4]),
        ('blackcliffwarbow', [12.0], [24.0]),
    ],
)
def test_refinement_parameters_and_description_validation(key, r1_expected, r5_expected):
    reg = equipment()[f'weapon:{key}']
    validator = resolve(reg.passive_validator)
    summary_builder = resolve(reg.summary_builder)
    record, *_ = read_weapon_data(key)
    assert validator(record['r1'], 1) == pytest.approx(r1_expected)
    assert validator(record['r5'], 5) == pytest.approx(r5_expected)

    tampered = deepcopy(record['r1'])
    tampered['description'] = tampered['description'] + '（篡改）'
    with pytest.raises(ValueError):
        validator(tampered, 1)

    ranks = [validator(record[f'r{r}'], r) for r in range(1, 6)]
    summary = summary_builder([list(col) for col in zip(*ranks)])
    assert summary == summary_builder([list(col) for col in zip(*ranks)])


# ---------------------------------------------------------------------------
# 1. 沙中伟贤的对答 dialoguesofthedesertsages
# ---------------------------------------------------------------------------


def test_dialogues_healing_triggers_off_field_full_hp_party_and_isolation():
    party = [
        _member(YAOYAO, 'dialoguesofthedesertsages', refinement=5),
        _member(BENNETT, 'aquilafavonia', refinement=1),
        _member(XIANGLING, 'dialoguesofthedesertsages', refinement=1),
    ]
    yaoyao_heal = YAOYAO_DEF.action('adeptal_radish')
    bennett_heal = BENNETT_DEF.action('burst')

    # 1) 别人施放的治疗不触发装备者
    other_req = ActionRequest(
        party=party,
        active_index=1,
        caster_index=1,
        action=bennett_heal,
        health_states={
            YAOYAO.character_id: HealthState(current=5000, maximum=20000),
            BENNETT.character_id: HealthState(current=5000, maximum=20000),
        },
    )
    other_snapshot = other_req.model_dump()
    other_res = calculate_action(other_req)
    assert other_req.model_dump() == other_snapshot
    assert other_res.energy_events == []
    assert YAOYAO.character_id not in other_res.equipment_states

    # 2) 装备者在后台对满血目标群体治疗：只触发一次、恢复 16 点能量，且与香菱同武器状态隔离
    req = ActionRequest(
        party=party,
        active_index=2,  # 香菱在场，瑶瑶在后台
        caster_index=0,
        action=yaoyao_heal,
        character_inputs={YAOYAO.character_id: YaoyaoInputs(radish_hits_party=True)},
        health_states={
            YAOYAO.character_id: HealthState(current=20000, maximum=20000),
            BENNETT.character_id: HealthState(current=20000, maximum=20000),
            XIANGLING.character_id: HealthState(current=15000, maximum=15000),
        },
    )
    snapshot = req.model_dump()
    res1 = calculate_action(req)
    assert req.model_dump() == snapshot
    assert len(res1.energy_events) == 1
    assert res1.energy_events[0].target_id == YAOYAO.character_id
    assert res1.energy_events[0].amount == pytest.approx(16.0)
    assert res1.equipment_states[YAOYAO.character_id].effect('weapon:dialoguesofthedesertsages').ready is False
    assert XIANGLING.character_id not in res1.equipment_states

    # 3) 限频内再次治疗不触发
    req2 = apply_action_result(req, res1).model_copy(update={
        'action': yaoyao_heal,
        'character_inputs': {YAOYAO.character_id: YaoyaoInputs(radish_hits_party=True)},
    })
    res2 = calculate_action(req2)
    assert res2.energy_events == []

    # 4) 限频结束后恢复可触发
    req_ready = expire_dialogues_of_the_desert_sages(req2, YAOYAO.character_id)
    assert req_ready.equipment_states[YAOYAO.character_id].effect('weapon:dialoguesofthedesertsages').ready is True
    res3 = calculate_action(req_ready)
    assert len(res3.energy_events) == 1
    assert res3.energy_events[0].amount == pytest.approx(16.0)


def test_dialogues_icd_600_frame_boundary_in_battle():
    # 瑶瑶第 0 帧施放 skill，萝卜于第 104 帧起每 60 帧治疗一次；第 104 帧触发后，
    # 第 164..644 帧（共 9 次，在 704 帧前）均不触发，第 704 帧（104 + 600）限频到期后精确触发第 2 次。
    base_party = [_battle_member(YAOYAO, 'dialoguesofthedesertsages', refinement=5)]
    out = simulate_battle(BattleRequest(
        party=base_party,
        health_states={YAOYAO.character_id: HealthState(current=5000, maximum=30000)},
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=800),
        ])],
    ))
    assert out.completed, out.error
    proc_frames = [
        e.frame for e in out.logs
        if e.kind == 'energy' and e.details.get('reason') == '沙中伟贤的对答·均衡的原理'
    ]
    assert proc_frames == [105, 705]
    icd_expire = [
        e.frame for e in out.logs
        if e.kind == 'state_expire' and e.details.get('key') == 'dialoguesofthedesertsages.icd'
    ]
    assert icd_expire == [705]


# ---------------------------------------------------------------------------
# 2. 寒息 frostbreath
# ---------------------------------------------------------------------------


def test_frostbreath_reactions_fixed_energy_for_allies_only_and_isolation():
    party = [
        _member(XIANGLING, 'frostbreath', refinement=5),
        _member(BENNETT, 'aquilafavonia', refinement=1),
        _member(CHONGYUN, 'wolfsgravestone', refinement=1),
        _member(ZHONGLI, 'frostbreath', refinement=1),
    ]
    na_action = XIANGLING_DEF.action('normal_attack_1')
    base_req = ActionRequest(party=party, active_index=0, action=na_action)
    base_dmg = calculate_action(base_req).damages[0].expected

    # 1) 不相关反应（超载、火扩散、岩结晶、超绽放、原激化、持续燃烧）及他人触发不触发
    for bad_ev in (
        ReactionEvent(source_id=XIANGLING.character_id, reaction=Reaction.OVERLOADED, elements=['pyro', 'electro']),
        ReactionEvent(source_id=XIANGLING.character_id, reaction=Reaction.SWIRL, elements=['anemo', 'pyro']),
        ReactionEvent(source_id=XIANGLING.character_id, reaction=Reaction.CRYSTALLIZE, elements=['geo', 'pyro']),
        ReactionEvent(source_id=XIANGLING.character_id, reaction=Reaction.HYPERBLOOM, elements=['dendro', 'hydro', 'electro']),
        ReactionEvent(source_id=XIANGLING.character_id, reaction=Reaction.QUICKEN, elements=['dendro', 'electro']),
        ReactionEvent(source_id=XIANGLING.character_id, reaction=Reaction.BURNING, elements=['pyro', 'dendro'], ongoing=True),
        ReactionEvent(source_id=BENNETT.character_id, reaction=Reaction.MELT, elements=['pyro', 'cryo']),
    ):
        res_bad = calculate_action(ActionRequest(
            party=party, active_index=0, action=na_action, combat_events=[bad_ev],
        ))
        assert res_bad.energy_events == []
        assert XIANGLING.character_id not in res_bad.equipment_states

    # 2) 后台触发冰相关反应（融化）：+40% 攻击力，固定给其他 3 名队友各回 12 点能量（不含香菱）
    req = ActionRequest(
        party=party,
        active_index=1,  # 香菱在后台
        caster_index=0,
        action=na_action,
        combat_events=[ReactionEvent(source_id=XIANGLING.character_id, reaction=Reaction.MELT, elements=['pyro', 'cryo'])],
    )
    snapshot = req.model_dump()
    res = calculate_action(req)
    assert req.model_dump() == snapshot
    assert [e.target_id for e in res.energy_events] == [
        BENNETT.character_id, CHONGYUN.character_id, ZHONGLI.character_id,
    ]
    assert [e.amount for e in res.energy_events] == pytest.approx([12.0, 12.0, 12.0])
    st = res.equipment_states[XIANGLING.character_id].effect('weapon:frostbreath')
    assert st.atk_active is True and st.ready is False
    assert ZHONGLI.character_id not in res.equipment_states

    # 3) 独立算式精确断言 +40% 攻击力后的伤害，及到期后回到 base_dmg
    req_buffed = apply_action_result(req, res).model_copy(update={'active_index': 0, 'caster_index': 0, 'action': na_action})
    assert calculate_action(req_buffed).damages[0].expected == pytest.approx(
        _expected_atk_scaled_damage(base_req, base_dmg, 0.40)
    )
    req_expired = expire_frostbreath(req_buffed, XIANGLING.character_id, window='atk')
    assert calculate_action(req_expired).damages[0].expected == pytest.approx(base_dmg)

    # 4) 限频期内不触发；限频到期后，冰/水扩散与冰/水结晶均触发
    res_icd = calculate_action(req_expired.model_copy(update={
        'combat_events': [ReactionEvent(source_id=XIANGLING.character_id, reaction=Reaction.SWIRL, elements=['anemo', 'cryo'])],
    }))
    assert res_icd.energy_events == []

    for valid_ev in (
        ReactionEvent(source_id=XIANGLING.character_id, reaction=Reaction.SWIRL, elements=['anemo', 'cryo']),
        ReactionEvent(source_id=XIANGLING.character_id, reaction=Reaction.SWIRL, elements=['anemo', 'hydro']),
        ReactionEvent(source_id=XIANGLING.character_id, reaction=Reaction.CRYSTALLIZE, elements=['geo', 'cryo']),
        ReactionEvent(source_id=XIANGLING.character_id, reaction=Reaction.CRYSTALLIZE, elements=['geo', 'hydro']),
    ):
        req_ready = expire_frostbreath(req_expired, XIANGLING.character_id, window='icd')
        res_ok = calculate_action(req_ready.model_copy(update={'combat_events': [valid_ev]}))
        assert [e.target_id for e in res_ok.energy_events] == [
            BENNETT.character_id, CHONGYUN.character_id, ZHONGLI.character_id,
        ]
        assert [e.amount for e in res_ok.energy_events] == pytest.approx([12.0, 12.0, 12.0])


def test_frostbreath_energy_not_scaled_by_er_and_15s_16s_boundaries_in_battle():
    # 验证回能不乘充能效率，且 15s (900 帧) 加攻到期与 16s (960 帧) 限频到期各自精确生效
    kaeya = PartyMember(
        character=load_character('kaeya'),
        weapon=WeaponBuild(key='theflute', refinement=1),
        buffs=[Buff(name='充能测试', energy_recharge=0.5)],
    )
    party = [
        _battle_member(XIANGLING, 'frostbreath', refinement=5),
        kaeya,
    ]
    out = simulate_battle(BattleRequest(
        party=party,
        log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='kaeya'),
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            Swap(actor='xiangling'),
            ActionCommand(action='skill'),
            Wait(frames=1020),
            Swap(actor='kaeya'),
            ActionCommand(action='skill'),
            Swap(actor='xiangling'),
            ActionCommand(action='skill'),
            Wait(frames=140),
        ])],
    ))
    assert out.completed, out.error
    buff_events = [e.frame for e in out.logs if e.kind == 'state' and e.details.get('key') == 'frostbreath.atk']
    buff_expires = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details.get('key') == 'frostbreath.atk']
    icd_events = [e.frame for e in out.logs if e.kind == 'state' and e.details.get('key') == 'frostbreath.icd']
    icd_expires = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details.get('key') == 'frostbreath.icd']
    assert len(buff_events) == 2
    assert buff_expires[0] - buff_events[0] == 900  # 15s
    assert icd_expires[0] - icd_events[0] == 960  # 16s

    # 凯亚即使装备充能沙漏，每次仍收到固定 12 点能量（不受充能效率加成）
    kaeya_energy = [
        e.details['after'] - e.details['before']
        for e in out.logs
        if e.kind == 'energy' and e.actor == KAEYA.character_id and e.details.get('reason') == '寒息·万顷一掷'
    ]
    assert kaeya_energy == pytest.approx([12.0, 12.0])


# ---------------------------------------------------------------------------
# 3. 戍望谣歌 songofthevigil
# ---------------------------------------------------------------------------


def test_song_of_the_vigil_reaction_energy_stellar_atk_and_reaction_damage_ignored():
    party = [
        _member(XIANGLING, 'songofthevigil', refinement=5),
        _member(BENNETT, 'aquilafavonia', refinement=1),
        _member(ZHONGLI, 'songofthevigil', refinement=1),
    ]
    na_action = XIANGLING_DEF.action('normal_attack_1')
    base_req = ActionRequest(party=party, active_index=0, action=na_action)
    base_dmg = calculate_action(base_req).damages[0].expected

    # 1) 别人触发的反应不回能、不加攻
    res_other = calculate_action(ActionRequest(
        party=party,
        active_index=0,
        action=na_action,
        combat_events=[ReactionEvent(source_id=BENNETT.character_id, reaction=Reaction.STELLAR_CONDUCT, elements=['cryo', 'electro'])],
    ))
    assert res_other.energy_events == []
    assert XIANGLING.character_id not in res_other.equipment_states

    # 2) 后台触发普通反应（超导、扩散）：回能 8 点，不开启攻击力加成
    req = ActionRequest(
        party=party,
        active_index=1,  # 香菱在后台
        caster_index=0,
        action=na_action,
        combat_events=[ReactionEvent(source_id=XIANGLING.character_id, reaction=Reaction.SUPERCONDUCT, elements=['cryo', 'electro'])],
    )
    snapshot = req.model_dump()
    res = calculate_action(req)
    assert req.model_dump() == snapshot
    assert len(res.energy_events) == 1
    assert res.energy_events[0].target_id == XIANGLING.character_id
    assert res.energy_events[0].amount == pytest.approx(8.0)
    st = res.equipment_states[XIANGLING.character_id].effect('weapon:songofthevigil')
    assert st.ready is False and st.atk_active is False
    assert ZHONGLI.character_id not in res.equipment_states

    # 3) 普通扩散也不开启攻击力加成
    req_swirl = apply_action_result(req, res).model_copy(update={
        'combat_events': [ReactionEvent(source_id=XIANGLING.character_id, reaction=Reaction.SWIRL, elements=['anemo', 'cryo'])],
    })
    res_swirl = calculate_action(req_swirl)
    assert res_swirl.energy_events == []
    assert res_swirl.equipment_states[XIANGLING.character_id].effect('weapon:songofthevigil').atk_active is False

    # 4) 直接星烁伤害事件（on_reaction_damage）不触发攻击力加成
    reaction_res = prepare_reaction_damage(
        req_swirl,
        build_reaction_request(req_swirl, Reaction.STELLAR_SWIRL, 'anemo', {XIANGLING.character_id}),
    ).result
    dmg_event = ReactionDamageResolvedEvent(source_id=XIANGLING.character_id, result=reaction_res)
    dispatch_res = party_dispatch(req_swirl, 'on_reaction_damage', dmg_event)
    assert dispatch_res.state_changes == []
    assert dispatch_res.energy_events == []

    # 5) 限频内触发星超导：不回能，但开启 12 秒 +40% 攻击力；独立算式精确断言伤害
    req2 = req_swirl.model_copy(update={
        'combat_events': [ReactionEvent(source_id=XIANGLING.character_id, reaction=Reaction.STELLAR_CONDUCT, elements=['cryo', 'electro'])],
    })
    res2 = calculate_action(req2)
    assert res2.energy_events == []
    assert res2.equipment_states[XIANGLING.character_id].effect('weapon:songofthevigil').atk_active is True

    req_buffed = apply_action_result(req2, res2).model_copy(update={'active_index': 0, 'caster_index': 0, 'action': na_action})
    assert calculate_action(req_buffed).damages[0].expected == pytest.approx(
        _expected_atk_scaled_damage(base_req, base_dmg, 0.40)
    )

    # 6) 12 秒攻击力到期后回到 base_dmg；9 秒限频到期后触发星扩散可回能并再开加攻
    req_atk_exp = expire_song_of_the_vigil(req_buffed, XIANGLING.character_id, window='atk')
    assert calculate_action(req_atk_exp).damages[0].expected == pytest.approx(base_dmg)

    req_icd_exp = expire_song_of_the_vigil(req_atk_exp, XIANGLING.character_id, window='icd')
    res3 = calculate_action(req_icd_exp.model_copy(update={
        'combat_events': [ReactionEvent(source_id=XIANGLING.character_id, reaction=Reaction.STELLAR_SWIRL, elements=['anemo', 'cryo'])],
    }))
    assert len(res3.energy_events) == 1
    assert res3.energy_events[0].amount == pytest.approx(8.0)
    assert res3.equipment_states[XIANGLING.character_id].effect('weapon:songofthevigil').atk_active is True


def test_song_of_the_vigil_9s_icd_and_12s_atk_boundaries_in_battle():
    party = [_battle_member(XIANGLING, 'songofthevigil', refinement=5), _battle_member(KAEYA, 'theflute', refinement=1)]
    out = simulate_battle(BattleRequest(
        party=party,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='kaeya'),
            ActionCommand(action='skill'),
            Wait(frames=700),
            Swap(actor='xiangling'),
            ActionCommand(action='skill'),
            Wait(frames=120),
        ])],
    ))
    assert out.completed, out.error
    icd_start = [e.frame for e in out.logs if e.kind == 'state' and e.details.get('key') == 'songofthevigil.icd']
    icd_expire = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details.get('key') == 'songofthevigil.icd']
    assert icd_start == [126]
    assert icd_expire == [666]  # 126 + 540 = 666 (9s)


# ---------------------------------------------------------------------------
# 4. 钢轮弓 compoundbow
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(('refinement', 'atk_per_stack'), [(1, 0.04), (5, 0.08)])
def test_compound_bow_stacks_on_hit_not_current_hit_and_expiry(refinement, atk_per_stack):
    party = [
        _member(YOIMIYA, 'compoundbow', refinement=refinement),
        _member(GANYU, 'compoundbow', refinement=1),
    ]
    na_action = YOIMIYA_DEF.action('normal_attack_1')
    ca_action = YOIMIYA_DEF.action('charged_attack')
    skill_action = YOIMIYA_DEF.action('skill')
    burst_action = YOIMIYA_DEF.action('burst')

    base_req = ActionRequest(party=party, active_index=0, action=na_action)
    base_na = calculate_action(base_req).damages[0].expected

    # 1) 第 1 次普攻命中：本段不吃新层，命中后叠到 1 层
    req1 = ActionRequest(party=party, active_index=0, action=na_action)
    snapshot = req1.model_dump()
    res1 = calculate_action(req1)
    assert req1.model_dump() == snapshot
    assert res1.damages[0].expected == pytest.approx(base_na)
    assert res1.equipment_states[YOIMIYA.character_id].effect('weapon:compoundbow').stacks == 1
    assert res1.equipment_states[YOIMIYA.character_id].effect('weapon:compoundbow').ready is False
    assert GANYU.character_id not in res1.equipment_states

    # 2) 限频内再次重击不叠层
    req_icd = apply_action_result(req1, res1).model_copy(update={'action': ca_action})
    res_icd = calculate_action(req_icd)
    assert res_icd.equipment_states[YOIMIYA.character_id].effect('weapon:compoundbow').stacks == 1

    # 3) 后台不叠层、未命中不叠层、战技与爆发命中不叠层
    req_ready = expire_compound_bow(req_icd, YOIMIYA.character_id, window='icd').model_copy(update={'action': na_action})
    assert calculate_action(req_ready.model_copy(update={'active_index': 1})).equipment_states[
        YOIMIYA.character_id].effect('weapon:compoundbow').stacks == 1
    assert calculate_action(req_ready.model_copy(update={'action': skill_action})).equipment_states[
        YOIMIYA.character_id].effect('weapon:compoundbow').stacks == 1
    assert calculate_action(req_ready.model_copy(update={'action': burst_action})).equipment_states[
        YOIMIYA.character_id].effect('weapon:compoundbow').stacks == 1
    assert calculate_action(req_ready.model_copy(update={'hit': False})).equipment_states[
        YOIMIYA.character_id].effect('weapon:compoundbow').stacks == 1

    # 4) 重击命中可叠层（第 2 层），继续叠到 4 层上限，且每次按精确 atk_per_stack * stacks 提升伤害
    res_ca = calculate_action(req_ready.model_copy(update={'action': ca_action}))
    assert res_ca.equipment_states[YOIMIYA.character_id].effect('weapon:compoundbow').stacks == 2
    cur = expire_compound_bow(apply_action_result(req_ready, res_ca), YOIMIYA.character_id, window='icd')
    for expected_stack in (3, 4, 4):
        r = calculate_action(cur)
        assert r.equipment_states[YOIMIYA.character_id].effect('weapon:compoundbow').stacks == expected_stack
        cur = expire_compound_bow(apply_action_result(cur, r), YOIMIYA.character_id, window='icd')

    assert calculate_action(cur).damages[0].expected == pytest.approx(
        _expected_atk_scaled_damage(base_req, base_na, atk_per_stack * 4)
    )

    # 5) 6 秒到期清零后重新从 1 层开始
    req_exp = expire_compound_bow(cur, YOIMIYA.character_id, window='stacks')
    assert req_exp.equipment_states[YOIMIYA.character_id].effect('weapon:compoundbow').stacks == 0
    res_restart = calculate_action(req_exp)
    assert res_restart.damages[0].expected == pytest.approx(base_na)
    assert res_restart.equipment_states[YOIMIYA.character_id].effect('weapon:compoundbow').stacks == 1


def test_compound_bow_18_frame_icd_and_6s_refresh_expiry_in_battle():
    # 精确验证 18 帧限频边界：第 0 帧命中叠到 1 层，第 17 帧命中不叠，第 18 帧命中叠到 2 层；
    # 之后 6 秒 (360 帧) 刷新并在第 378 帧到期清零。
    instant_hit = ActionTiming(duration_frames=1.0, hit_frames=[0.0], snapshot_frame=0.0)
    out = simulate_battle(BattleRequest(
        party=[_battle_member(YOIMIYA, 'compoundbow', refinement=5)],
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='aimed_shot', timing=instant_hit),  # frame 0 -> 1 层
            Wait(frames=16),                                         # end=1, +16 -> frame 17
            ActionCommand(action='aimed_shot', timing=instant_hit),  # frame 17 (限频内，不叠)
            ActionCommand(action='aimed_shot', timing=instant_hit),  # frame 18 (限频结束，叠到 2 层)
            Wait(frames=400),
        ])],
    ))
    assert out.completed, out.error
    stack_frames = [e.frame for e in out.logs if e.kind == 'state' and e.details.get('key') == 'compoundbow.stacks']
    exp_frames = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details.get('key') == 'compoundbow.stacks']
    assert stack_frames == [0, 18]
    assert exp_frames == [378]  # 18 + 360 = 378


@pytest.mark.parametrize(
    ('refinement', 'spd_per_stack'),
    [(1, 0.012), (5, 0.024)],
)
def test_compound_bow_attack_speed_exact_action_starts(refinement, spd_per_stack):
    # 独立算式推导宵宫 N1~N5 + N1 共 6 个动作的精确起始帧：
    # N1(35, q=24, hit=25/34), N2(26, q=17, hit=27), N3(39, q=25, hit=35),
    # N4(44, q=26, hit=21/36), N5(52, q=17, hit=27)
    n1_dur = 35  # 0 层
    n2_dur = _shorten_frames(26, 17, spd_per_stack * 1)  # frame 35 时 1 层 (N1 第 1 击于 25 帧叠)
    n3_dur = _shorten_frames(39, 25, spd_per_stack * 1)  # frame 61 时仍 1 层 (N2 于 62 帧才命中)
    n4_dur = _shorten_frames(44, 26, spd_per_stack * 3)  # frame 100 时 3 层 (N3 于 96 帧叠到 3 层)
    n5_dur = _shorten_frames(52, 17, spd_per_stack * 4)  # frame 141/143 时 4 层 (N4 第 1 击叠到 4 层)
    expected_starts = [0]
    for d in (n1_dur, n2_dur, n3_dur, n4_dur, n5_dur):
        expected_starts.append(expected_starts[-1] + d)

    out = simulate_battle(BattleRequest(
        party=[_battle_member(YOIMIYA, 'compoundbow', refinement=refinement)],
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            Wait(frames=60),
        ])],
    ))
    assert out.completed, out.error
    starts = [e.frame for e in out.logs if e.kind == 'action_start' and not e.details.get('background')]
    assert starts == expected_starts


# ---------------------------------------------------------------------------
# 5. 黑岩战弓 blackcliffwarbow
# ---------------------------------------------------------------------------


def test_blackcliff_warbow_mechanisms_isolation_and_stacks():
    # 与另外三把黑岩武器机制 ID 互不混用
    assert WARBOW_MECHANISMS[0]['id'] == 'weapon:blackcliffwarbow.attack'
    assert WARBOW_MECHANISMS[1]['id'] == 'weapon:blackcliffwarbow.expiry'
    all_ids = {
        m['id']
        for group in (LONGSWORD_MECHANISMS, SLASHER_MECHANISMS, POLE_MECHANISMS, WARBOW_MECHANISMS)
        for m in group
    }
    assert len(all_ids) == 8

    party = [_member(YOIMIYA, 'blackcliffwarbow', refinement=1), _member(FISCHL, 'blackcliffwarbow', refinement=5)]
    na_action = YOIMIYA_DEF.action('normal_attack_1')
    base_req = ActionRequest(party=party, active_index=0, action=na_action)
    base_dmg = calculate_action(base_req).damages[0].expected

    # 未击败敌人不叠层，且不修改输入请求
    snapshot = base_req.model_dump()
    res_no = calculate_action(base_req)
    assert base_req.model_dump() == snapshot
    assert YOIMIYA.character_id not in res_no.equipment_states

    # 击败敌人叠 3 层，第 4 层覆盖 slot 0；R1 每层 +12% 攻击力，3 层共 +36%
    cur = base_req
    for _ in range(4):
        step = cur.model_copy(update={
            'equipment_inputs': {YOIMIYA.character_id: {'weapon:blackcliffwarbow': BlackcliffInputs(enemy_defeated=True)}},
        })
        r = calculate_action(step)
        cur = apply_action_result(step, r)
    st = cur.equipment_states[YOIMIYA.character_id].effect('weapon:blackcliffwarbow')
    assert st.slots == [True, True, True]
    assert st.next_slot == 1
    assert FISCHL.character_id not in cur.equipment_states
    assert calculate_action(cur).damages[0].expected == pytest.approx(
        _expected_atk_scaled_damage(base_req, base_dmg, 0.36)
    )

    # 独立槽位到期后剩 2 层（+24% 攻击力）
    cur_exp = expire_blackcliff(cur, YOIMIYA.character_id, slot=0, key='blackcliffwarbow')
    assert cur_exp.equipment_states[YOIMIYA.character_id].effect('weapon:blackcliffwarbow').slots == [False, True, True]
    assert calculate_action(cur_exp).damages[0].expected == pytest.approx(
        _expected_atk_scaled_damage(base_req, base_dmg, 0.24)
    )
