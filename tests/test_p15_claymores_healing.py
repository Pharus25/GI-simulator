"""四把四星双手剑（治疗、定时与常驻类）验收测试。"""
import copy
import json
from pathlib import Path

import pytest
from enka.enums.gi import FightPropType

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    Enemy,
    HealthChange,
    HealthState,
    PartyMember,
    Rotation,
    Skill,
    SkillAction,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.catalog.characters import BARBARA, BENNETT, DILUC, KAVEH, NAHIDA, RAZOR
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.actions import _settle_healing_phase
from gi_simulator.engine.effects import apply_effects
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.equipment.weapons.the_dockhands_assistant.definition import (
    MECHANISMS as DOCKHAND_MECHANISMS,
    PORTABLE_POWER_SAW_MECHANISMS,
)
from gi_simulator.models import HealingResult, TargetHealingResult
from gi_simulator.models.actions import ActionEffects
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


def _skill_action(character, key='skill', level=1):
    return SkillAction(character_id=character.character_id, character_key=character.key, key=key, level=level)


def _heal_res(amount):
    return HealingResult(
        name='heal',
        scaling_stat_value=0.0,
        multiplier=0.0,
        flat=amount,
        healing_bonus=0.0,
        incoming_healing_bonus=0.0,
        amount=amount,
    )


# ---------------------------------------------------------------------------
# 1. R1～R5 参数与描述变更报错
# ---------------------------------------------------------------------------


@pytest.mark.parametrize('key,expected_r1,expected_r5', [
    ('makhairaaquamarine', [24.0], [48.0]),
    ('tidalshadow', [24.0], [48.0]),
    ('portablepowersaw', [40.0, 2.0], [80.0, 4.0]),
    ('ultimateoverlordsmegamagicsword', [12.0, 12.0], [24.0, 24.0]),
])
def test_refinement_parameters_and_description_validation(tmp_path, key, expected_r1, expected_r5):
    _, _, _, ranks = read_weapon_data(key)
    assert ranks[0] == expected_r1
    assert ranks[4] == expected_r5

    fixture_root = Path(__file__).parent / 'fixtures' / 'weapons'
    bad_dir = tmp_path / 'genshindb'
    (bad_dir / 'ChineseSimplified' / 'weapons').mkdir(parents=True)
    (bad_dir / 'stats').mkdir(parents=True)
    (bad_dir / 'curve').mkdir(parents=True)
    for sub in ('stats/weapons.json', 'curve/weapons.json'):
        (bad_dir / sub).write_text((fixture_root / sub).read_text(encoding='utf-8'), encoding='utf-8')
    record = json.loads((fixture_root / 'ChineseSimplified' / 'weapons' / f'{key}.json').read_text(encoding='utf-8'))
    record['r1']['description'] += '（被篡改）'
    (bad_dir / 'ChineseSimplified' / 'weapons' / f'{key}.json').write_text(
        json.dumps(record, ensure_ascii=False), encoding='utf-8'
    )
    with pytest.raises(ValueError):
        read_weapon_data(key, directory=bad_dir)


# ---------------------------------------------------------------------------
# 2. 玛海菈的水色 makhairaaquamarine
# ---------------------------------------------------------------------------


def test_makhairaaquamarine_frame0_periodic_non_extra_and_off_field():
    kaveh = _member(KAVEH, 'makhairaaquamarine', refinement=5, buffs=[
        Buff(name='常规精通', elemental_mastery=200),
        Buff(name='额外精通', elemental_mastery=500, extra=True),
    ])
    nahida = _member(NAHIDA, 'athousandfloatingdreams', refinement=1)
    party = [kaveh, nahida]

    base_req = ActionRequest(party=party, action=Skill(name='test', multiplier=0, element='none'), enemy=_enemy())
    non_extra_em = resolve_member_stats(base_req, 0, non_extra=True)['elemental_mastery']
    full_em = resolve_member_stats(base_req, 0)['elemental_mastery']
    assert full_em == pytest.approx(non_extra_em + 500)

    kaveh_base_atk = resolve_member_stats(base_req, 0)['attack']
    nahida_base_atk = resolve_member_stats(base_req, 1)['attack']
    expected_self_atk = non_extra_em * 0.48
    expected_party_atk = expected_self_atk * 0.3

    # 第 0 帧立即生效，切到后台后第 600 帧仍然触发（且在 12 秒内不断档）
    out = simulate_battle(BattleRequest(
        party=party,
        enemy=_enemy(),
        log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='nahida'),
            ActionCommand(actor='nahida', action='normal_attack_1'),
            Wait(frames=620),
            Swap(actor='kaveh'),
            ActionCommand(actor='kaveh', action='normal_attack_1'),
        ])],
    ))
    assert out.completed, out.error
    buff_frames = [
        e.frame for e in out.logs
        if e.kind == 'buff' and e.actor == KAVEH.character_id and e.details.get('effect') == 'makhairaaquamarine.self'
    ]
    assert buff_frames == [0, 600]

    nahida_hit = next(e for e in out.logs if e.kind == 'damage' and e.actor == NAHIDA.character_id)
    kaveh_hit = next(e for e in out.logs if e.kind == 'damage' and e.actor == KAVEH.character_id)
    # 用独立构造的带预期 Extra 攻击力面板的请求验证战斗中的命中伤害与第 600 帧后刷新一致
    nahida_expected_req = ActionRequest(
        party=[kaveh, _member(NAHIDA, 'athousandfloatingdreams', refinement=1, buffs=[
            Buff(name='预期队友加成', flat_attack=expected_party_atk, extra=True),
        ])],
        active_index=1,
        caster_index=1,
        action=_skill_action(NAHIDA, 'normal_attack_1', level=10),
        enemy=_enemy(),
    )
    kaveh_expected_req = ActionRequest(
        party=[_member(KAVEH, 'makhairaaquamarine', refinement=5, buffs=[
            Buff(name='常规精通', elemental_mastery=200),
            Buff(name='额外精通', elemental_mastery=500, extra=True),
            Buff(name='预期自身加成', flat_attack=expected_self_atk, extra=True),
        ]), nahida],
        active_index=0,
        caster_index=0,
        action=_skill_action(KAVEH, 'normal_attack_1', level=10),
        enemy=_enemy(),
    )
    assert nahida_base_atk + expected_party_atk == pytest.approx(resolve_member_stats(nahida_expected_req, 1)['attack'])
    assert kaveh_base_atk + expected_self_atk == pytest.approx(resolve_member_stats(kaveh_expected_req, 0)['attack'])
    # 非暴击/暴击取决于种子，此处验证伤害与预期面板的暴击或非暴击之一精确吻合（种子 0 固定）
    nahida_dmg_res = calculate_action(nahida_expected_req).damages[0]
    kaveh_dmg_res = calculate_action(kaveh_expected_req).damages[0]
    assert nahida_hit.details['amount'] == pytest.approx(
        nahida_dmg_res.critical if nahida_hit.details['critical'] else nahida_dmg_res.non_critical
    )
    assert kaveh_hit.details['amount'] == pytest.approx(
        kaveh_dmg_res.critical if kaveh_hit.details['critical'] else kaveh_dmg_res.non_critical
    )


def test_makhairaaquamarine_stacks_across_two_holders():
    kaveh = _member(KAVEH, 'makhairaaquamarine', refinement=5, buffs=[Buff(name='固定精通', elemental_mastery=100)])
    diluc = _member(DILUC, 'makhairaaquamarine', refinement=1, buffs=[Buff(name='固定精通', elemental_mastery=200)])
    party = [kaveh, diluc]

    base_req = ActionRequest(party=party, action=Skill(name='test', multiplier=0, element='none'), enemy=_enemy())
    kaveh_em = resolve_member_stats(base_req, 0, non_extra=True)['elemental_mastery']
    diluc_em = resolve_member_stats(base_req, 1, non_extra=True)['elemental_mastery']
    kaveh_base_atk = resolve_member_stats(base_req, 0)['attack']
    diluc_base_atk = resolve_member_stats(base_req, 1)['attack']

    kaveh_self = kaveh_em * 0.48
    diluc_self = diluc_em * 0.24

    out = simulate_battle(BattleRequest(
        party=party,
        enemy=_enemy(),
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(actor='kaveh', action='normal_attack_1'),
            Swap(actor='diluc'),
            ActionCommand(actor='diluc', action='normal_attack_1'),
        ])],
    ))
    assert out.completed, out.error
    kaveh_hit = next(e for e in out.logs if e.kind == 'damage' and e.actor == KAVEH.character_id)
    diluc_hit = next(e for e in out.logs if e.kind == 'damage' and e.actor == DILUC.character_id)
    kaveh_expected_req = ActionRequest(
        party=[_member(KAVEH, 'makhairaaquamarine', refinement=5, buffs=[
            Buff(name='固定精通', elemental_mastery=100),
            Buff(name='预期叠加', flat_attack=kaveh_self + diluc_self * 0.3, extra=True),
        ]), diluc],
        active_index=0,
        caster_index=0,
        action=_skill_action(KAVEH, 'normal_attack_1', level=10),
        enemy=_enemy(),
    )
    diluc_expected_req = ActionRequest(
        party=[kaveh, _member(DILUC, 'makhairaaquamarine', refinement=1, buffs=[
            Buff(name='固定精通', elemental_mastery=200),
            Buff(name='预期叠加', flat_attack=diluc_self + kaveh_self * 0.3, extra=True),
        ])],
        active_index=1,
        caster_index=1,
        action=_skill_action(DILUC, 'normal_attack_1', level=10),
        enemy=_enemy(),
    )
    assert resolve_member_stats(kaveh_expected_req, 0)['attack'] == pytest.approx(
        kaveh_base_atk + kaveh_self + diluc_self * 0.3
    )
    assert resolve_member_stats(diluc_expected_req, 1)['attack'] == pytest.approx(
        diluc_base_atk + diluc_self + kaveh_self * 0.3
    )
    kd = calculate_action(kaveh_expected_req).damages[0]
    dd = calculate_action(diluc_expected_req).damages[0]
    assert kaveh_hit.details['amount'] == pytest.approx(kd.critical if kaveh_hit.details['critical'] else kd.non_critical)
    assert diluc_hit.details['amount'] == pytest.approx(dd.critical if diluc_hit.details['critical'] else dd.non_critical)


# ---------------------------------------------------------------------------
# 3. 浪影阔剑 tidalshadow
# ---------------------------------------------------------------------------


def test_tidalshadow_triggers_on_self_heal_including_overheal_and_zero_and_off_field():
    diluc = _member(DILUC, 'tidalshadow', refinement=5)
    barbara = _member(BARBARA, 'favoniuscodex')
    party = [diluc, barbara]

    base_req = ActionRequest(
        party=party,
        active_index=1,  # 芭芭拉前台，迪卢克后台
        caster_index=1,
        action=_skill_action(BARBARA, 'skill'),
        enemy=_enemy(),
        health_states={
            DILUC.character_id: HealthState(current=20000, maximum=20000),
            BARBARA.character_id: HealthState(current=10000, maximum=20000),
        },
    )
    base_atk_stat = resolve_member_stats(base_req, 0)['attack']
    base_atk = diluc.character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value + resolve_weapon_properties(diluc.weapon)[1]

    # 1) 仅队友受治疗时装备者不触发
    other_req = base_req.model_copy(deep=True)
    other_eff = ActionEffects()
    _settle_healing_phase(
        other_req, other_eff,
        [TargetHealingResult(target_index=1, target_id=BARBARA.character_id, healing=_heal_res(1500.0))],
        [HealthChange(source_id=BARBARA.character_id, target_id=BARBARA.character_id, amount=1500.0, reason='healing')],
        'healing',
        party[1],
    )
    other_req = apply_effects(other_req, other_eff.applied_effects)
    assert resolve_member_stats(other_req, 0)['attack'] == pytest.approx(base_atk_stat)

    # 2) 后台满血溢出治疗也触发
    over_req = base_req.model_copy(deep=True)
    snap = copy.deepcopy(over_req)
    over_eff = ActionEffects()
    _settle_healing_phase(
        over_req, over_eff,
        [TargetHealingResult(target_index=0, target_id=DILUC.character_id, healing=_heal_res(1500.0))],
        [HealthChange(source_id=BARBARA.character_id, target_id=DILUC.character_id, amount=1500.0, reason='healing')],
        'healing',
        party[1],
    )
    over_req = apply_effects(over_req, over_eff.applied_effects)
    assert resolve_member_stats(over_req, 0)['attack'] == pytest.approx(base_atk_stat + base_atk * 0.48)
    assert resolve_member_stats(snap, 0)['attack'] == pytest.approx(base_atk_stat)

    # 3) 治疗量为 0 仍触发（与 gcsim OnHeal 一致）
    zero_req = base_req.model_copy(deep=True)
    zero_eff = ActionEffects()
    _settle_healing_phase(
        zero_req, zero_eff,
        [TargetHealingResult(target_index=0, target_id=DILUC.character_id, healing=_heal_res(0.0))],
        [HealthChange(source_id=BARBARA.character_id, target_id=DILUC.character_id, amount=0.0, reason='healing')],
        'healing',
        party[1],
    )
    zero_req = apply_effects(zero_req, zero_eff.applied_effects)
    assert resolve_member_stats(zero_req, 0)['attack'] == pytest.approx(base_atk_stat + base_atk * 0.48)


def test_tidalshadow_battle_expiry_and_isolation():
    diluc = _member(DILUC, 'tidalshadow', refinement=5)
    razor = _member(RAZOR, 'tidalshadow', refinement=1)
    bennett = _member(BENNETT, 'favoniussword')
    party = [bennett, diluc, razor]

    # 班尼特爆发治疗当前前台迪卢克（不治疗后台雷泽）
    out = simulate_battle(BattleRequest(
        party=party,
        health_states={
            BENNETT.character_id: HealthState(current=10000, maximum=20000),
            DILUC.character_id: HealthState(current=10000, maximum=20000),
            RAZOR.character_id: HealthState(current=10000, maximum=20000),
        },
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Swap(actor='diluc'),
            Wait(frames=600),
        ])],
    ))
    assert out.completed, out.error
    diluc_buffs = [
        (e.frame, e.details.get('operation'))
        for e in out.logs
        if e.kind == 'buff' and e.actor == DILUC.character_id and e.details.get('effect') == 'tidalshadow.atk_boost'
    ]
    razor_buffs = [
        e for e in out.logs
        if e.kind == 'buff' and e.actor == RAZOR.character_id and e.details.get('effect') == 'tidalshadow.atk_boost'
    ]
    assert diluc_buffs
    assert not razor_buffs
    last_refresh = max(f for f, op in diluc_buffs if op == 'refresh')
    assert (last_refresh + 480, 'expire') in diluc_buffs


# ---------------------------------------------------------------------------
# 4. 便携动力锯 portablepowersaw（共用 the_dockhands_assistant）
# ---------------------------------------------------------------------------


def test_portablepowersaw_shared_mechanisms_and_dockhand_unchanged():
    assert [m['id'] for m in DOCKHAND_MECHANISMS] == [
        'weapon:thedockhandsassistant.symbols',
        'weapon:thedockhandsassistant.roused',
        'weapon:thedockhandsassistant.expiry',
    ]
    assert [m['id'] for m in PORTABLE_POWER_SAW_MECHANISMS] == [
        'weapon:portablepowersaw.symbols',
        'weapon:portablepowersaw.roused',
        'weapon:portablepowersaw.expiry',
    ]


def test_portablepowersaw_symbols_roused_energy_and_isolation():
    diluc = _member(DILUC, 'portablepowersaw', refinement=5)
    razor = _member(RAZOR, 'portablepowersaw', refinement=1)
    bennett = _member(BENNETT, 'favoniussword')
    party = [bennett, diluc, razor]

    req = ActionRequest(
        party=party,
        active_index=0,
        caster_index=0,
        action=_skill_action(BENNETT, 'burst'),
        enemy=_enemy(),
        health_states={
            BENNETT.character_id: HealthState(current=10000, maximum=20000),
            DILUC.character_id: HealthState(current=10000, maximum=20000),
            RAZOR.character_id: HealthState(current=10000, maximum=20000),
        },
    )
    eff = ActionEffects()
    _settle_healing_phase(
        req, eff,
        [TargetHealingResult(target_index=1, target_id=DILUC.character_id, healing=_heal_res(1000.0))],
        [HealthChange(source_id=BENNETT.character_id, target_id=DILUC.character_id, amount=1000.0, reason='healing')],
        'healing',
        party[0],
    )
    assert req.equipment_states[DILUC.character_id].effect('weapon:portablepowersaw').stacks == 1
    assert RAZOR.character_id not in req.equipment_states

    # 在场施放战技触发奋起：消耗标记、提升精通 10s、登记 2s 后回能与 15s 限频
    cast_req = req.model_copy(update={'active_index': 1, 'caster_index': 1, 'action': _skill_action(DILUC, 'skill')})
    snap = copy.deepcopy(cast_req)
    res2 = calculate_action(cast_req)
    assert cast_req == snap
    after2 = apply_action_result(cast_req, res2)
    diluc_state = after2.equipment_states[DILUC.character_id].effect('weapon:portablepowersaw')
    assert diluc_state.stacks == 0
    assert diluc_state.ready is False
    assert diluc_state.last_consumed == 1

    base_em = resolve_member_stats(req, 1)['elemental_mastery']
    assert resolve_member_stats(after2, 1)['elemental_mastery'] == pytest.approx(base_em + 80.0)


def test_portablepowersaw_battle_delayed_energy_and_expiry():
    diluc = _member(DILUC, 'portablepowersaw', refinement=5)
    bennett = _member(BENNETT, 'favoniussword')
    party = [bennett, diluc]

    # 班尼特爆发治疗当前前台 -> 切迪卢克受治疗叠层 -> 施放战技 -> 切走，2 秒（120 帧）后仍回能，10 秒后精通到期
    out = simulate_battle(BattleRequest(
        party=party,
        equipment_states={DILUC.character_id: EquipmentState(energy=0.0)},
        health_states={
            BENNETT.character_id: HealthState(current=10000, maximum=20000),
            DILUC.character_id: HealthState(current=10000, maximum=20000),
        },
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Swap(actor='diluc'),
            Wait(frames=60),  # 等鼓舞领域至少治疗一次迪卢克
            ActionCommand(action='skill'),
            Swap(actor='bennett'),
            Wait(frames=700),
        ])],
    ))
    assert out.completed, out.error
    roused_logs = [
        e for e in out.logs
        if e.kind == 'buff' and e.actor == DILUC.character_id and e.details.get('effect') == 'portablepowersaw.em'
    ]
    assert roused_logs[0].details['operation'] == 'refresh'
    roused_frame = roused_logs[0].frame
    assert any(e.frame == roused_frame + 600 and e.details['operation'] == 'expire' for e in roused_logs)

    energy_logs = [
        e for e in out.logs
        if e.kind == 'energy' and e.actor == DILUC.character_id and '便携动力锯' in str(e.details.get('reason'))
    ]
    assert len(energy_logs) == 1
    assert energy_logs[0].frame == roused_frame + 120
    assert energy_logs[0].details['after'] - energy_logs[0].details['before'] == pytest.approx(4.0)


# ---------------------------------------------------------------------------
# 5. 「究极霸王超级魔剑」 ultimateoverlordsmegamagicsword
# ---------------------------------------------------------------------------


@pytest.mark.parametrize('refinement,expected_atk_pct', [
    (1, 0.24),
    (5, 0.48),
])
def test_ultimateoverlordsmegamagicsword_permanent_atk(refinement, expected_atk_pct):
    razor = _member(RAZOR, 'ultimateoverlordsmegamagicsword', refinement=refinement)
    no_passive_base = (
        razor.character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value
        + resolve_weapon_properties(razor.weapon)[1]
    )
    req = ActionRequest(party=[razor], action=_skill_action(RAZOR, 'skill'), enemy=_enemy())
    snap = copy.deepcopy(req)

    atk_with_weapon = resolve_member_stats(req, 0)['attack']
    assert req == snap
    assert atk_with_weapon == pytest.approx(no_passive_base * (1 + expected_atk_pct))

    out = simulate_battle(BattleRequest(
        party=[razor],
        enemy=_enemy(),
        log_mode='full',
        rotations=[Rotation(steps=[ActionCommand(action='normal_attack_1'), Wait(frames=60)])],
    ))
    assert out.completed, out.error
    hit = next(e for e in out.logs if e.kind == 'damage' and e.actor == RAZOR.character_id)
    expected_dmg = calculate_action(req.model_copy(update={'action': _skill_action(RAZOR, 'normal_attack_1', level=10)})).damages[0]
    assert hit.details['amount'] == pytest.approx(
        expected_dmg.critical if hit.details['critical'] else expected_dmg.non_critical
    )
