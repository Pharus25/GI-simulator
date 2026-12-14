"""五把四星单手剑（匣里龙吟、试作斩岩、宗室长剑、笛剑、天目影打刀）单元测试与按帧战斗测试。"""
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
    SkillAction,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.reaction_runtime import observe_reaction_damage
from gi_simulator.equipment.weapons.amenoma_kageuchi.mechanics import refund_effects
from gi_simulator.equipment.weapons.amenoma_kageuchi.validation import validate_passive as validate_amenoma
from gi_simulator.equipment.weapons.lions_roar.validation import validate_passive as validate_lions
from gi_simulator.equipment.weapons.prototype_rancour.validation import validate_passive as validate_rancour
from gi_simulator.equipment.weapons.royal.definition import mechanisms_for as royal_mechanisms_for
from gi_simulator.equipment.weapons.royal.validation import validate_passive as validate_royal
from gi_simulator.equipment.weapons.the_flute.validation import validate_passive as validate_flute
from gi_simulator.extensions.registry import equipment
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.reactions import (
    Reaction,
    ReactionDamageBreakdown,
    ReactionDamageResult,
)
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
    ('lionsroar', validate_lions, [[20.0], [24.0], [28.0], [32.0], [36.0]]),
    ('prototyperancour', validate_rancour, [[4.0], [5.0], [6.0], [7.0], [8.0]]),
    ('royallongsword', validate_royal, [[8.0], [10.0], [12.0], [14.0], [16.0]]),
    ('theflute', validate_flute, [[100.0], [125.0], [150.0], [175.0], [200.0]]),
    ('amenomakageuchi', validate_amenoma, [[6.0], [7.5], [9.0], [10.5], [12.0]]),
])
def test_refinement_parameters_and_validation(weapon_key, validator, expected_ranks):
    record = read_json(f'ChineseSimplified/weapons/{weapon_key}.json')
    actual = [validator(record[f'r{r}'], r) for r in range(1, 6)]
    assert actual == expected_ranks

    broken = copy.deepcopy(record['r1'])
    broken['description'] = '描述已改变'
    with pytest.raises(ValueError):
        validator(broken, 1)


def test_mechanisms_resolvable_and_royal_shared_factory():
    for key in ('lionsroar', 'prototyperancour', 'royallongsword', 'theflute', 'amenomakageuchi'):
        reg = equipment()[f'weapon:{key}']
        mech_mod, mech_attr = reg.mechanisms_loader.split(':')
        for mech in getattr(importlib.import_module(mech_mod), mech_attr):
            mod_name, attr = mech['implementation'].split(':')
            assert callable(getattr(importlib.import_module(mod_name), attr))

    greatsword_mechs = royal_mechanisms_for('royalgreatsword', '宗室大剑')
    assert [m['id'] for m in greatsword_mechs] == ['weapon:royalgreatsword.stacks', 'weapon:royalgreatsword.expiry']
    assert greatsword_mechs[0]['name'] == '宗室大剑·专注'


def test_request_immutability_and_multi_holder_isolation():
    party = [_member('keqing', 'prototyperancour'), _member('kaeya', 'prototyperancour')]
    req = ActionRequest(
        party=party,
        active_index=0,
        caster_index=0,
        action=_skill('na', damage_type='normal'),
        hit_contexts=[HitContext(hit=True)],
    )
    snap = req.model_copy(deep=True)
    res = calculate_action(req)
    assert req == snap

    updated = apply_action_result(req, res)
    keqing_id = party[0].character.id
    kaeya_id = party[1].character.id
    assert updated.equipment_states[keqing_id].effect('weapon:prototyperancour').stacks == 1
    assert kaeya_id not in updated.equipment_states


# ---------------------------------------------------------------------------
# 2. 匣里龙吟 lionsroar
# ---------------------------------------------------------------------------

def test_lionsroar_auras_damage_types_and_off_field():
    keqing = _member('keqing', 'lionsroar', refinement=5)  # +36%
    kaeya = _member('kaeya', 'ironsting', refinement=1)
    skill = _skill('test', multiplier=100.0, element=Element.ELECTRO, damage_type='burst')

    def dmg(auras, caster_index=0, active_index=0):
        req = ActionRequest(
            party=[keqing, kaeya],
            active_index=active_index,
            caster_index=caster_index,
            action=skill,
            hit_contexts=[HitContext(hit=True, enemy_auras=auras)],
        )
        return calculate_action(req).damages[0].non_critical

    base = dmg([])
    assert dmg(None) == pytest.approx(base)
    assert dmg(['hydro']) == pytest.approx(base)
    assert dmg(['cryo']) == pytest.approx(base)

    # 火、雷、燃烧、并存附着均生效；且不限前后台
    pyro_dmg = dmg(['pyro'])
    assert pyro_dmg == pytest.approx(base * 1.36)
    assert dmg(['electro']) == pytest.approx(pyro_dmg)
    assert dmg(['burning']) == pytest.approx(pyro_dmg)
    assert dmg(['hydro', 'electro']) == pytest.approx(pyro_dmg)
    assert dmg(['pyro', 'dendro', 'burning']) == pytest.approx(pyro_dmg)
    assert dmg(['electro'], caster_index=0, active_index=1) == pytest.approx(pyro_dmg)


# ---------------------------------------------------------------------------
# 3. 试作斩岩 prototyperancour
# ---------------------------------------------------------------------------

def test_prototyperancour_stacks_cap_icd_and_conditions():
    keqing = _member('keqing', 'prototyperancour', refinement=1)  # +4% ATK/DEF per stack
    kaeya = _member('kaeya', 'ironsting')
    keqing_id = keqing.character.id

    # 普攻未命中、战技、后台均不叠层
    for active_idx, hit_flag, dtype in [
        (0, False, 'normal'),
        (0, True, 'skill'),
        (1, True, 'normal'),
    ]:
        req = ActionRequest(
            party=[keqing, kaeya],
            active_index=active_idx,
            caster_index=0,
            action=_skill('act', damage_type=dtype),
            hit_contexts=[HitContext(hit=hit_flag)],
        )
        res = calculate_action(req)
        assert res.equipment_states.get(keqing_id) is None

    # 连续触发 5 次（先重置 ready），验证上限 4 层且本段不吃刚叠的层
    req = ActionRequest(
        party=[keqing, kaeya],
        active_index=0,
        caster_index=0,
        action=_skill('na', damage_type='normal'),
        hit_contexts=[HitContext(hit=True)],
    )
    damages = []
    for _ in range(5):
        res = calculate_action(req)
        damages.append(res.damages[0].non_critical)
        req = apply_action_result(req, res)
        req.equipment_states[keqing_id].effect('weapon:prototyperancour').ready = True
    assert req.equipment_states[keqing_id].effect('weapon:prototyperancour').stacks == 4
    # 第 1 段 0 层，第 2 段 1 层，第 3 段 2 层，第 4 段 3 层，第 5 段 4 层
    assert [d / damages[0] for d in damages] == pytest.approx([1.0, 1.04, 1.08, 1.12, 1.16])


def test_prototyperancour_battle_icd_and_duration_boundary():
    # 验证 0.3s (18帧) 限频与 6s (360帧) 刷新与到期边界
    party = [_member('keqing', 'prototyperancour', refinement=1)]
    keqing_id = party[0].character.id
    # 连续两次 normal_attack_1 间隔 < 18 帧 vs >= 18 帧
    out_fast = simulate_battle(BattleRequest(
        party=party,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1', timing=ActionTiming(duration_frames=17, hit_frames=[1])),
            ActionCommand(action='normal_attack_1', timing=ActionTiming(duration_frames=20, hit_frames=[1])),
            Wait(frames=10),
        ])],
    ))
    assert out_fast.completed, out_fast.error
    # 第 1 帧和第 16 帧（间隔 15 帧 < 18），只叠 1 层
    assert out_fast.final_state['equipment'][str(keqing_id)]['effects']['weapon:prototyperancour']['stacks'] == 1

    out_exact = simulate_battle(BattleRequest(
        party=party,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1', timing=ActionTiming(duration_frames=18, hit_frames=[1])),
            Wait(frames=18),
            ActionCommand(action='normal_attack_1', timing=ActionTiming(duration_frames=20, hit_frames=[1])),
            Wait(frames=340),
        ])],
    ))
    assert out_exact.completed, out_exact.error
    # 间隔 >= 18 帧，叠 2 层；第 1 层被第 2 次刷新，未到第 2 次 360 帧到期时仍为 2 层
    assert out_exact.final_state['equipment'][str(keqing_id)]['effects']['weapon:prototyperancour']['stacks'] == 2

    out_expired = simulate_battle(BattleRequest(
        party=party,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1', timing=ActionTiming(duration_frames=18, hit_frames=[1])),
            Wait(frames=18),
            ActionCommand(action='normal_attack_1', timing=ActionTiming(duration_frames=20, hit_frames=[1])),
            Wait(frames=361),
        ])],
    ))
    assert out_expired.completed, out_expired.error
    assert out_expired.final_state['equipment'][str(keqing_id)]['effects']['weapon:prototyperancour']['stacks'] == 0


# ---------------------------------------------------------------------------
# 4. 宗室长剑 royallongsword
# ---------------------------------------------------------------------------

def test_royal_stack_clear_zero_damage_off_field_and_reaction():
    keqing = _member('keqing', 'royallongsword', refinement=1)  # +8% crit rate per stack
    kaeya = _member('kaeya', 'ironsting')
    keqing_id = keqing.character.id

    # 1) 未命中、0 伤害均不叠层
    for hit_flag, mult in [(False, 100.0), (True, 0.0)]:
        req = ActionRequest(
            party=[keqing, kaeya],
            active_index=0,
            caster_index=0,
            action=_skill('na', multiplier=mult),
            hit_contexts=[HitContext(hit=hit_flag, critical=False)],
        )
        res = calculate_action(req)
        assert res.equipment_states.get(keqing_id) is None

    # 2) 后台非暴击命中也计入，且上限 5 层
    req = ActionRequest(
        party=[keqing, kaeya],
        active_index=1,  # 刻晴在后台
        caster_index=0,
        action=_skill('skill', damage_type='skill'),
        hit_contexts=[HitContext(hit=True, critical=False)],
    )
    for _ in range(6):
        res = calculate_action(req)
        req = apply_action_result(req, res)
        req.equipment_states[keqing_id].effect('weapon:royallongsword').ready = True
    assert req.equipment_states[keqing_id].effect('weapon:royallongsword').stacks == 5

    # 暴击率确实增加了 5 * 8% = 40%
    probe = calculate_action(req)
    base_req = ActionRequest(
        party=[keqing, kaeya], active_index=1, caster_index=0,
        action=_skill('skill', damage_type='skill'),
        hit_contexts=[HitContext(hit=True, critical=False)],
    )
    base_cr = calculate_action(base_req).damages[0].effective_crit_rate
    assert probe.damages[0].effective_crit_rate == pytest.approx(base_cr + 0.40)

    # 3) 0 伤害暴击不清空层数
    zero_crit = req.model_copy(update={'action': _skill('zero', multiplier=0.0),
                                       'hit_contexts': [HitContext(hit=True, critical=True)]})
    zero_res = calculate_action(zero_crit)
    req = apply_action_result(zero_crit, zero_res)
    assert req.equipment_states[keqing_id].effect('weapon:royallongsword').stacks == 5

    # 4) 非零伤害暴击清空层数，且不启动限频（ready 保持 True）
    crit_req = req.model_copy(update={'action': _skill('crit_hit', multiplier=100.0),
                                      'hit_contexts': [HitContext(hit=True, critical=True)]})
    crit_res = calculate_action(crit_req)
    req = apply_action_result(crit_req, crit_res)
    state = req.equipment_states[keqing_id].effect('weapon:royallongsword')
    assert state.stacks == 0
    assert state.ready is True

    # 5) 剧变反应伤害（on_reaction_damage）：非暴击叠层、暴击清空、0 伤害忽略
    def emit_reaction(world, *, amount, critical_hit):
        eff = ActionEffects()
        r_res = ReactionDamageResult(
            non_critical=amount,
            critical=amount * 2,
            expected=amount,
            effective_crit_rate=0.0,
            effective_crit_damage=1.0,
            breakdown=ReactionDamageBreakdown(
                reaction=Reaction.OVERLOADED,
                origin='indirect',
                element=Element.PYRO,
                reaction_multiplier=2.0,
                weights=[1.0],
            ),
            contributions=[],
            amount=amount,
            critical_hit=critical_hit,
        )
        observe_reaction_damage(world, keqing_id, r_res, eff)

    emit_reaction(req, amount=0.0, critical_hit=False)
    assert req.equipment_states[keqing_id].effect('weapon:royallongsword').stacks == 0
    emit_reaction(req, amount=1500.0, critical_hit=False)
    assert req.equipment_states[keqing_id].effect('weapon:royallongsword').stacks == 1
    emit_reaction(req, amount=3000.0, critical_hit=True)
    assert req.equipment_states[keqing_id].effect('weapon:royallongsword').stacks == 0


def test_royal_battle_icd_boundary():
    party = [_member('keqing', 'royallongsword', refinement=1)]
    keqing_id = party[0].character.id
    # 种子 0 的三段普攻都不暴击，只看 18 帧限频边界
    out = simulate_battle(BattleRequest(
        party=party,
        seed=0,
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1', timing=ActionTiming(duration_frames=17, hit_frames=[1])),
            ActionCommand(action='normal_attack_1', timing=ActionTiming(duration_frames=18, hit_frames=[1])),
            ActionCommand(action='normal_attack_1', timing=ActionTiming(duration_frames=20, hit_frames=[1])),
            Wait(frames=10),
        ])],
    ))
    assert out.completed, out.error
    dmg_logs = [e for e in out.logs if e.kind == 'damage' and e.actor == keqing_id]
    # 3 次均未暴击（frames 1, 18, 36）：第 2 次(18)在 1+18=19 帧之前被限频挡掉，第 3 次(36)成功叠第 2 层
    assert not any(e.details['critical'] for e in dmg_logs)
    assert out.final_state['equipment'][str(keqing_id)]['effects']['weapon:royallongsword']['stacks'] == 2


# ---------------------------------------------------------------------------
# 5. 笛剑 theflute
# ---------------------------------------------------------------------------

def test_theflute_harmonic_explicit_and_battle():
    keqing = _member('keqing', 'theflute', refinement=1)  # 100% ATK
    keqing_id = keqing.character.id

    # 显式接口：积攒 4 个后为 4，第 5 个立即清空
    req = ActionRequest(
        party=[keqing],
        active_index=0,
        caster_index=0,
        action=_skill('na', damage_type='normal'),
        hit_contexts=[HitContext(hit=True)],
    )
    for expected_stacks in (1, 2, 3, 4, 0):
        res = calculate_action(req)
        req = apply_action_result(req, res)
        state = req.equipment_states[keqing_id].effect('weapon:theflute')
        assert state.stacks == expected_stacks
        state.ready = True

    # 按帧战斗：间隔 >= 30 帧（0.5s）命中 5 次，第 5 次命中后 1 帧造成物理伤害，且该伤害不再次叠和音
    out = simulate_battle(BattleRequest(
        party=[keqing],
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1', timing=ActionTiming(duration_frames=30, hit_frames=[1])),
            Wait(frames=30),
            ActionCommand(action='normal_attack_1', timing=ActionTiming(duration_frames=30, hit_frames=[1])),
            Wait(frames=30),
            ActionCommand(action='normal_attack_1', timing=ActionTiming(duration_frames=30, hit_frames=[1])),
            Wait(frames=30),
            ActionCommand(action='normal_attack_1', timing=ActionTiming(duration_frames=30, hit_frames=[1])),
            Wait(frames=30),
            ActionCommand(action='normal_attack_1', timing=ActionTiming(duration_frames=30, hit_frames=[1])),
            Wait(frames=10),
        ])],
    ))
    assert out.completed, out.error
    flute_hits = [e for e in out.logs if e.kind == 'damage' and e.details['skill'] == '笛剑·和弦']
    assert len(flute_hits) == 1
    assert flute_hits[0].frame == flute_hits[0].details['cast_frame']
    # 验证第 5 次普攻命中后 1 帧触发
    na_hits = [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'] != '笛剑·和弦']
    assert flute_hits[0].frame == na_hits[-1] + 1
    assert out.final_state['equipment'][str(keqing_id)]['effects']['weapon:theflute']['stacks'] == 0

    # 30 帧限频内（间隔 29 帧）与 30s (1800 帧) 到期边界
    out_icd = simulate_battle(BattleRequest(
        party=[keqing],
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1', timing=ActionTiming(duration_frames=29, hit_frames=[1])),
            ActionCommand(action='normal_attack_1', timing=ActionTiming(duration_frames=30, hit_frames=[1])),
            Wait(frames=1801),
        ])],
    ))
    assert out_icd.completed, out_icd.error
    assert out_icd.final_state['equipment'][str(keqing_id)]['effects']['weapon:theflute']['stacks'] == 0


# ---------------------------------------------------------------------------
# 6. 天目影打刀 amenomakageuchi
# ---------------------------------------------------------------------------

def test_amenoma_explicit_seeds_and_refund():
    kaeya = _member('kaeya', 'amenomakageuchi', refinement=5)  # 12 energy per seed
    kaeya_id = kaeya.character.id

    # 施放战技叠种（上限 3）
    skill_action = SkillAction(character_key='kaeya', character_id=kaeya_id, key='skill')
    burst_action = SkillAction(character_key='kaeya', character_id=kaeya_id, key='burst')
    req = ActionRequest(
        party=[kaeya],
        active_index=0,
        caster_index=0,
        action=skill_action,
        hit_contexts=[HitContext(hit=True)],
    )
    for expected in (1, 2, 3, 3):
        res = calculate_action(req)
        req = apply_action_result(req, res)
        state = req.equipment_states[kaeya_id].effect('weapon:amenomakageuchi')
        assert state.seeds == expected
        state.ready = True

    # 施放爆发立即清空胤种，并用 refund_effects 结算回能 3 * 12 = 36
    burst_req = req.model_copy(update={'action': burst_action})
    burst_res = calculate_action(burst_req)
    after_burst = apply_action_result(burst_req, burst_res)
    assert after_burst.equipment_states[kaeya_id].effect('weapon:amenomakageuchi').seeds == 0
    refund = refund_effects(after_burst, kaeya_id, 3)
    assert len(refund.energy_events) == 1
    assert refund.energy_events[0].amount == 36.0


def test_amenoma_battle_independent_seeds_overwrite_and_2s_refund():
    # 独立计时 30s (1800帧)、满 3 个覆盖最早到期、5s (300帧) 限频、爆发后 2s (120帧) 回能
    kaeya = _member('kaeya', 'amenomakageuchi', refinement=1)  # 6 energy per seed
    kaeya_id = kaeya.character.id

    # 第 1 次 skill 在 frame 0 (到期 1800)
    # 第 2 次 skill 在 frame 400 (到期 2200)
    # 第 3 次 skill 在 frame 800 (到期 2600)
    # 第 4 次 skill 在 frame 1200 (覆盖 frame 0 的 1800, 新到期 3000)
    # Wait 到 frame 1900 (已过 1800, 若未覆盖则只剩 2 个；覆盖了所以仍有 3 个!)
    # Wait 到 frame 2250 (已过 2200, 第 2 个到期, 剩 2 个!)
    # 在 frame 2250 施放 burst -> 消耗 2 个, 在 burst_frame + 120 恢复 12 点能量
    out = simulate_battle(BattleRequest(
        party=[kaeya],
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill', timing=ActionTiming(duration_frames=10, hit_frames=[5])),
            Wait(frames=400),
            ActionCommand(action='skill', timing=ActionTiming(duration_frames=10, hit_frames=[5])),
            Wait(frames=400),
            ActionCommand(action='skill', timing=ActionTiming(duration_frames=10, hit_frames=[5])),
            Wait(frames=400),
            ActionCommand(action='skill', timing=ActionTiming(duration_frames=10, hit_frames=[5])),
            Wait(frames=700),
            Wait(frames=350),
            ActionCommand(action='burst', timing=ActionTiming(duration_frames=20, hit_frames=[])),
            Wait(frames=150),
        ])],
    ))
    assert out.completed, out.error
    burst_frame = next(
        e.frame for e in out.logs
        if e.kind == 'state' and e.actor == kaeya_id
        and e.details.get('key') == 'amenomakageuchi.seed' and e.details.get('operation') == 'clear'
    )
    energy_logs = [
        e for e in out.logs
        if e.kind == 'energy' and e.actor == kaeya_id and '天目影打刀' in e.details.get('reason', '')
    ]
    assert len(energy_logs) == 1
    assert energy_logs[0].frame == burst_frame + 120
    assert energy_logs[0].details['after'] - energy_logs[0].details['before'] == pytest.approx(12.0)
    assert out.final_state['equipment'][str(kaeya_id)]['effects']['weapon:amenomakageuchi']['seeds'] == 0
