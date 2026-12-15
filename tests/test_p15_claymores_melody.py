"""五把四星双手剑（下落攻击、反应与星烁类）验收测试。"""
import copy
import importlib

import pytest
from enka.enums.gi import Element, FightPropType

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    Enemy,
    PartyMember,
    Rotation,
    SimulationRequest,
    Skill,
    SkillAction,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    simulate_battle,
)
from gi_simulator.catalog.characters import AINO, BEIDOU, DILUC, GAMING, KAVEH, LAUMA, SANDRONE
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.effects import apply_equipment_changes
from gi_simulator.equipment.runtime import party_dispatch
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.blade_of_atonement.mechanics import expire_blade_of_atonement
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.equipment.weapons.flame_forged_insight.mechanics import expire_flame_forged_insight
from gi_simulator.equipment.weapons.forged_by_the_golden_melody.mechanics import expire_golden_melody
from gi_simulator.equipment.weapons.forged_by_the_golden_melody.models import ForgedByTheGoldenMelodyState
from gi_simulator.equipment.weapons.fruitful_hook.mechanics import expire_fruitful_hook
from gi_simulator.equipment.weapons.master_key.mechanics import expire_master_key
from gi_simulator.extensions.registry import equipment_registration
from gi_simulator.models.actions import ActionEffects, HitContext
from gi_simulator.models.battle import ScheduledEvent
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.weapons import WeaponBuild


def _member(character, weapon_key, refinement=1, *, buffs=None):
    char_key = character.key if hasattr(character, 'key') else character
    return PartyMember(
        character=load_character(char_key),
        weapon=WeaponBuild(key=weapon_key, refinement=refinement),
        buffs=list(buffs or ()),
    )


def _enemy():
    return Enemy(level=90)


def _skill_action(character, key='normal', level=1):
    return SkillAction(character_id=character.character_id, character_key=character.key, key=key, level=level)


def _dispatch_reaction(request, event):
    effects = ActionEffects()
    updated = request.model_copy(deep=True)
    changes = party_dispatch(updated, 'on_event', event)
    apply_equipment_changes(updated, changes, effects)
    return updated, effects


def _reaction_event(source_id, reaction, elements, *, ongoing=False):
    return ReactionEvent(source_id=source_id, reaction=reaction, elements=elements, ongoing=ongoing)


# ---------------------------------------------------------------------------
# 通用：R1～R5 参数与描述校验
# ---------------------------------------------------------------------------


@pytest.mark.parametrize('weapon_key, r1_params, r5_params', [
    ('fruitfulhook', [16.0, 16.0], [32.0, 32.0]),
    ('flameforgedinsight', [12.0, 60.0], [24.0, 120.0]),
    ('masterkey', [60.0, 60.0], [120.0, 120.0]),
    ('bladeofatonement', [64.0, 16.0], [128.0, 32.0]),
    ('forgedbythegoldenmelody', [18.0, 120.0, 28.0], [36.0, 240.0, 56.0]),
])
def test_refinement_parameters_and_description_validation(weapon_key, r1_params, r5_params):
    reg = equipment_registration(f'weapon:{weapon_key}')
    mod_name, fn_name = reg.passive_validator.split(':')
    validator = getattr(importlib.import_module(mod_name), fn_name)
    record = read_weapon_data(weapon_key)[0]
    for refinement in range(1, 6):
        params = validator(record[f'r{refinement}'], refinement)
        if refinement == 1:
            assert params == pytest.approx(r1_params)
        elif refinement == 5:
            assert params == pytest.approx(r5_params)

    mutated = copy.deepcopy(record['r1'])
    mutated['description'] = mutated['description'] + '（已篡改）'
    with pytest.raises(ValueError):
        validator(mutated, 1)


# ---------------------------------------------------------------------------
# 1. 硕果钩 fruitfulhook
# ---------------------------------------------------------------------------


def test_fruitfulhook_plunge_crit_and_hit_bonus_explicit():
    gaming = _member(GAMING, 'fruitfulhook', refinement=5)
    request = ActionRequest(
        party=[gaming],
        enemy=_enemy(),
        action=_skill_action(GAMING, 'high_plunge'),
    )
    snapshot = request.model_dump()

    def usages_of(req, action_key):
        out = calculate_action(
            req.model_copy(update={
                'action': _skill_action(GAMING, action_key),
                'hit_contexts': [HitContext(hit=True, critical=False)],
            }),
        )
        return out, [u for u in out.damages[0].buff_usages if u.name == '硕果钩·坠枝之重']

    # 下落攻击本身享有 32% 暴击率，但不吃尚未触发的 32% 增伤
    _, plunge_usages = usages_of(request, 'high_plunge')
    assert len(plunge_usages) == 1
    assert plunge_usages[0].values == {'crit_rate': pytest.approx(0.32)}

    # 普攻不吃下落暴击率
    _, normal_usages = usages_of(request, 'normal_attack_1')
    assert normal_usages == []

    # 未命中下落攻击不触发增伤
    miss_out = calculate_action(request.model_copy(update={
        'hit_contexts': [HitContext(hit=False, critical=False)],
    }))
    after_miss = apply_action_result(request, miss_out)
    assert after_miss.equipment_states.get(GAMING.character_id, EquipmentState()).effect('weapon:fruitfulhook').active is False

    # 命中下落攻击：本段不吃增伤，但之后普攻/重击/下落吃 32% 增伤，爆发不吃
    hit_out, _ = usages_of(request, 'high_plunge')
    after_hit = apply_action_result(request, hit_out)
    assert after_hit.equipment_states[GAMING.character_id].effect('weapon:fruitfulhook').active is True

    _, normal_after = usages_of(after_hit, 'normal_attack_1')
    assert normal_after[0].values == {'damage_bonus': pytest.approx(0.32)}

    _, plunge_after = usages_of(after_hit, 'high_plunge')
    assert {k: v for u in plunge_after for k, v in u.values.items()} == {
        'crit_rate': pytest.approx(0.32),
        'damage_bonus': pytest.approx(0.32),
    }

    _, burst_after = usages_of(after_hit, 'burst')
    assert burst_after == []

    # 到期后增伤失效，暴击率仍常驻
    expired = expire_fruitful_hook(after_hit, GAMING.character_id)
    assert expired.equipment_states[GAMING.character_id].effect('weapon:fruitfulhook').active is False
    assert usages_of(expired, 'normal_attack_1')[1] == []
    assert usages_of(expired, 'high_plunge')[1][0].values == {'crit_rate': pytest.approx(0.32)}
    # 原请求未被修改
    assert request.model_dump() == snapshot


def test_fruitfulhook_battle_boundary_and_refresh():
    party = [_member(GAMING, 'fruitfulhook', refinement=5)]
    # 第一次高空下落命中 -> 10 秒（600 帧）窗口；620 帧后普攻失效
    out = simulate_battle(BattleRequest(
        party=party,
        seed=0,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='high_plunge'),
            Wait(frames=620),
            ActionCommand(action='normal_attack_1'),
        ])],
    ))
    assert out.completed, out.error
    dmgs = [e for e in out.logs if e.kind == 'damage']
    first_usages = {u['name']: u['values'] for u in dmgs[0].details.get('buff_usages', [])}
    assert first_usages['硕果钩·坠枝之重'] == {'crit_rate': pytest.approx(0.32)}
    last_usages = dmgs[-1].details.get('buff_usages', [])
    assert not any(u['name'] == '硕果钩·坠枝之重' for u in last_usages)

    # 在 500 帧再次下落命中刷新，之后 400 帧内（共 900 帧）普攻仍吃到 0.32 增伤
    out_refresh = simulate_battle(BattleRequest(
        party=party,
        seed=0,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='high_plunge'),
            Wait(frames=500),
            ActionCommand(action='high_plunge'),
            Wait(frames=400),
            ActionCommand(action='normal_attack_1'),
        ])],
    ))
    assert out_refresh.completed, out_refresh.error
    last_refresh_usages = [e for e in out_refresh.logs if e.kind == 'damage'][-1].details.get('buff_usages', [])
    assert any(u['name'] == '硕果钩·坠枝之重' and u['values'].get('damage_bonus') == pytest.approx(0.32)
               for u in last_refresh_usages)


# ---------------------------------------------------------------------------
# 2. 拾慧铸熔 flameforgedinsight
# ---------------------------------------------------------------------------


def test_flameforgedinsight_triggers_icd_and_non_enemy_exclusion():
    beidou = _member(BEIDOU, 'flameforgedinsight', refinement=5,
                     buffs=[Buff(name='er', energy_recharge=100.0)])
    kaveh = _member(KAVEH, 'flameforgedinsight', refinement=1)
    request = ActionRequest(
        party=[beidou, kaveh], enemy=_enemy(),
        action=_skill_action(KAVEH), caster_index=1, active_index=1,
    )

    # 非触发反应（超载、超绽放、烈绽放）不触发
    for bad_reaction, elems in [
        (Reaction.OVERLOADED, [Element.PYRO, Element.ELECTRO]),
        (Reaction.HYPERBLOOM, [Element.DENDRO, Element.HYDRO, Element.ELECTRO]),
        (Reaction.BURGEON, [Element.DENDRO, Element.HYDRO, Element.PYRO]),
    ]:
        after, effects = _dispatch_reaction(request, _reaction_event(BEIDOU.character_id, bad_reaction, elems))
        assert effects.energy_events == []
        assert after.equipment_states.get(BEIDOU.character_id, EquipmentState()).effect('weapon:flameforgedinsight').active is False

    # 后台北斗触发感电：恢复固定 24 点能量，精通 +120（不乘 200% 充能）
    after_ec, effects = _dispatch_reaction(
        request, _reaction_event(BEIDOU.character_id, Reaction.ELECTRO_CHARGED, [Element.HYDRO, Element.ELECTRO])
    )
    assert len(effects.energy_events) == 1
    assert effects.energy_events[0].amount == pytest.approx(24.0)
    assert effects.energy_events[0].target_id == BEIDOU.character_id
    stats_beidou = resolve_member_stats(after_ec, 0)
    base_beidou = resolve_member_stats(request, 0)
    assert stats_beidou['elemental_mastery'] - base_beidou['elemental_mastery'] == pytest.approx(120.0)
    # 隔离性：卡维不受影响
    assert after_ec.equipment_states.get(KAVEH.character_id, EquipmentState()).effect('weapon:flameforgedinsight').active is False

    # 限频内再次触发不回能
    _, effects2 = _dispatch_reaction(
        after_ec, _reaction_event(BEIDOU.character_id, Reaction.CRYSTALLIZE, [Element.GEO, Element.HYDRO])
    )
    assert effects2.energy_events == []

    # 15 秒冷却结束后可再次触发
    after_icd = expire_flame_forged_insight(after_ec, BEIDOU.character_id, window='icd')
    _, effects3 = _dispatch_reaction(
        after_icd, _reaction_event(BEIDOU.character_id, Reaction.LUNAR_CRYSTALLIZE, [Element.GEO, Element.HYDRO])
    )
    assert len(effects3.energy_events) == 1
    assert effects3.energy_events[0].amount == pytest.approx(24.0)


def test_flameforgedinsight_battle_fixed_energy_and_15s_icd():
    # 充能 200% 的北斗，初始能量 0，验证固定 24 回能不乘充能，以及 899 帧内不重复、900 帧后可再次触发
    beidou = _member(BEIDOU, 'flameforgedinsight', refinement=5,
                     buffs=[Buff(name='er', energy_recharge=100.0)])
    out = simulate_battle(BattleRequest(
        party=[beidou],
        seed=0,
        log_mode='full',
        equipment_states={BEIDOU.character_id: EquipmentState(energy=0.0)},
        external_events=[
            ScheduledEvent(frame=10, event=_reaction_event(BEIDOU.character_id, Reaction.ELECTRO_CHARGED, [Element.HYDRO, Element.ELECTRO])),
            ScheduledEvent(frame=909, event=_reaction_event(BEIDOU.character_id, Reaction.ELECTRO_CHARGED, [Element.HYDRO, Element.ELECTRO])),
            ScheduledEvent(frame=910, event=_reaction_event(BEIDOU.character_id, Reaction.ELECTRO_CHARGED, [Element.HYDRO, Element.ELECTRO])),
        ],
        rotations=[Rotation(steps=[Wait(frames=920)])],
    ))
    assert out.completed, out.error
    energy_logs = [(e.frame, e.details['after'] - e.details['before']) for e in out.logs
                   if e.kind == 'energy' and e.details.get('reason') == '拾慧铸熔']
    assert energy_logs == [(10, pytest.approx(24.0)), (910, pytest.approx(24.0))]
    assert out.final_state['equipment'][str(BEIDOU.character_id)]['energy'] == pytest.approx(48.0)


# ---------------------------------------------------------------------------
# 3. 万能钥匙 masterkey
# ---------------------------------------------------------------------------


def test_masterkey_enemy_filter_and_moonsign_ascendant():
    aino = _member(AINO, 'masterkey', refinement=5)
    kaveh = _member(KAVEH, 'masterkey', refinement=1)
    lauma = PartyMember(character=load_character('lauma'))
    req_nascent = ActionRequest(
        party=[aino, kaveh],
        enemy=_enemy(),
        action=_skill_action(KAVEH),
        caster_index=1,
        active_index=1,  # 爱诺在后台（1 名月兆角色：初辉）
    )

    # 超绽放 / 烈绽放（草原核反应）和持续燃烧跳伤不触发
    for bad in [
        _reaction_event(AINO.character_id, Reaction.HYPERBLOOM, [Element.DENDRO, Element.HYDRO, Element.ELECTRO]),
        _reaction_event(AINO.character_id, Reaction.BURGEON, [Element.DENDRO, Element.HYDRO, Element.PYRO]),
        _reaction_event(AINO.character_id, Reaction.BURNING, [Element.PYRO, Element.DENDRO], ongoing=True),
    ]:
        after_bad, _ = _dispatch_reaction(req_nascent, bad)
        assert after_bad.equipment_states.get(AINO.character_id, EquipmentState()).effect('weapon:masterkey').active is False

    # 碎冰反应在敌人身上触发 -> 后台也生效，基础 +120 EM
    after_shatter, _ = _dispatch_reaction(
        req_nascent, _reaction_event(AINO.character_id, Reaction.SHATTER, [Element.CRYO])
    )
    assert after_shatter.equipment_states[AINO.character_id].effect('weapon:masterkey').active is True
    base_em = resolve_member_stats(req_nascent, 0)['elemental_mastery']
    assert resolve_member_stats(after_shatter, 0)['elemental_mastery'] - base_em == pytest.approx(120.0)
    # 隔离性：卡维未触发
    assert after_shatter.equipment_states.get(KAVEH.character_id, EquipmentState()).effect('weapon:masterkey').active is False

    # 满辉（加入第 2 名月兆角色 菈乌玛 -> moonsign_level=2）：读取属性时额外 +120 EM（共 +240 EM）
    req_ascendant = after_shatter.model_copy(update={'party': [aino, lauma]})
    assert resolve_member_stats(req_ascendant, 0)['elemental_mastery'] - base_em == pytest.approx(240.0)

    # 到期失效
    expired = expire_master_key(req_ascendant, AINO.character_id)
    assert resolve_member_stats(expired, 0)['elemental_mastery'] == pytest.approx(base_em)


def test_masterkey_battle_12s_expiry_and_refresh():
    aino = _member(AINO, 'masterkey', refinement=5)
    out = simulate_battle(BattleRequest(
        party=[aino],
        seed=0,
        log_mode='full',
        external_events=[
            ScheduledEvent(frame=10, event=_reaction_event(AINO.character_id, Reaction.BLOOM, [Element.DENDRO, Element.HYDRO])),
            ScheduledEvent(frame=720, event=_reaction_event(AINO.character_id, Reaction.BLOOM, [Element.DENDRO, Element.HYDRO])),
        ],
        rotations=[Rotation(steps=[Wait(frames=1450)])],
    ))
    assert out.completed, out.error
    # 720 帧刷新，持续到 1440 帧，1450 帧时已失效
    st = out.final_state['equipment'][str(AINO.character_id)]['effects']['weapon:masterkey']
    assert st['active'] is False


# ---------------------------------------------------------------------------
# 4. 救赎之斩 bladeofatonement
# ---------------------------------------------------------------------------


def test_bladeofatonement_independent_windows_and_gadget_reactions():
    beidou = _member(BEIDOU, 'bladeofatonement', refinement=5)
    diluc = _member(DILUC, 'bladeofatonement', refinement=1)
    request = ActionRequest(
        party=[beidou, diluc], enemy=_enemy(),
        action=_skill_action(DILUC), caster_index=1, active_index=1,
    )

    base_stats = resolve_member_stats(request, 0)
    base_atk = base_stats['attack']
    base_em = base_stats['elemental_mastery']
    base_atk_val = (
        beidou.character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
        + resolve_weapon_properties(beidou.weapon)[1]
    )

    # 1) 超绽放（草原核反应）无敌人过滤，仍触发精通 +128，但不触发攻击力
    after_hb, _ = _dispatch_reaction(
        request, _reaction_event(BEIDOU.character_id, Reaction.HYPERBLOOM, [Element.DENDRO, Element.HYDRO, Element.ELECTRO])
    )
    s_hb = resolve_member_stats(after_hb, 0)
    assert s_hb['elemental_mastery'] - base_em == pytest.approx(128.0)
    assert s_hb['attack'] == pytest.approx(base_atk)

    # 2) 普通技能命中（无星烁反应事件）不触发
    action_req = ActionRequest(party=[beidou, diluc], enemy=_enemy(), action=_skill_action(BEIDOU, 'skill'))
    after_direct = apply_action_result(action_req, calculate_action(action_req))
    assert after_direct.equipment_states.get(BEIDOU.character_id, EquipmentState()).effect('weapon:bladeofatonement').em_active is False
    assert after_direct.equipment_states.get(BEIDOU.character_id, EquipmentState()).effect('weapon:bladeofatonement').atk_active is False

    # 3) 星超导反应同时触发精通 +128 与攻击力 +32%
    after_stellar, _ = _dispatch_reaction(
        request, _reaction_event(BEIDOU.character_id, Reaction.STELLAR_CONDUCT, [Element.CRYO, Element.ELECTRO])
    )
    s_st = resolve_member_stats(after_stellar, 0)
    assert s_st['elemental_mastery'] - base_em == pytest.approx(128.0)
    assert s_st['attack'] - base_atk == pytest.approx(base_atk_val * 0.32)

    # 4) 两个窗口各自到期，互不影响
    only_atk = expire_blade_of_atonement(after_stellar, BEIDOU.character_id, window='em')
    s_only_atk = resolve_member_stats(only_atk, 0)
    assert s_only_atk['elemental_mastery'] == pytest.approx(base_em)
    assert s_only_atk['attack'] - base_atk == pytest.approx(base_atk_val * 0.32)

    neither = expire_blade_of_atonement(only_atk, BEIDOU.character_id, window='atk')
    s_neither = resolve_member_stats(neither, 0)
    assert s_neither['attack'] == pytest.approx(base_atk)
    assert neither.equipment_states.get(DILUC.character_id, EquipmentState()).effect('weapon:bladeofatonement').atk_active is False


# ---------------------------------------------------------------------------
# 5. 金律铸影 forgedbythegoldenmelody
# ---------------------------------------------------------------------------


def test_forgedbythegoldenmelody_rotation_contrapuntal_and_stellar_direct():
    sandrone = _member(SANDRONE, 'forgedbythegoldenmelody', refinement=5)

    # 第 0 帧：攻击力乐章 (+36% ATK)；第 10 帧触发星超导 -> 叠加攻击力复调 (+36% ATK)
    # 第 600 帧：切为精通乐章 (+240 EM)，复调仍为攻击力至 730 帧结束
    # 第 730 帧：触发星扩散 -> 复调冷却恰好 12s (720 帧) 就绪，获得精通复调 (+240 EM)
    # 第 1200 帧：切为星烁增伤乐章 (+56% 星烁伤害)
    out = simulate_battle(BattleRequest(
        party=[sandrone],
        seed=0,
        log_mode='full',
        external_events=[
            ScheduledEvent(frame=10, event=_reaction_event(SANDRONE.character_id, Reaction.STELLAR_CONDUCT, [Element.CRYO, Element.ELECTRO])),
            ScheduledEvent(frame=100, event=_reaction_event(SANDRONE.character_id, Reaction.STELLAR_SWIRL, [Element.ANEMO, Element.CRYO])),
            ScheduledEvent(frame=730, event=_reaction_event(SANDRONE.character_id, Reaction.STELLAR_SWIRL, [Element.ANEMO, Element.CRYO])),
        ],
        rotations=[Rotation(steps=[Wait(frames=1250)])],
    ))
    assert out.completed, out.error

    # 验证第 1250 帧状态：当前乐章为 stellar，复调为 em
    st = out.final_state['equipment'][str(SANDRONE.character_id)]['effects']['weapon:forgedbythegoldenmelody']
    assert st['movement'] == 'stellar'
    assert st['contra_movement'] == 'em'
    assert st['contra_ready'] is False

    # 验证星烁乐章（+56%）对直接星烁伤害生效
    eq_states = {
        SANDRONE.character_id: EquipmentState(effects={
            'weapon:forgedbythegoldenmelody': ForgedByTheGoldenMelodyState(
                movement='stellar', contra_movement='em', contra_ready=False,
            ),
        }),
    }
    _, _, _, (_, em_val, stellar_val) = resolve_weapon_properties(sandrone.weapon)
    assert em_val == pytest.approx(240.0)
    assert stellar_val == pytest.approx(56.0)
    direct_stellar = Skill(
        name='direct_stellar', element=Element.CRYO, scaling_stat='attack',
        damage_type='skill', multiplier=100.0, reaction_damage=Reaction.STELLAR_CONDUCT,
    )
    dmg_res = calculate_damage(SimulationRequest(
        character=sandrone.character,
        weapon=sandrone.weapon,
        skill=direct_stellar,
        enemy=_enemy(),
        equipment_state=eq_states[SANDRONE.character_id],
    ))
    assert any(u.name == '金律铸影·谐律乐章' and u.values.get('reaction.damage_bonus') == pytest.approx(0.56)
               for u in dmg_res.contributions[0].buff_usages)

    # 显式到期接口检查
    req_stellar = ActionRequest(
        party=[sandrone], enemy=_enemy(), action=_skill_action(SANDRONE), equipment_states=eq_states,
    )
    expired_contra = expire_golden_melody(req_stellar, SANDRONE.character_id, window='contra')
    assert expired_contra.equipment_states[SANDRONE.character_id].effect('weapon:forgedbythegoldenmelody').contra_movement is None
