"""五把四星单手剑（施放与事件类）验收测试。"""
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
    Healing,
    HitContext,
    PartyMember,
    Rotation,
    Skill,
    SkillAction,
    Swap,
    Wait,
    apply_action_result,
    apply_health_changes,
    calculate_action,
    load_character,
    record_combat_events,
    simulate_battle,
)
from gi_simulator.catalog.characters import ALBEDO, BENNETT, FISCHL, KAEYA, KEQING, KUKISHINOBU, NAHIDA, XINGQIU
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.effects import apply_effects
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models import HealingResult, TargetHealingResult
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.equipment.weapons.finale_of_the_deep.mechanics import SOURCE as FINALE_SOURCE
from gi_simulator.equipment.weapons.flute_of_ezpitzal.mechanics import SOURCE as FLUTE_SOURCE
from gi_simulator.equipment.weapons.leaf_of_consciousness.definition import (
    LEAF_PICKUP_FRAMES,
    mechanisms_for as leaf_mechanisms_for,
)
from gi_simulator.equipment.weapons.the_dockhands_assistant.mechanics import SOURCE as DOCKHAND_SOURCE
from gi_simulator.equipment.weapons.xiphos_moonlight.mechanics import expire_xiphos, refresh_xiphos
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.weapons import WeaponBuild


_REACTION_ELEMENTS = {
    Reaction.BURNING: ['pyro', 'dendro'],
    Reaction.QUICKEN: ['electro', 'dendro'],
    Reaction.AGGRAVATE: ['electro', 'dendro'],
    Reaction.SPREAD: ['electro', 'dendro'],
    Reaction.BLOOM: ['hydro', 'dendro'],
    Reaction.LUNAR_BLOOM: ['hydro', 'dendro'],
    Reaction.HYPERBLOOM: ['electro', 'hydro', 'dendro'],
    Reaction.BURGEON: ['pyro', 'hydro', 'dendro'],
    Reaction.VAPORIZE: ['pyro', 'hydro'],
}


def _member(character, weapon_key, refinement=1, *, buffs=None):
    char_key = character.key if hasattr(character, 'key') else character
    return PartyMember(
        character=load_character(char_key),
        weapon=WeaponBuild(key=weapon_key, refinement=refinement),
        buffs=list(buffs or ()),
    )


def _enemy():
    return Enemy(level=90)


def _skill_action(character, key='skill'):
    return SkillAction(character_id=character.character_id, character_key=character.key, key=key, level=1)


# ---------------------------------------------------------------------------
# 1. R1～R5 参数与描述变更报错
# ---------------------------------------------------------------------------


@pytest.mark.parametrize('key,expected_r1,expected_r5', [
    ('sapwoodblade', [60.0], [120.0]),
    ('xiphosmoonlight', [0.036], [0.072]),
    ('finaleofthedeep', [12.0, 2.4, 150.0], [24.0, 4.8, 300.0]),
    ('thedockhandsassistant', [40.0, 2.0], [80.0, 4.0]),
    ('fluteofezpitzal', [16.0], [32.0]),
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
# 2. 原木刀 sapwoodblade
# ---------------------------------------------------------------------------


def test_sapwoodblade_shared_mechanisms_helper():
    mechs = leaf_mechanisms_for('forestregalia', '森林王器')
    assert mechs[0]['id'] == 'weapon:forestregalia.leaf'
    assert mechs[0]['name'] == '森林王器·种识之叶'
    assert mechs[1]['id'] == 'weapon:forestregalia.icd'


@pytest.mark.parametrize('reaction,ongoing,expected_em', [
    (Reaction.BURNING, False, 120.0),
    (Reaction.QUICKEN, False, 120.0),
    (Reaction.AGGRAVATE, False, 120.0),
    (Reaction.SPREAD, False, 120.0),
    (Reaction.BLOOM, False, 120.0),
    (Reaction.LUNAR_BLOOM, False, 120.0),
    (Reaction.HYPERBLOOM, False, 120.0),
    (Reaction.BURGEON, False, 120.0),
    (Reaction.BURNING, True, 0.0),
    (Reaction.VAPORIZE, False, 0.0),
])
def test_sapwoodblade_explicit_reactions_and_icd(reaction, ongoing, expected_em):
    # 装备者（久岐忍）在后台，刻晴在前台；触发时直接给当前场上角色（刻晴）
    party = [_member(KEQING, 'fluteofezpitzal'), _member(KUKISHINOBU, 'sapwoodblade', refinement=5)]
    base_em = resolve_member_stats(ActionRequest(party=party, action=Skill(name='p', multiplier=0, element='none')), 0)[
        'elemental_mastery'
    ]
    req = ActionRequest(
        party=party,
        active_index=0,
        caster_index=1,
        action=Skill(name='ring', multiplier=100, element='electro'),
        enemy=_enemy(),
    )
    event = ReactionEvent(
        source_id=KUKISHINOBU.character_id,
        reaction=reaction,
        elements=_REACTION_ELEMENTS[reaction],
        ongoing=ongoing,
    )
    snapshot = copy.deepcopy(req)
    res = record_combat_events(req, [event])
    assert req == snapshot  # 输入不被修改
    next_req = apply_action_result(req, res)
    keqing_em = resolve_member_stats(next_req, 0)['elemental_mastery']
    assert keqing_em == pytest.approx(base_em + expected_em)

    if expected_em > 0:
        assert not next_req.equipment_states[KUKISHINOBU.character_id].effect('weapon:sapwoodblade').ready
        # 限频内再次触发不产生新效果（即使换到 1 号位）
        next_req.active_index = 1
        res2 = record_combat_events(
            next_req,
            [ReactionEvent(source_id=KUKISHINOBU.character_id, reaction=Reaction.AGGRAVATE, elements=['electro', 'dendro'])],
        )
        next_req2 = apply_action_result(next_req, res2)
        assert resolve_member_stats(next_req2, 1)['elemental_mastery'] == pytest.approx(
            resolve_member_stats(next_req, 1)['elemental_mastery']
        )


def test_sapwoodblade_non_stacking_exclusive_group():
    party = [_member(KEQING, 'sapwoodblade', refinement=1), _member(KAEYA, 'sapwoodblade', refinement=5)]
    base_em = resolve_member_stats(ActionRequest(party=party, action=Skill(name='p', multiplier=0, element='none')), 0)[
        'elemental_mastery'
    ]
    req = ActionRequest(
        party=party,
        active_index=0,
        action=Skill(name='hit', multiplier=100, element='electro'),
        enemy=_enemy(),
    )
    res = record_combat_events(
        req,
        [
            ReactionEvent(source_id=KEQING.character_id, reaction=Reaction.AGGRAVATE, elements=['electro', 'dendro']),
            ReactionEvent(source_id=KAEYA.character_id, reaction=Reaction.BURNING, elements=['pyro', 'dendro']),
        ],
    )
    next_req = apply_action_result(req, res)
    # 两把原木刀不叠加，保留强度更高的 R5（120 点）
    assert resolve_member_stats(next_req, 0)['elemental_mastery'] == pytest.approx(base_em + 120.0)


def test_sapwoodblade_battle_pickup_delay_and_expiry():
    # 刻晴（原木刀）在场触发超激化后立刻切给菲谢尔，60 帧后由菲谢尔拾取
    party = [_member(KEQING, 'sapwoodblade', refinement=5), _member(NAHIDA, 'athousandfloatingdreams'),
             _member(FISCHL, 'thestringless')]
    out = simulate_battle(BattleRequest(
        party=party,
        enemy=_enemy(),
        log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='nahida'),
            ActionCommand(actor='nahida', action='skill'),
            Swap(actor='keqing'),
            ActionCommand(actor='keqing', action='skill'),
            Swap(actor='fischl'),
            Wait(frames=800),
        ])],
    ))
    assert out.completed, out.error
    reaction_frame = next(
        e.frame for e in out.logs
        if e.kind == 'reaction' and e.actor == KEQING.character_id and e.details['reaction'] in ('quicken', 'aggravate')
    )
    buff_events = [e for e in out.logs if e.kind == 'buff' and e.details.get('effect') == 'leafofconsciousness.leaf']
    assert len(buff_events) == 2
    assert buff_events[0].frame == reaction_frame + LEAF_PICKUP_FRAMES
    assert buff_events[0].details['operation'] == 'refresh'
    assert buff_events[1].frame == reaction_frame + LEAF_PICKUP_FRAMES + 12 * 60
    assert buff_events[1].details['operation'] == 'expire'


# ---------------------------------------------------------------------------
# 3. 西福斯的月光 xiphosmoonlight
# ---------------------------------------------------------------------------


def test_xiphosmoonlight_explicit_non_extra_and_multi_holder_stacking():
    # 久岐忍有 80 常驻 EM 和 200 extra EM；西福斯只读 non_extra EM
    party = [
        _member(KUKISHINOBU, 'xiphosmoonlight', refinement=5, buffs=[
            Buff(name='const_em', elemental_mastery=80.0),
            Buff(name='extra_em', elemental_mastery=200.0, extra=True),
        ]),
        _member(KEQING, 'xiphosmoonlight', refinement=1, buffs=[Buff(name='keqing_em', elemental_mastery=100.0)]),
        _member(XINGQIU, 'sacrificialsword'),
    ]
    probe = ActionRequest(party=party, action=Skill(name='p', multiplier=0, element='none'))
    kuki_non_extra_em = resolve_member_stats(probe, 0, non_extra=True)['elemental_mastery']
    keqing_non_extra_em = resolve_member_stats(probe, 1, non_extra=True)['elemental_mastery']
    base_er = [resolve_member_stats(probe, i)['energy_recharge'] for i in range(3)]

    snapshot = copy.deepcopy(probe)
    req1 = refresh_xiphos(probe, KUKISHINOBU.character_id)
    assert probe == snapshot  # 输入不被修改
    req2 = refresh_xiphos(req1, KEQING.character_id)

    kuki_self = kuki_non_extra_em * 0.072 / 100.0
    kuki_party = kuki_self * 0.3
    keqing_self = keqing_non_extra_em * 0.036 / 100.0
    keqing_party = keqing_self * 0.3

    assert resolve_member_stats(req2, 0)['energy_recharge'] == pytest.approx(base_er[0] + kuki_self + keqing_party)
    assert resolve_member_stats(req2, 1)['energy_recharge'] == pytest.approx(base_er[1] + keqing_self + kuki_party)
    assert resolve_member_stats(req2, 2)['energy_recharge'] == pytest.approx(base_er[2] + kuki_party + keqing_party)
    # 西福斯加成为 extra=True，不计入 non_extra ER
    assert resolve_member_stats(req2, 0, non_extra=True)['energy_recharge'] == pytest.approx(base_er[0])

    req3 = expire_xiphos(req2, KUKISHINOBU.character_id)
    assert resolve_member_stats(req3, 0)['energy_recharge'] == pytest.approx(base_er[0] + keqing_party)
    assert resolve_member_stats(req3, 2)['energy_recharge'] == pytest.approx(base_er[2] + keqing_party)


def test_xiphosmoonlight_battle_periodic_refresh_and_energy():
    party = [
        _member(KUKISHINOBU, 'xiphosmoonlight', refinement=5, buffs=[Buff(name='em', elemental_mastery=500.0)]),
        _member(XINGQIU, 'sacrificialsword'),
    ]
    out = simulate_battle(BattleRequest(
        party=party,
        enemy=_enemy(),
        log_mode='full',
        rotations=[Rotation(steps=[
            Swap(actor='xingqiu'),
            ActionCommand(actor='xingqiu', action='burst'),
            ActionCommand(actor='xingqiu', action='skill'),
            Wait(frames=650),
        ])],
    ))
    assert out.completed, out.error
    refreshes = [e for e in out.logs if e.kind == 'weapon_effect' and e.details.get('effect') == 'xiphosmoonlight.refresh']
    assert [e.frame for e in refreshes] == [0, 600]
    probe_em = resolve_member_stats(ActionRequest(party=party, action=Skill(name='p', multiplier=0, element='none')), 0, non_extra=True)['elemental_mastery']
    expected_party_er = probe_em * 0.072 * 0.3
    assert refreshes[0].details['party_er'] == pytest.approx(expected_party_er)


# ---------------------------------------------------------------------------
# 4. 海渊终曲 finaleofthedeep
# ---------------------------------------------------------------------------


def test_finaleofthedeep_explicit_skill_bond_and_cumulative_clear():
    party = [_member(KAEYA, 'finaleofthedeep', refinement=5), _member(BENNETT, 'skywardblade')]
    req = ActionRequest(
        party=party,
        active_index=0,
        action=_skill_action(KAEYA, 'skill'),
        hit_contexts=[HitContext(hit=False)],  # 避免凯亚固有天赋二命中自疗提前抵消部分生命之契
        enemy=_enemy(),
    )
    max_hp = resolve_member_stats(req, 0)['hp']
    base_atk = resolve_member_stats(req, 0)['attack']
    for idx, m in enumerate(party):
        hp_m = resolve_member_stats(req, idx)['hp']
        req.health_states[m.character.id] = HealthState(current=hp_m, maximum=hp_m)
    snapshot = copy.deepcopy(req)

    # 1. 前台施放战技：攻击力 +24%，赋予 25% 生命上限的生命之契
    res = calculate_action(req)
    assert req == snapshot
    next_req = apply_action_result(req, res)
    expected_bond = max_hp * 0.25
    assert next_req.health_states[KAEYA.character_id].bond == pytest.approx(expected_bond)
    assert not next_req.equipment_states[KAEYA.character_id].effect(FINALE_SOURCE).ready
    # 24% 攻击力加成（15 秒）
    atk_after_skill = resolve_member_stats(next_req, 0)['attack']
    weapon_base = resolve_weapon_properties(party[0].weapon)[1]
    base = party[0].character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value + weapon_base
    assert atk_after_skill == pytest.approx(base_atk + 0.24 * base)

    # 2. 分两次清除生命之契：先抵消 1000（未清零，不触发），再抵消剩余全部（清零，按累计清除值计算）
    next_req, _, _ = apply_health_changes(
        next_req,
        [HealthChange(source_id=BENNETT.character_id, target_id=KAEYA.character_id, amount=1000.0, reason='healing')],
    )
    assert next_req.health_states[KAEYA.character_id].bond == pytest.approx(expected_bond - 1000.0)
    assert resolve_member_stats(next_req, 0)['attack'] == pytest.approx(atk_after_skill)

    next_req, _, eff = apply_health_changes(
        next_req,
        [HealthChange(source_id=BENNETT.character_id, target_id=KAEYA.character_id, amount=expected_bond, reason='healing')],
    )
    next_req = apply_effects(next_req, eff.applied_effects)
    assert next_req.health_states[KAEYA.character_id].bond == pytest.approx(0.0)
    expected_flat_atk = min(300.0, expected_bond * 0.048)
    assert resolve_member_stats(next_req, 0)['attack'] == pytest.approx(atk_after_skill + expected_flat_atk)
    assert next_req.equipment_states[KAEYA.character_id].effect(FINALE_SOURCE).collected_debt == pytest.approx(0.0)


def test_finaleofthedeep_non_trigger_and_battle_icd():
    # 后台或 followup 不触发
    party = [_member(BENNETT, 'skywardblade'), _member(KAEYA, 'finaleofthedeep', refinement=1)]
    req = ActionRequest(
        party=party,
        active_index=0,
        caster_index=1,
        action=_skill_action(KAEYA, 'skill'),
        enemy=_enemy(),
    )
    res = calculate_action(req)
    next_req = apply_action_result(req, res)
    assert KAEYA.character_id not in next_req.equipment_states

    # 按帧战斗：10 秒（600 帧）限频边界
    party_b = [_member(KAEYA, 'finaleofthedeep', refinement=1)]
    out = simulate_battle(BattleRequest(
        party=party_b,
        enemy=_enemy(),
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(actor='kaeya', action='skill'),
            Wait(frames=480),
            ActionCommand(actor='kaeya', action='skill'),  # 仍在 10 秒（600 帧）限频内，不触发
            Wait(frames=400),
            ActionCommand(actor='kaeya', action='skill'),  # 限频与战技冷却均已结束，再次触发
            Wait(frames=60),
        ])],
    ))
    assert out.completed, out.error
    buff_frames = [
        e.frame for e in out.logs
        if e.kind == 'buff' and e.details.get('effect') == 'finaleofthedeep.atk_percent' and e.details['operation'] == 'refresh'
    ]
    assert len(buff_frames) == 2
    casts = [e.frame for e in out.logs if e.kind == 'action_start' and e.details.get('action') == 'skill']
    assert len(casts) == 3 and casts[1] < 600 <= casts[2]
    assert buff_frames == [casts[0], casts[2]]


# ---------------------------------------------------------------------------
# 5. 船坞长剑 thedockhandsassistant
# ---------------------------------------------------------------------------


def test_dockhand_explicit_symbols_overflow_bond_and_consume():
    party = [
        _member(KAEYA, 'thedockhandsassistant', refinement=5),
        _member(BENNETT, 'skywardblade'),
        _member(XINGQIU, 'sacrificialsword'),
        _member(FISCHL, 'thestringless'),
    ]
    req = ActionRequest(party=party, active_index=0, action=Skill(name='p', multiplier=0, element='none'), enemy=_enemy())
    for m in party:
        hp = resolve_member_stats(req, party.index(m))['hp']
        req.health_states[m.character.id] = HealthState(current=hp, maximum=hp)
    base_em = resolve_member_stats(req, 0)['elemental_mastery']

    # 1. 0 枚标记时施放战技不进入 15 秒限频
    cast0 = calculate_action(req.model_copy(update={'action': _skill_action(KAEYA, 'skill'), 'hit_contexts': [HitContext(hit=False)]}))
    after_cast0 = apply_action_result(req, cast0)
    assert KAEYA.character_id not in after_cast0.equipment_states

    # 2. 满血溢出治疗仍计层；被生命之契完全抵消（effective+overflow=0）不计层
    # 给凯亚加 1000 生命之契，受 500 治疗（不计层），再受 2000 治疗（计 1 层）
    req_bond, _, _ = apply_health_changes(
        after_cast0,
        [HealthChange(source_id=KAEYA.character_id, target_id=KAEYA.character_id, amount=1000.0, reason='bond')],
    )
    from gi_simulator.engine.actions import _settle_healing_phase
    from gi_simulator.models.actions import ActionEffects
    eff = ActionEffects()
    def _heal_res(amount):
        return HealingResult(
            name='heal', scaling_stat_value=0.0, multiplier=0.0, flat=amount,
            healing_bonus=0.0, incoming_healing_bonus=0.0, amount=amount,
        )

    _settle_healing_phase(
        req_bond, eff,
        [TargetHealingResult(target_index=0, target_id=KAEYA.character_id, healing=_heal_res(500.0))],
        [HealthChange(source_id=BENNETT.character_id, target_id=KAEYA.character_id, amount=500.0, reason='healing')],
        'healing',
        party[1],
    )
    assert KAEYA.character_id not in req_bond.equipment_states

    _settle_healing_phase(
        req_bond, eff,
        [TargetHealingResult(target_index=0, target_id=KAEYA.character_id, healing=_heal_res(2000.0))],
        [HealthChange(source_id=BENNETT.character_id, target_id=KAEYA.character_id, amount=2000.0, reason='healing')],
        'healing',
        party[1],
    )
    assert req_bond.equipment_states[KAEYA.character_id].effect(DOCKHAND_SOURCE).stacks == 1

    # 再受两次满血溢出治疗，达到 3 枚上限
    for _ in range(3):
        _settle_healing_phase(
            req_bond, eff,
            [TargetHealingResult(target_index=0, target_id=KAEYA.character_id, healing=_heal_res(800.0))],
            [HealthChange(source_id=BENNETT.character_id, target_id=KAEYA.character_id, amount=800.0, reason='healing')],
            'healing',
            party[1],
        )
    assert req_bond.equipment_states[KAEYA.character_id].effect(DOCKHAND_SOURCE).stacks == 3

    # 前台施放元素爆发消耗 3 枚：+240 EM（10 秒），进入 15 秒限频
    burst_res = calculate_action(req_bond.model_copy(update={'action': _skill_action(KAEYA, 'burst')}))
    after_burst = apply_action_result(req_bond, burst_res)
    state_after = after_burst.equipment_states[KAEYA.character_id].effect(DOCKHAND_SOURCE)
    assert state_after.stacks == 0
    assert not state_after.ready
    assert resolve_member_stats(after_burst, 0)['elemental_mastery'] == pytest.approx(base_em + 240.0)


def test_dockhand_healer_wielder_and_delayed_energy_after_swap():
    # 装备者自己是治疗者（久岐忍），开战技治疗当前场上角色获得标记，并在切走后 2 秒仍恢复能量
    party = [_member(KUKISHINOBU, 'thedockhandsassistant', refinement=5), _member(KAEYA, 'primordialjadecutter')]
    out = simulate_battle(BattleRequest(
        party=party,
        enemy=_enemy(),
        log_mode='full',
        equipment_states={KUKISHINOBU.character_id: EquipmentState(energy=60.0)},
        rotations=[Rotation(steps=[
            ActionCommand(actor='kukishinobu', action='skill'),
            Wait(frames=120),  # 越祓草轮治疗当前场上角色（久岐忍），获得 1 枚坚忍标记
            ActionCommand(actor='kukishinobu', action='burst'),  # 消耗标记并触发 2 秒后回能
            Swap(actor='kaeya'),  # 切人退场，2 秒后仍应为久岐忍回能
            Wait(frames=200),
        ])],
    ))
    assert out.completed, out.error
    refunds = [
        e for e in out.logs
        if e.kind == 'energy' and e.actor == KUKISHINOBU.character_id and '船坞长剑' in str(e.details.get('reason'))
    ]
    assert len(refunds) == 1
    assert refunds[0].details['after'] - refunds[0].details['before'] == pytest.approx(4.0)
    burst_frame = next(e.frame for e in out.logs if e.kind == 'action_start' and e.actor == KUKISHINOBU.character_id and e.details.get('action') == 'burst')
    assert refunds[0].frame == burst_frame + 120


# ---------------------------------------------------------------------------
# 6. 息燧之笛 fluteofezpitzal
# ---------------------------------------------------------------------------


def test_fluteofezpitzal_explicit_and_battle_albedo_snapshot():
    party = [_member(ALBEDO, 'fluteofezpitzal', refinement=5), _member(KAEYA, 'fluteofezpitzal', refinement=1)]
    probe = ActionRequest(party=party, active_index=0, action=Skill(name='p', multiplier=0, element='none'), enemy=_enemy())
    albedo_def_0 = resolve_member_stats(probe, 0)['defense']
    kaeya_def_0 = resolve_member_stats(probe, 1)['defense']

    req = probe.model_copy(update={'action': _skill_action(ALBEDO, 'skill')})
    snapshot = copy.deepcopy(req)
    res = calculate_action(req)
    assert req == snapshot
    next_req = apply_action_result(req, res)
    # 精 5 防御力 +32%，阿贝多获得加成，后台凯亚不受影响
    base_def = party[0].character.stats[FightPropType.FIGHT_PROP_BASE_DEFENSE].value
    assert resolve_member_stats(next_req, 0)['defense'] == pytest.approx(albedo_def_0 + 0.32 * base_def)
    assert resolve_member_stats(next_req, 1)['defense'] == pytest.approx(kaeya_def_0)
    assert FLUTE_SOURCE == 'weapon:fluteofezpitzal'

    # 按帧战斗：施放战技后 15 秒（900 帧）到期
    out = simulate_battle(BattleRequest(
        party=[_member(ALBEDO, 'fluteofezpitzal', refinement=5)],
        enemy=_enemy(),
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(actor='albedo', action='skill'),
            Wait(frames=950),
        ])],
    ))
    assert out.completed, out.error
    buff_logs = [e for e in out.logs if e.kind == 'buff' and e.details.get('effect') == 'fluteofezpitzal.def_percent']
    assert [(e.frame, e.details['operation']) for e in buff_logs] == [(0, 'refresh'), (900, 'expire')]
