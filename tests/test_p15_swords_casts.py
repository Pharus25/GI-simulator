"""五把四星单手剑（弥坚骨、厄水之祸、织月者的曙色、熔猎异端之刃、银釭）单元测试与按帧战斗测试。"""
import copy
import importlib

import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    FollowupAction,
    HitContext,
    PartyMember,
    Rotation,
    Skill,
    SkillAction,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.weapons.calamity_of_eshu.validation import validate_passive as validate_eshu
from gi_simulator.equipment.weapons.heretics_molten_blade.mechanics import (
    expire_heretics_molten_blade,
    record_heretics_distance,
)
from gi_simulator.equipment.weapons.heretics_molten_blade.validation import validate_passive as validate_heretics
from gi_simulator.equipment.weapons.moonweavers_dawn.mechanics import holder_energy_max
from gi_simulator.equipment.weapons.moonweavers_dawn.validation import validate_passive as validate_moonweaver
from gi_simulator.equipment.weapons.silverlight.mechanics import expire_silverlight
from gi_simulator.equipment.weapons.silverlight.validation import validate_passive as validate_silverlight
from gi_simulator.equipment.weapons.sturdy_bone.mechanics import activate_sturdy_bone, expire_sturdy_bone
from gi_simulator.equipment.weapons.sturdy_bone.validation import validate_passive as validate_sturdy
from gi_simulator.extensions.registry import equipment
from gi_simulator.models.weapons import WeaponBuild


def _member(char_key, weapon_key, refinement=1):
    return PartyMember(
        character=load_character(char_key),
        weapon=WeaponBuild(key=weapon_key, level=90, ascension=6, refinement=refinement),
    )


def _skill(name='test_hit', multiplier=100.0, element=Element.NONE, damage_type='normal'):
    return Skill(name=name, multiplier=multiplier, element=element, damage_type=damage_type)


# ---------------------------------------------------------------------------
# 1. R1~R5 参数、描述校验、MECHANISMS 可解析、请求隔离与多人隔离
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('weapon_key,validator,expected_ranks', [
    ('sturdybone', validate_sturdy, [[16.0], [20.0], [24.0], [28.0], [32.0]]),
    ('calamityofeshu', validate_eshu, [[20.0, 8.0], [25.0, 10.0], [30.0, 12.0], [35.0, 14.0], [40.0, 16.0]]),
    ('moonweaversdawn', validate_moonweaver, [
        [20.0, 16.0, 28.0],
        [25.0, 20.0, 35.0],
        [30.0, 24.0, 42.0],
        [35.0, 28.0, 49.0],
        [40.0, 32.0, 56.0],
    ]),
    ('hereticsmoltenblade', validate_heretics, [
        [18.0, 36.0],
        [22.5, 45.0],
        [27.0, 54.0],
        [31.5, 63.0],
        [36.0, 72.0],
    ]),
    ('silverlight', validate_silverlight, [[52.0], [65.0], [78.0], [91.0], [104.0]]),
])
def test_refinement_parameters_and_validation(weapon_key, validator, expected_ranks):
    record = read_json(f'ChineseSimplified/weapons/{weapon_key}.json')
    actual = [validator(record[f'r{r}'], r) for r in range(1, 6)]
    assert actual == expected_ranks
    for r in range(1, 6):
        load_weapon(weapon_key, refinement=r)

    broken = copy.deepcopy(record['r1'])
    broken['description'] = '描述已改变'
    with pytest.raises(ValueError):
        validator(broken, 1)


def test_mechanisms_resolvable():
    for key in ('sturdybone', 'calamityofeshu', 'moonweaversdawn', 'hereticsmoltenblade', 'silverlight'):
        reg = equipment()[f'weapon:{key}']
        mech_mod, mech_attr = reg.mechanisms_loader.split(':')
        for mech in getattr(importlib.import_module(mech_mod), mech_attr):
            mod_name, attr = mech['implementation'].split(':')
            assert callable(getattr(importlib.import_module(mod_name), attr))


@pytest.mark.parametrize('weapon_key,state_source,char_key,action_key', [
    ('sturdybone', 'weapon:sturdybone', 'kamisatoayaka', 'senho'),
    ('hereticsmoltenblade', 'weapon:hereticsmoltenblade', 'keqing', 'skill'),
    ('silverlight', 'weapon:silverlight', 'keqing', 'skill'),
])
def test_request_immutability_and_multi_holder_isolation(weapon_key, state_source, char_key, action_key):
    party = [_member(char_key, weapon_key), _member('kaeya', weapon_key)]
    req = ActionRequest(
        party=party,
        active_index=0,
        caster_index=0,
        action=SkillAction(character_id=party[0].character.id, character_key=char_key, key=action_key),
    )
    snap = req.model_copy(deep=True)
    res = calculate_action(req)
    assert req == snap

    updated = apply_action_result(req, res)
    holder_id = party[0].character.id
    kaeya_id = party[1].character.id
    assert holder_id in updated.equipment_states
    assert kaeya_id not in updated.equipment_states
    assert updated.equipment_states[holder_id].effect(state_source) is not None


# ---------------------------------------------------------------------------
# 2. 弥坚骨 sturdybone
# ---------------------------------------------------------------------------

def test_sturdy_bone_sprint_trigger_consume_18_and_non_triggers():
    ayaka = _member('kamisatoayaka', 'sturdybone', refinement=1)  # 16% ATK
    kaeya = _member('kaeya', 'ironsting', refinement=1)
    party = [ayaka, kaeya]
    ayaka_id = ayaka.character.id

    # 替代冲刺 senho 激活 18 次
    dash_req = ActionRequest(
        party=party, active_index=0, caster_index=0,
        action=SkillAction(character_id=ayaka_id, character_key='kamisatoayaka', key='senho'),
    )
    req = apply_action_result(dash_req, calculate_action(dash_req))
    assert req.equipment_states[ayaka_id].effect('weapon:sturdybone').stacks == 18

    # 未命中不消费
    miss_req = req.model_copy(update={
        'action': _skill('na', damage_type='normal'),
        'hit_contexts': [HitContext(hit=False)],
    })
    miss_res = calculate_action(miss_req)
    req = apply_action_result(miss_req, miss_res)
    assert req.equipment_states[ayaka_id].effect('weapon:sturdybone').stacks == 18

    # 重击不消费、不加成
    ca_req = req.model_copy(update={
        'action': _skill('ca', damage_type='charged'),
        'hit_contexts': [HitContext(hit=True)],
    })
    ca_res = calculate_action(ca_req)
    assert all('弥坚骨' not in u.name for u in ca_res.damages[0].buff_usages)
    req = apply_action_result(ca_req, ca_res)
    assert req.equipment_states[ayaka_id].effect('weapon:sturdybone').stacks == 18

    # 后台不消费、不加成
    off_req = req.model_copy(update={
        'active_index': 1,
        'caster_index': 0,
        'action': _skill('na', damage_type='normal'),
        'hit_contexts': [HitContext(hit=True)],
    })
    off_res = calculate_action(off_req)
    assert all('弥坚骨' not in u.name for u in off_res.damages[0].buff_usages)
    req = apply_action_result(off_req, off_res)
    assert req.equipment_states[ayaka_id].effect('weapon:sturdybone').stacks == 18

    # 连打 18 次普攻：第 1~18 次均有加成，第 19 次无加成
    atk = resolve_member_stats(req, 0)['attack']
    expected_add = 0.16 * atk
    for i in range(18):
        na_req = req.model_copy(update={
            'active_index': 0,
            'caster_index': 0,
            'action': _skill('na', damage_type='normal'),
            'hit_contexts': [HitContext(hit=True)],
        })
        na_res = calculate_action(na_req)
        usages = [u for u in na_res.damages[0].buff_usages if '弥坚骨' in u.name]
        assert len(usages) == 1
        assert usages[0].values['additive_base_damage'] == pytest.approx(expected_add)
        req = apply_action_result(na_req, na_res)
        assert req.equipment_states[ayaka_id].effect('weapon:sturdybone').stacks == 17 - i

    na19_req = req.model_copy(update={
        'action': _skill('na', damage_type='normal'),
        'hit_contexts': [HitContext(hit=True)],
    })
    na19_res = calculate_action(na19_req)
    assert all('弥坚骨' not in u.name for u in na19_res.damages[0].buff_usages)

    # 显式接口激活与到期
    req = activate_sturdy_bone(req, ayaka_id)
    assert req.equipment_states[ayaka_id].effect('weapon:sturdybone').stacks == 18
    req = expire_sturdy_bone(req, ayaka_id)
    assert req.equipment_states[ayaka_id].effect('weapon:sturdybone').stacks == 0


def test_sturdy_bone_battle_expiry_boundary():
    def run_with_wait(wait_frames):
        party = [_member('kamisatoayaka', 'sturdybone', refinement=1)]
        out = simulate_battle(BattleRequest(
            party=party,
            seed=0,
            log_mode='full',
            rotations=[Rotation(steps=[
                ActionCommand(action='dash'),
                Wait(frames=wait_frames),
                ActionCommand(action='normal_attack_1'),
                Wait(frames=30),
            ])],
        ))
        assert out.completed, out.error
        dmg_logs = [e for e in out.logs if e.kind == 'damage']
        return any('弥坚骨' in u['name'] for u in (dmg_logs[-1].details.get('buff_usages') or []))

    # 7 秒 = 420 帧；senho 35 帧后 Wait(375) 命中在 35+375+8=418 <= 420 帧内，Wait(380) 命中在 423 > 420 帧后
    assert run_with_wait(375) is True
    assert run_with_wait(380) is False


# ---------------------------------------------------------------------------
# 3. 厄水之祸 calamityofeshu
# ---------------------------------------------------------------------------

def test_calamity_of_eshu_shielded_and_damage_types():
    ayaka = _member('kamisatoayaka', 'calamityofeshu', refinement=5)  # +40% DMG, +16% CR
    kaeya = _member('kaeya', 'ironsting', refinement=1)
    party = [ayaka, kaeya]

    base_req = ActionRequest(
        party=party, active_index=0, caster_index=0, shielded=False,
        action=_skill('na', damage_type='normal'),
        hit_contexts=[HitContext(hit=True)],
    )
    assert all('厄水之祸' not in u.name for u in calculate_action(base_req).damages[0].buff_usages)

    shielded_req = base_req.model_copy(update={'shielded': True})
    shielded_res = calculate_action(shielded_req)
    usages = [u for u in shielded_res.damages[0].buff_usages if '厄水之祸' in u.name]
    assert len(usages) == 1
    assert usages[0].values['damage_bonus'] == pytest.approx(0.40)
    assert usages[0].values['crit_rate'] == pytest.approx(0.16)

    # 重击也生效
    ca_res = calculate_action(shielded_req.model_copy(update={'action': _skill('ca', damage_type='charged')}))
    assert any('厄水之祸' in u.name for u in ca_res.damages[0].buff_usages)

    # 战技不生效、后台不生效
    skill_res = calculate_action(shielded_req.model_copy(update={'action': _skill('e', damage_type='skill')}))
    assert all('厄水之祸' not in u.name for u in skill_res.damages[0].buff_usages)
    off_res = calculate_action(shielded_req.model_copy(update={'active_index': 1}))
    assert all('厄水之祸' not in u.name for u in off_res.damages[0].buff_usages)


# ---------------------------------------------------------------------------
# 4. 织月者的曙色 moonweaversdawn
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('char_key,expected_bonus', [
    ('keqing', 0.20 + 0.28),     # 40 能量上限：20% + 28%（不与 16% 相加）
    ('kaeya', 0.20 + 0.16),      # 60 能量上限：20% + 16%
    ('xingqiu', 0.20),           # 80 能量上限：仅基础 20%
    ('skirk', 0.20 + 0.28),      # energy_resource='none' 按 0 计：20% + 28%
])
def test_moonweavers_dawn_energy_tiers_and_off_field(char_key, expected_bonus):
    holder = _member(char_key, 'moonweaversdawn', refinement=1)
    other = _member('collei', 'favoniuswarbow', refinement=1)
    # 测试后台也能吃到元素爆发增伤
    req = ActionRequest(
        party=[holder, other],
        active_index=1,
        caster_index=0,
        action=_skill('q', damage_type='burst'),
        hit_contexts=[HitContext(hit=True)],
    )
    res = calculate_action(req)
    usages = [u for u in res.damages[0].buff_usages if '织月者的曙色' in u.name]
    assert len(usages) == 1
    assert usages[0].values['damage_bonus'] == pytest.approx(expected_bonus)

    # 普通攻击不吃
    na_res = calculate_action(req.model_copy(update={'action': _skill('na', damage_type='normal')}))
    assert all('织月者的曙色' not in u.name for u in na_res.damages[0].buff_usages)


def test_moonweavers_dawn_unregistered_character_only_base():
    from types import SimpleNamespace
    assert holder_energy_max(SimpleNamespace(id=99999999)) is None


# ---------------------------------------------------------------------------
# 5. 熔猎异端之刃 hereticsmoltenblade
# ---------------------------------------------------------------------------

def test_heretics_molten_blade_distance_switch_and_icd():
    keqing = _member('keqing', 'hereticsmoltenblade', refinement=1)  # 18% ~ 36%
    kaeya = _member('kaeya', 'ironsting', refinement=1)
    party = [keqing, kaeya]
    keqing_id = keqing.character.id

    # 后台与 followup 不触发
    off_req = ActionRequest(
        party=party, active_index=1, caster_index=0,
        action=SkillAction(character_id=keqing_id, character_key='keqing', key='skill'),
    )
    assert apply_action_result(off_req, calculate_action(off_req)).equipment_states == {}

    tick_skill = _skill('tick', damage_type='skill')
    fu_req = ActionRequest(
        party=party, active_index=0, caster_index=0,
        action=tick_skill,
        cast_type='skill',
        hit_contexts=[HitContext(hit=True)],
        followup=FollowupAction(skill=tick_skill, reason='tick', phase='after_hit', source_id=keqing_id),
    )
    assert apply_action_result(fu_req, calculate_action(fu_req)).equipment_states == {}

    # 在场施放战技触发，默认距离 0m -> 18%
    cast_req = ActionRequest(
        party=party, active_index=0, caster_index=0,
        action=SkillAction(character_id=keqing_id, character_key='keqing', key='skill'),
    )
    req = apply_action_result(cast_req, calculate_action(cast_req))
    assert req.equipment_states[keqing_id].effect('weapon:hereticsmoltenblade').active is True
    assert req.equipment_states[keqing_id].effect('weapon:hereticsmoltenblade').ready is False

    # 移动距离线性插值：0m->18%, 3.5m->27%, 7m->36%, 10m->36%
    for dist, expected_pct in [(0.0, 0.18), (3.5, 0.27), (7.0, 0.36), (10.0, 0.36)]:
        r_dist = record_heretics_distance(req, keqing_id, dist)
        res = calculate_action(r_dist.model_copy(update={
            'action': _skill('na', damage_type='normal'),
            'hit_contexts': [HitContext(hit=True)],
        }))
        usages = [u for u in res.damages[0].buff_usages if '熔猎异端之刃' in u.name]
        assert len(usages) == 1
        assert usages[0].values['attack_percent'] == pytest.approx(expected_pct)

    for bad in (-1.0, float('nan'), float('inf'), True):
        with pytest.raises(ValueError):
            record_heretics_distance(req, keqing_id, bad)

    # 14 秒窗口与限频显式到期
    req_expired_win = expire_heretics_molten_blade(req, keqing_id, 'window')
    assert req_expired_win.equipment_states[keqing_id].effect('weapon:hereticsmoltenblade').active is False
    assert req_expired_win.equipment_states[keqing_id].effect('weapon:hereticsmoltenblade').ready is False
    req_ready = expire_heretics_molten_blade(req_expired_win, keqing_id, 'icd')
    assert req_ready.equipment_states[keqing_id].effect('weapon:hereticsmoltenblade').ready is True


def test_heretics_molten_blade_battle_switch_and_14s_icd():
    party = [_member('keqing', 'hereticsmoltenblade', refinement=1), _member('kaeya', 'ironsting', refinement=1)]
    out = simulate_battle(BattleRequest(
        party=party,
        seed=0,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),         # 触发（14s 限频开始）
            ActionCommand(action='skill_recast'),  # 限频内不触发
            Swap(actor='kaeya'),                   # 退场移除
            Swap(actor='keqing'),                  # 重新登场不恢复
            ActionCommand(action='normal_attack_1'),
            Wait(frames=840),                      # 跨过 14s (840 帧) 限频
            ActionCommand(action='skill'),         # 再次触发
            Wait(frames=30),
        ])],
    ))
    assert out.completed, out.error
    dmg_logs = [e for e in out.logs if e.kind == 'damage' and e.actor == party[0].character.id]
    has_buff = [any('熔猎异端之刃' in u['name'] for u in (e.details.get('buff_usages') or [])) for e in dmg_logs]
    # 首次 skill（雷楔）+ skill_recast（斩击）吃满，切人回来后 normal_attack_1 不吃，840 帧后 skill 重新吃满
    assert has_buff[0] is True
    assert has_buff[1] is True
    assert has_buff[2] is False
    assert has_buff[-1] is True


# ---------------------------------------------------------------------------
# 6. 银釭 silverlight
# ---------------------------------------------------------------------------

def test_silverlight_slots_icd_and_independent_expiry():
    keqing = _member('keqing', 'silverlight', refinement=1)  # 52 EM per stack
    kaeya = _member('kaeya', 'ironsting', refinement=1)
    party = [keqing, kaeya]
    keqing_id = keqing.character.id

    cast_req = ActionRequest(
        party=party, active_index=0, caster_index=0,
        action=SkillAction(character_id=keqing_id, character_key='keqing', key='skill'),
    )
    # 第 1 次施放：slot 0 = True, stack_ready = False
    req = apply_action_result(cast_req, calculate_action(cast_req))
    st = req.equipment_states[keqing_id].effect('weapon:silverlight')
    assert st.slots == [True, False]
    assert st.stack_ready is False

    # 0.2 秒限频内再次施放不叠层
    next_cast = req.model_copy(update={'action': SkillAction(character_id=keqing_id, character_key='keqing', key='skill')})
    req_icd = apply_action_result(next_cast, calculate_action(next_cast))
    assert req_icd.equipment_states[keqing_id].effect('weapon:silverlight').slots == [True, False]

    # 过限频后再施放：slot 1 = True (共 2 层 = 104 EM)
    req = expire_silverlight(req, keqing_id, 'stack_icd')
    next_cast2 = req.model_copy(update={'action': SkillAction(character_id=keqing_id, character_key='keqing', key='skill')})
    req = apply_action_result(next_cast2, calculate_action(next_cast2))
    st = req.equipment_states[keqing_id].effect('weapon:silverlight')
    assert st.slots == [True, True]
    assert st.next_slot == 0
    assert resolve_member_stats(req, 0)['elemental_mastery'] == pytest.approx(104.0)

    # 独立到期：slot 0 到期只剩 1 层 (52 EM)
    req_s0 = expire_silverlight(req, keqing_id, 'stack0')
    assert req_s0.equipment_states[keqing_id].effect('weapon:silverlight').slots == [False, True]
    assert resolve_member_stats(req_s0, 0)['elemental_mastery'] == pytest.approx(52.0)


def test_silverlight_battle_icd_boundary_and_recast():
    party = [_member('collei', 'favoniuswarbow', refinement=1), _member('keqing', 'silverlight', refinement=1)]
    out = simulate_battle(BattleRequest(
        party=party,
        seed=0,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Wait(frames=40),
            Swap(actor='keqing'),
            ActionCommand(action='skill'),         # 叠 1 层 + 触发原激化
            ActionCommand(action='normal_attack_1'),
            ActionCommand(action='skill_recast'),  # >0.2s 叠满 2 层 + 触发超激化
            Wait(frames=30),
        ])],
    ))
    assert out.completed, out.error
    keqing_id = party[1].character.id
    # 第 2 段斩击（skill_recast）在原激化底上触发超激化，吃满 2 层 (104 EM)
    aggravates = [
        e for e in out.logs
        if e.kind == 'damage' and e.actor == keqing_id and e.details.get('reaction') == 'aggravate'
    ]
    assert len(aggravates) == 1
    em_2 = next(u['values']['elemental_mastery'] for u in aggravates[-1].details['buff_usages'] if '银釭' in u['name'])
    assert em_2 == pytest.approx(104.0)
