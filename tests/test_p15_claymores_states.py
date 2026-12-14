"""五把四星双手剑（螭骨剑、钟剑、白影剑、千岩古剑、桂木斩长正）单元测试与按帧战斗测试。"""
import copy
import importlib

import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    ActionTiming,
    BattleRequest,
    HitContext,
    PartyMember,
    Rotation,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    record_combat_events,
    simulate_battle,
)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.action_log import TraceCollector
from gi_simulator.engine.health import settle_health
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.weapons.katsuragikiri_nagamasa.mechanics import (
    expire_katsuragikiri_nagamasa,
    regen_effects,
)
from gi_simulator.equipment.weapons.katsuragikiri_nagamasa.validation import (
    validate_passive as validate_nagamasa,
)
from gi_simulator.equipment.weapons.lithic.definition import mechanisms_for as lithic_mechanisms_for
from gi_simulator.equipment.weapons.lithic.validation import validate_passive as validate_lithic
from gi_simulator.equipment.weapons.prototype_rancour.definition import (
    mechanisms_for as rancour_mechanisms_for,
)
from gi_simulator.equipment.weapons.prototype_rancour.validation import (
    validate_passive as validate_rancour,
    validate_whiteblind_passive as validate_whiteblind,
)
from gi_simulator.equipment.weapons.serpent_spine.mechanics import (
    add_serpent_spine_stack,
    expire_serpent_spine_icd,
)
from gi_simulator.equipment.weapons.serpent_spine.validation import validate_passive as validate_spine
from gi_simulator.equipment.weapons.the_bell.mechanics import expire_the_bell
from gi_simulator.equipment.weapons.the_bell.validation import validate_passive as validate_bell
from gi_simulator.extensions.registry import equipment
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import ShieldEndEvent
from gi_simulator.models.health import HealthChange, HealthState
from gi_simulator.models.weapons import WeaponBuild


def _member(char_key, weapon_key, refinement=1):
    return PartyMember(
        character=load_character(char_key),
        weapon=WeaponBuild(key=weapon_key, level=90, ascension=6, refinement=refinement),
    )


def _skill(name='test_hit', multiplier=100.0, element=Element.NONE, damage_type='normal'):
    return Skill(name=name, multiplier=multiplier, element=element, damage_type=damage_type)


def _empty_action():
    return Skill(name='empty', multiplier=0.0, element=Element.NONE, damage_type='normal')


def _battle(party, sequence):
    return simulate_battle(BattleRequest(
        party=party,
        log_mode='full',
        rotations=[Rotation(steps=sequence)],
    ))


# ---------------------------------------------------------------------------
# 1. R1~R5 参数、描述校验、MECHANISMS 可解析、共享包与多人隔离
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('weapon_key,validator,expected_ranks', [
    ('serpentspine', validate_spine, [[6.0, 3.0], [7.0, 2.7], [8.0, 2.4], [9.0, 2.2], [10.0, 2.0]]),
    ('thebell', validate_bell, [[20.0, 45.0, 12.0], [23.0, 45.0, 15.0], [26.0, 45.0, 18.0], [29.0, 45.0, 21.0], [32.0, 45.0, 24.0]]),
    ('whiteblind', validate_whiteblind, [[6.0], [7.5], [9.0], [10.5], [12.0]]),
    ('lithicblade', validate_lithic, [[7.0, 3.0], [8.0, 4.0], [9.0, 5.0], [10.0, 6.0], [11.0, 7.0]]),
    ('katsuragikirinagamasa', validate_nagamasa, [[6.0, 3.0], [7.5, 3.5], [9.0, 4.0], [10.5, 4.5], [12.0, 5.0]]),
    ('prototyperancour', validate_rancour, [[4.0], [5.0], [6.0], [7.0], [8.0]]),
])
def test_refinement_parameters_and_validation(weapon_key, validator, expected_ranks):
    record = read_json(f'ChineseSimplified/weapons/{weapon_key}.json')
    actual = [validator(record[f'r{r}'], r) for r in range(1, 6)]
    assert actual == expected_ranks

    broken = copy.deepcopy(record['r1'])
    broken['description'] = '描述已改变'
    with pytest.raises(ValueError):
        validator(broken, 1)


def test_mechanisms_resolvable_and_shared_factories():
    for key in ('serpentspine', 'thebell', 'whiteblind', 'lithicblade', 'katsuragikirinagamasa', 'prototyperancour'):
        reg = equipment()[f'weapon:{key}']
        mech_mod, mech_attr = reg.mechanisms_loader.split(':')
        for mech in getattr(importlib.import_module(mech_mod), mech_attr):
            mod_name, attr = mech['implementation'].split(':')
            assert callable(getattr(importlib.import_module(mod_name), attr))

    spear_mechs = lithic_mechanisms_for('lithicspear', '千岩长枪')
    assert [m['id'] for m in spear_mechs] == ['weapon:lithicspear.liyue_party']
    assert spear_mechs[0]['name'] == '千岩长枪'

    wb_mechs = rancour_mechanisms_for('whiteblind', '6%/7.5%/9%/10.5%/12%')
    assert [m['id'] for m in wb_mechs] == ['weapon:whiteblind.stacks', 'weapon:whiteblind.expiry']


def test_request_immutability_and_multi_holder_isolation():
    party = [_member('diluc', 'whiteblind'), _member('beidou', 'whiteblind')]
    diluc_id = party[0].character.id
    beidou_id = party[1].character.id
    req = ActionRequest(
        party=party,
        caster_index=0,
        active_index=0,
        action=_skill(),
        hit_contexts=[HitContext(hit=True)],
    )
    snap = req.model_dump()
    res = calculate_action(req)
    assert req.model_dump() == snap  # 输入请求不被修改

    updated = apply_action_result(req, res)
    assert updated.equipment_states[diluc_id].effect('weapon:whiteblind').stacks == 1
    assert beidou_id not in updated.equipment_states


# ---------------------------------------------------------------------------
# 2. 螭骨剑 serpentspine
# ---------------------------------------------------------------------------

def test_serpent_spine_explicit_stacks_incoming_multiplier_and_icd():
    beidou = _member('beidou', 'serpentspine', refinement=1)  # +6% DMG, +3% incoming DMG per stack
    diluc = _member('diluc', 'verdict', refinement=1)
    beidou_id = beidou.character.id

    diluc_id = diluc.character.id

    req = ActionRequest(
        party=[beidou, diluc],
        caster_index=0,
        active_index=0,
        action=_empty_action(),
        health_states={
            beidou_id: HealthState(current=15000.0, maximum=15000.0),
            diluc_id: HealthState(current=15000.0, maximum=15000.0),
        },
    )
    snap = req.model_dump()
    for _ in range(6):
        req = add_serpent_spine_stack(req, beidou_id)
    assert req.equipment_states[beidou_id].effect('weapon:serpentspine').stacks == 5  # 上限 5 层

    # 原请求未修改
    assert snap['equipment_states'] == {}

    # 在场受击扣血：本次受击按减层前 5 层计算易伤 (1 + 5 * 0.03 = 1.15)，结算后减至 4 层
    hurt_req = req.model_copy(update={
        'caster_index': 0,
        'active_index': 0,
        'action': _empty_action(),
        'incoming_damage': 1000.0,
    })
    res1 = calculate_action(hurt_req)
    assert res1.incoming_damage_multiplier == pytest.approx(1.15)
    assert res1.incoming_damage_after_reduction == pytest.approx(1150.0)

    eff1 = ActionEffects()
    settle_health(hurt_req, [HealthChange(source_id=beidou_id, target_id=beidou_id, reason='damage', amount=-1150.0)], eff1)
    assert hurt_req.equipment_states[beidou_id].effect('weapon:serpentspine').stacks == 4
    assert hurt_req.equipment_states[beidou_id].effect('weapon:serpentspine').loss_ready is False

    # 1 秒限频内再次受击：易伤按当前 4 层 (1.12)，但不减层
    hurt_req2 = hurt_req.model_copy(update={'incoming_damage': 1000.0})
    res2 = calculate_action(hurt_req2)
    assert res2.incoming_damage_multiplier == pytest.approx(1.12)
    eff2 = ActionEffects()
    settle_health(hurt_req2, [HealthChange(source_id=beidou_id, target_id=beidou_id, reason='damage', amount=-1120.0)], eff2)
    assert hurt_req2.equipment_states[beidou_id].effect('weapon:serpentspine').stacks == 4

    # 后台受击不减层
    after_cd = expire_serpent_spine_icd(hurt_req2, beidou_id)
    off_field_hurt = after_cd.model_copy(update={'active_index': 1, 'caster_index': 0, 'incoming_damage': 1000.0})
    settle_health(off_field_hurt, [HealthChange(source_id=beidou_id, target_id=beidou_id, reason='damage', amount=-1000.0)], ActionEffects())
    assert off_field_hurt.equipment_states[beidou_id].effect('weapon:serpentspine').stacks == 4


def test_serpent_spine_battle_4s_ticker_off_field_and_loss_icd():
    party = [_member('beidou', 'serpentspine', refinement=1), _member('diluc', 'verdict', refinement=1)]
    beidou_id = party[0].character.id

    # 全程在场 480 帧 -> 第 240 帧与第 480 帧各叠 1 层 = 2 层
    out = _battle(party, [ActionCommand(actor='beidou', action='normal'), Wait(frames=480)])
    assert out.final_state['equipment'][str(beidou_id)]['effects']['weapon:serpentspine']['stacks'] == 2

    # 第 240 帧时在后台（第 0 帧切给迪卢克），之后切回北斗等待至 480 帧：240 帧不叠层，480 帧叠 1 层（且退场不清空）
    out_swap = _battle(party, [
        Swap(actor='diluc'),
        ActionCommand(actor='diluc', action='normal'),
        Wait(frames=300),
        Swap(actor='beidou'),
        ActionCommand(actor='beidou', action='normal'),
        Wait(frames=240),
    ])
    assert out_swap.final_state['equipment'][str(beidou_id)]['effects']['weapon:serpentspine']['stacks'] == 1

    # 受击减层 1 秒（60 帧）限频边界：第 500 帧后有 2 层；第 501 帧受击减至 1，59 帧内再次受击无效，60 帧后生效
    t_fast = ActionTiming(duration_frames=10, hit_frames=[1])
    out_loss = _battle(party, [
        Wait(frames=500),  # 2 层
        ActionCommand(actor='beidou', action='normal_attack_1', timing=t_fast, incoming_damage=1000.0),
        Wait(frames=30),
        ActionCommand(actor='beidou', action='normal_attack_1', timing=t_fast, incoming_damage=1000.0),  # 限频内，仍为 1 层
    ])
    assert out_loss.final_state['equipment'][str(beidou_id)]['effects']['weapon:serpentspine']['stacks'] == 1

    out_loss_after_icd = _battle(party, [
        Wait(frames=500),  # 2 层
        ActionCommand(actor='beidou', action='normal_attack_1', timing=t_fast, incoming_damage=1000.0),
        Wait(frames=65),  # > 60 帧（1 秒限频已过）
        ActionCommand(actor='beidou', action='normal_attack_1', timing=t_fast, incoming_damage=1000.0),  # 减至 0 层
    ])
    assert out_loss_after_icd.final_state['equipment'][str(beidou_id)]['effects']['weapon:serpentspine']['stacks'] == 0


# ---------------------------------------------------------------------------
# 3. 钟剑 thebell
# ---------------------------------------------------------------------------

def test_the_bell_holder_only_shield_buff_and_snapshot():
    diluc = _member('diluc', 'thebell', refinement=5)  # 32% HP shield, 45s CD, +24% DMG
    beidou = _member('beidou', 'verdict', refinement=1)
    diluc_id = diluc.character.id
    beidou_id = beidou.character.id

    max_hp = resolve_member_stats(ActionRequest(party=[diluc, beidou], caster_index=0, active_index=0, action=_empty_action()), 0)['hp']

    # 队友受击扣血不触发钟剑
    teammate_hurt = ActionRequest(
        party=[diluc, beidou],
        caster_index=1,
        active_index=1,
        action=_empty_action(),
        incoming_damage=1000.0,
        health_states={
            diluc_id: HealthState(current=max_hp, maximum=max_hp),
            beidou_id: HealthState(current=15000.0, maximum=15000.0),
        },
    )
    eff_teammate = ActionEffects()
    settle_health(teammate_hurt, [HealthChange(source_id=beidou_id, target_id=beidou_id, reason='damage', amount=-1000.0)], eff_teammate)
    assert diluc_id not in teammate_hurt.equipment_states

    # 装备者自己受击扣血：生成仅保护自己的护盾，吸收量 = max_hp * 32%
    holder_hurt = teammate_hurt.model_copy(deep=True).model_copy(update={'caster_index': 0, 'active_index': 0})
    eff_holder = ActionEffects()
    settle_health(holder_hurt, [HealthChange(source_id=diluc_id, target_id=diluc_id, reason='damage', amount=-1000.0)], eff_holder)
    assert len(eff_holder.emitted_events) == 1
    shield = eff_holder.emitted_events[0]
    assert shield.source_id == diluc_id
    assert shield.target_id == diluc_id
    assert shield.protects == 'target'
    assert shield.key == 'weapon:thebell'
    assert shield.element is None
    assert shield.absorption == pytest.approx(max_hp * 0.32)
    assert shield.duration == 10.0

    shielded_req = holder_hurt
    assert shielded_req.equipment_states[diluc_id].effect('weapon:thebell').shield_active is True
    assert shielded_req.equipment_states[diluc_id].effect('weapon:thebell').ready is False

    # 钟剑自己的护盾在后台也提供 +24% 增伤；队友不享受
    off_field_hit = shielded_req.model_copy(update={
        'caster_index': 0,
        'active_index': 1,
        'shielded': False,
        'action': Skill(name='s', multiplier=100.0, element=Element.PYRO, damage_type='skill'),
        'hit_contexts': [HitContext(hit=True)],
    })
    res_off_field = calculate_action(off_field_hit)
    assert any(u.name == '钟剑·叛逆的守护者' and u.values['damage_bonus'] == pytest.approx(0.24)
               for u in res_off_field.damages[0].buff_usages)

    # ShieldEndEvent 仅在 key 与 target_id 都匹配时清除 shield_active
    wrong_res = record_combat_events(
        off_field_hit,
        [ShieldEndEvent(source_id=diluc_id, key='weapon:thebell', target_id=beidou_id, reason='expired')],
    )
    after_wrong = apply_action_result(off_field_hit, wrong_res)
    assert after_wrong.equipment_states[diluc_id].effect('weapon:thebell').shield_active is True

    right_res = record_combat_events(
        after_wrong,
        [ShieldEndEvent(source_id=diluc_id, key='weapon:thebell', target_id=diluc_id, reason='expired')],
    )
    after_end = apply_action_result(after_wrong, right_res)
    assert after_end.equipment_states[diluc_id].effect('weapon:thebell').shield_active is False

    # 外部护盾（request.shielded=True）：在场时享受增伤，后台不享受
    ext_on_field = after_end.model_copy(update={
        'caster_index': 0,
        'active_index': 0,
        'shielded': True,
        'action': Skill(name='s', multiplier=100.0, element=Element.PYRO, damage_type='skill'),
        'hit_contexts': [HitContext(hit=True)],
    })
    assert any(u.name == '钟剑·叛逆的守护者' for u in calculate_action(ext_on_field).damages[0].buff_usages)

    ext_off_field = ext_on_field.model_copy(update={'active_index': 1})
    assert not any(u.name == '钟剑·叛逆的守护者' for u in calculate_action(ext_off_field).damages[0].buff_usages)

    # 45 秒限频显式恢复
    after_icd = expire_the_bell(after_end, diluc_id, 'icd')
    assert after_icd.equipment_states[diluc_id].effect('weapon:thebell').ready is True


def test_the_bell_battle_shield_expiry_and_45s_icd():
    party = [_member('diluc', 'thebell', refinement=1)]
    diluc_id = party[0].character.id

    # 第 0 帧受击生成 10 秒（600 帧）护盾；第 599 帧仍存在，第 600 帧到期移除
    out_active = _battle(party, [
        ActionCommand(actor='diluc', action='normal', incoming_damage=500.0),
        Wait(frames=500),
    ])
    assert out_active.final_state['equipment'][str(diluc_id)]['effects']['weapon:thebell']['shield_active'] is True

    out_expired = _battle(party, [
        ActionCommand(actor='diluc', action='normal', incoming_damage=500.0),
        Wait(frames=610),
    ])
    assert out_expired.final_state['equipment'][str(diluc_id)]['effects']['weapon:thebell']['shield_active'] is False
    # 45 秒（2700 帧）限频内再次受击不生成新护盾
    assert out_expired.final_state['equipment'][str(diluc_id)]['effects']['weapon:thebell']['ready'] is False


# ---------------------------------------------------------------------------
# 4. 白影剑 whiteblind
# ---------------------------------------------------------------------------

def test_whiteblind_stacks_icd_and_duration_boundary():
    party = [_member('noelle', 'whiteblind', refinement=5)]  # +12% ATK/DEF per stack, 0.5s (30f) ICD
    noelle_id = party[0].character.id

    # 0.5 秒（30 帧）限频边界：第 29 帧（<=30）不叠第 2 层；第 30 帧后可叠第 2 层
    t_fast = ActionTiming(duration_frames=10, hit_frames=[1])
    out_fast = _battle(party, [
        ActionCommand(actor='noelle', action='normal_attack_1', timing=t_fast),
        Wait(frames=15),
        ActionCommand(actor='noelle', action='normal_attack_1', timing=t_fast),  # hit at frame 26 (< 1 + 30)
    ])
    assert out_fast.final_state['equipment'][str(noelle_id)]['effects']['weapon:whiteblind']['stacks'] == 1

    out_exact = _battle(party, [
        ActionCommand(actor='noelle', action='normal_attack_1', timing=t_fast),
        Wait(frames=25),
        ActionCommand(actor='noelle', action='normal_attack_1', timing=t_fast),  # hit at frame 36 (> 1 + 30)
    ])
    assert out_exact.final_state['equipment'][str(noelle_id)]['effects']['weapon:whiteblind']['stacks'] == 2

    # 6 秒（360 帧）到期
    out_expired = _battle(party, [
        ActionCommand(actor='noelle', action='normal_attack_1', timing=t_fast),
        Wait(frames=365),
    ])
    assert out_expired.final_state['equipment'][str(noelle_id)]['effects']['weapon:whiteblind']['stacks'] == 0


# ---------------------------------------------------------------------------
# 5. 千岩古剑 lithicblade
# ---------------------------------------------------------------------------

def test_lithic_blade_liyue_count_zibai_off_field_and_zero_observe():
    # 2 位璃月角色（重云 + 香菱），且装备者重云在后台也生效
    party_2 = [
        _member('chongyun', 'lithicblade', refinement=1),  # +7% ATK, +3% CR per stack
        _member('xiangling', 'thecatch', refinement=5),
        _member('bennett', 'aquilafavonia', refinement=1),
        _member('kaedeharakazuha', 'freedomsworn', refinement=1),
    ]
    req_2 = ActionRequest(
        party=party_2,
        caster_index=0,
        active_index=2,  # 装备者在后台
        action=_skill(damage_type='skill'),
        hit_contexts=[HitContext(hit=True)],
    )
    res_2 = calculate_action(req_2)
    usages_2 = [u for u in res_2.damages[0].buff_usages if u.name.startswith('千岩古剑·千岩诀·同心')]
    assert len(usages_2) == 1
    assert usages_2[0].values['attack_percent'] == pytest.approx(0.14)
    assert usages_2[0].values['crit_rate'] == pytest.approx(0.06)

    # 兹白也计入璃月角色（4 位璃月：重云 + 香菱 + 钟离 + 兹白 = 4 层）
    party_4 = [
        _member('chongyun', 'lithicblade', refinement=5),  # +11% ATK, +7% CR per stack
        _member('xiangling', 'thecatch', refinement=5),
        _member('zhongli', 'favoniuslance', refinement=5),
        PartyMember(character=load_character('zibai'), weapon=WeaponBuild(key='aquilafavonia', level=90, ascension=6, refinement=1)),
    ]
    req_4 = req_2.model_copy(update={'party': party_4, 'active_index': 0})
    res_4 = calculate_action(req_4)
    usages_4 = [u for u in res_4.damages[0].buff_usages if u.name.startswith('千岩古剑·千岩诀·同心')]
    assert len(usages_4) == 1
    assert usages_4[0].values['attack_percent'] == pytest.approx(0.44)
    assert usages_4[0].values['crit_rate'] == pytest.approx(0.28)

    # 没有璃月角色时 observe
    party_0 = [_member('diluc', 'lithicblade', refinement=1), _member('bennett', 'aquilafavonia', refinement=1)]
    trace = TraceCollector(mode='full')
    req_0 = ActionRequest(
        party=party_0,
        caster_index=0,
        active_index=0,
        action=_skill(),
        hit_contexts=[HitContext(hit=True)],
    )
    calculate_action(req_0, explanation=trace)
    assert any(
        ev.source == 'weapon:lithicblade' and ev.status == 'skipped' and ev.details.get('reason') == 'no_liyue_members'
        for ev in trace.entries
    )


# ---------------------------------------------------------------------------
# 6. 桂木斩长正 katsuragikirinagamasa
# ---------------------------------------------------------------------------

def test_nagamasa_skill_buff_drain_and_delayed_regen():
    party = [_member('beidou', 'katsuragikirinagamasa', refinement=5), _member('diluc', 'verdict', refinement=1)]
    beidou_id = party[0].character.id

    # 普攻命中不触发能量流转，也不享受战技增伤
    normal_req = ActionRequest(
        party=party,
        caster_index=0,
        active_index=0,
        action=_skill(damage_type='normal'),
        hit_contexts=[HitContext(hit=True)],
    )
    res_normal = calculate_action(normal_req)
    assert res_normal.energy_events == []
    assert not any(u.name == '桂木斩长正·名士振舞' for u in res_normal.damages[0].buff_usages)

    # 元素战技未命中不触发能量流转
    miss_req = normal_req.model_copy(update={
        'action': _skill(damage_type='skill'),
        'hit_contexts': [HitContext(hit=False)],
    })
    res_miss = calculate_action(miss_req)
    assert res_miss.energy_events == []

    # 后台元素战技命中：享受 +12% 战技增伤（live），立即流失 3 点能量，进入 10 秒限频
    skill_hit_req = miss_req.model_copy(update={'active_index': 1, 'hit_contexts': [HitContext(hit=True)]})
    res_skill = calculate_action(skill_hit_req)
    assert any(
        u.name == '桂木斩长正·名士振舞' and u.values['damage_bonus'] == pytest.approx(0.12)
        for u in res_skill.damages[0].buff_usages
    )
    assert len(res_skill.energy_events) == 1
    assert res_skill.energy_events[0].kind == 'energy_drain'
    assert res_skill.energy_events[0].amount == 3

    after_skill = apply_action_result(skill_hit_req, res_skill)
    assert after_skill.equipment_states[beidou_id].effect('weapon:katsuragikirinagamasa').ready is False

    # 显式单次延迟回能效果：R5 为 5 点
    effects = regen_effects(after_skill, beidou_id)
    assert len(effects.energy_events) == 1
    assert effects.energy_events[0].kind == 'direct_energy'
    assert effects.energy_events[0].amount == 5.0

    # 限频内再次战技命中不触发，过期后恢复
    res_icd = calculate_action(after_skill)
    assert res_icd.energy_events == []
    after_cd = expire_katsuragikiri_nagamasa(after_skill, beidou_id)
    assert after_cd.equipment_states[beidou_id].effect('weapon:katsuragikirinagamasa').ready is True


def test_nagamasa_battle_regen_after_switch():
    party = [_member('chongyun', 'katsuragikirinagamasa', refinement=5), _member('diluc', 'verdict', refinement=1)]
    chongyun_id = party[0].character.id

    # 重云施放战技后立刻切人给迪卢克，第 2、4、6 秒（+120/240/360 帧）依然正常回能
    out = _battle(party, [
        ActionCommand(actor='chongyun', action='skill'),
        Swap(actor='diluc'),
        ActionCommand(actor='diluc', action='normal'),
        Wait(frames=400),
    ])
    nagamasa_logs = [
        (e.frame, e.details.get('before'), e.details.get('after'))
        for e in out.logs
        if e.kind == 'energy' and e.actor == chongyun_id and e.details.get('reason') == '桂木斩长正·名士振舞'
    ]
    # 第 36 帧战技命中流失 3 点（40 -> 37），第 156/276/396 帧各恢复 5 点（上限 40）
    assert len(nagamasa_logs) == 4
    assert nagamasa_logs[0] == (36, 40.0, 37.0)
    assert nagamasa_logs[1][0] == 156
    assert nagamasa_logs[2][0] == 276
    assert nagamasa_logs[3][0] == 396
