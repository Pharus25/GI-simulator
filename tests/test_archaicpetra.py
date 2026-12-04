"""悠古的磐岩（archaicpetra）验收测试。"""
import importlib
from enka.enums.gi import Element
import pytest

from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, PartyMember,
    PickUpCrystallize, Reaction, ReactionEvent, Rotation, ShieldEvent,
    SimulationRequest, Skill, Swap, active_buffs, apply_action_result,
    artifacts_from_stats, calculate_damage, load_character,
    record_combat_events, simulate_battle,
)
from gi_simulator.data.artifacts import read_artifact_set
from gi_simulator.engine.stats import sum_buffs
from gi_simulator.equipment.artifacts.archaicpetra.definition import (
    ARTIFACT_RULES, MECHANISMS,
)
from gi_simulator.equipment.artifacts.archaicpetra.validation import validate_record
from gi_simulator.equipment.artifacts.stats import artifact_buffs
from gi_simulator.extensions.registry import equipment_registration


def _artifacts(count=4, key='archaicpetra'):
    return artifacts_from_stats(
        main_stats={'sands': 'attack_percent', 'goblet': 'hp_percent', 'circlet': 'crit_damage'},
        substats={},
        sets={key: count} if count else {},
    )


def _party(holder_pieces=4, second_holder_pieces=0):
    members = [
        PartyMember(character=load_character('zhongli'), artifacts=_artifacts(holder_pieces)),
        PartyMember(character=load_character('xiangling'), artifacts=_artifacts(second_holder_pieces)),
        PartyMember(character=load_character('kaeya')),
    ]
    return ActionRequest(
        action=Skill(name='hit', element='geo', multiplier=100, damage_type='skill'),
        party=members,
        caster_index=0,
        active_index=0,
    )


def _elemental_bonus(request, member_index, element):
    buffs = active_buffs(request.party[member_index].buffs)
    return sum_buffs(buffs)['elemental_damage_bonus'].get(element, 0)


def test_registration_validation_and_mechanisms():
    registration = equipment_registration('artifact:archaicpetra')
    assert registration.key == 'archaicpetra'
    assert registration.identity == 15014
    assert registration.min_pieces == 4

    record = read_artifact_set('archaicpetra')
    validate_record(record)
    with pytest.raises(ValueError, match='Artifact description changed'):
        validate_record({**record, 'effect2Pc': '描述已修改'})
    with pytest.raises(ValueError, match='Artifact description changed'):
        validate_record({**record, 'effect4Pc': '描述已修改'})

    for item in MECHANISMS:
        module_path, attr = item['implementation'].split(':')
        target = getattr(importlib.import_module(module_path), attr)
        assert callable(target)
    assert len(ARTIFACT_RULES['automatic']) == 1


def test_two_piece_geo_damage_bonus():
    zhongli = load_character('zhongli')
    for pieces, expected in [(0, 0), (1, 0), (2, 0.15), (4, 0.15)]:
        build = _artifacts(pieces)
        geo_total = sum(b.elemental_damage_bonus.get(Element.GEO, 0) for b in artifact_buffs(build, zhongli))
        assert geo_total == pytest.approx(expected)

    base = calculate_damage(SimulationRequest(
        character=zhongli,
        artifacts=_artifacts(0),
        skill=Skill(name='geo', element='geo', multiplier=100, damage_type='skill'),
    )).expected
    two_pc = calculate_damage(SimulationRequest(
        character=zhongli,
        artifacts=_artifacts(2),
        skill=Skill(name='geo', element='geo', multiplier=100, damage_type='skill'),
    )).expected
    four_pc = calculate_damage(SimulationRequest(
        character=zhongli,
        artifacts=_artifacts(4),
        skill=Skill(name='geo', element='geo', multiplier=100, damage_type='skill'),
    )).expected
    assert two_pc > base
    assert four_pc == pytest.approx(two_pc)


def test_crystallize_shield_event_explicit():
    # 装备者在场收到火元素结晶护盾 -> 全队火伤 +35%
    req = _party(holder_pieces=4)
    before = req.model_copy(deep=True)
    res = record_combat_events(req, [
        ShieldEvent(source_id=10000030, target_id=10000030, shield_type='crystallize', element='pyro'),
    ])
    assert req == before
    assert len(res.applied_effects) == len(req.party)
    carried = apply_action_result(req, res)
    for idx in range(len(carried.party)):
        assert _elemental_bonus(carried, idx, Element.PYRO) == pytest.approx(0.35)

    # 装备者不在场 -> 不触发
    off_field = _party(holder_pieces=4)
    off_field.active_index = 1
    res_off = record_combat_events(off_field, [
        ShieldEvent(source_id=10000030, target_id=10000023, shield_type='crystallize', element='pyro'),
    ])
    assert apply_action_result(off_field, res_off).party[0].buffs == []

    # 2件套 -> 不触发
    two_pc = _party(holder_pieces=2)
    res_2pc = record_combat_events(two_pc, [
        ShieldEvent(source_id=10000030, target_id=10000030, shield_type='crystallize', element='pyro'),
    ])
    assert apply_action_result(two_pc, res_2pc).party[0].buffs == []

    # 非结晶护盾 -> 不触发
    non_cryst = _party(holder_pieces=4)
    res_non = record_combat_events(non_cryst, [
        ShieldEvent(source_id=10000030, shield_type='character', element='geo', absorption=1000, duration=10),
    ])
    assert apply_action_result(non_cryst, res_non).party[0].buffs == []


def test_lunar_crystallize_event_explicit():
    # 装备者在场收到月结晶 ReactionEvent -> 全队水伤 +35%
    req = _party(holder_pieces=4)
    res = record_combat_events(req, [
        ReactionEvent(source_id=10000023, reaction=Reaction.LUNAR_CRYSTALLIZE, elements=['hydro', 'geo']),
    ])
    carried = apply_action_result(req, res)
    for idx in range(len(carried.party)):
        assert _elemental_bonus(carried, idx, Element.HYDRO) == pytest.approx(0.35)

    # 装备者不在场 -> 不触发
    off_field = _party(holder_pieces=4)
    off_field.active_index = 2
    res_off = record_combat_events(off_field, [
        ReactionEvent(source_id=10000030, reaction=Reaction.LUNAR_CRYSTALLIZE, elements=['hydro', 'geo']),
    ])
    assert apply_action_result(off_field, res_off).party[0].buffs == []


def test_overwrite_element_and_multiple_holders():
    # 同一装备者先火后冰 -> 只剩冰
    req = _party(holder_pieces=4)
    req = apply_action_result(req, record_combat_events(req, [
        ShieldEvent(source_id=10000030, shield_type='crystallize', element='pyro'),
    ]))
    assert _elemental_bonus(req, 1, Element.PYRO) == pytest.approx(0.35)

    req = apply_action_result(req, record_combat_events(req, [
        ShieldEvent(source_id=10000030, shield_type='crystallize', element='cryo'),
    ]))
    for idx in range(len(req.party)):
        assert _elemental_bonus(req, idx, Element.PYRO) == 0
        assert _elemental_bonus(req, idx, Element.CRYO) == pytest.approx(0.35)

    # 两名4件装备者分别触发（各自在场时）-> 只剩最新的元素
    dual = _party(holder_pieces=4, second_holder_pieces=4)
    dual.active_index = 0
    dual = apply_action_result(dual, record_combat_events(dual, [
        ShieldEvent(source_id=10000030, shield_type='crystallize', element='pyro'),
    ]))
    assert _elemental_bonus(dual, 2, Element.PYRO) == pytest.approx(0.35)

    dual.active_index = 1
    dual = apply_action_result(dual, record_combat_events(dual, [
        ReactionEvent(source_id=10000023, reaction=Reaction.LUNAR_CRYSTALLIZE, elements=['hydro', 'geo']),
    ]))
    for idx in range(len(dual.party)):
        assert _elemental_bonus(dual, idx, Element.PYRO) == 0
        assert _elemental_bonus(dual, idx, Element.HYDRO) == pytest.approx(0.35)

    # 第一名装备者再次在场触发冰 -> 覆盖第二名装备者的水
    dual.active_index = 0
    dual = apply_action_result(dual, record_combat_events(dual, [
        ShieldEvent(source_id=10000030, shield_type='crystallize', element='cryo'),
    ]))
    for idx in range(len(dual.party)):
        assert _elemental_bonus(dual, idx, Element.HYDRO) == 0
        assert _elemental_bonus(dual, idx, Element.CRYO) == pytest.approx(0.35)


def _run_battle(petra_holder, pickup_actor):
    """班尼特挂火 + 钟离长按结晶产生火晶片，指定角色在场拾取，分别在 10 秒内和 10 秒后施放班尼特战技。"""
    party = [
        PartyMember(character=load_character('bennett'),
                    artifacts=_artifacts(4 if petra_holder == 'bennett' else 0)),
        PartyMember(character=load_character('zhongli'),
                    artifacts=_artifacts(4 if petra_holder == 'zhongli' else 0)),
    ]
    steps = [
        ActionCommand(actor='bennett', action='skill'),
        Swap(actor='zhongli'),
        ActionCommand(actor='zhongli', action='skill_hold'),
        ActionCommand(actor='zhongli', action='walk_60'),
        *([Swap(actor=pickup_actor)] if pickup_actor != 'zhongli' else []),
        PickUpCrystallize(element='pyro'),
        *([Swap(actor='bennett')] if pickup_actor != 'bennett' else []),
        ActionCommand(actor='bennett', action='walk_240'),
        ActionCommand(actor='bennett', action='skill'),
        ActionCommand(actor='bennett', action='walk_420'),
        ActionCommand(actor='bennett', action='skill'),
    ]
    return simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=steps)],
        damage_mode='expected',
        log_mode='full',
    ))


def test_simulate_battle_crystallize_pickup_and_expiry():
    # 钟离装备磐岩且在场拾取晶片 -> 班尼特后续战技获得 35% 火伤加成，10 秒（600 帧）后消失
    on_field = _run_battle(petra_holder='zhongli', pickup_actor='zhongli')
    assert on_field.completed
    pyro_buff_logs = [e for e in on_field.logs if e.kind == 'buff' and e.details.get('effect') == 'archaicpetra']
    assert any(e.details.get('operation') == 'refresh' for e in pyro_buff_logs)
    assert any(e.details.get('operation') == 'expire' for e in pyro_buff_logs)

    # 装备者不在场拾取（班尼特在场拾取）-> 不触发磐岩
    off_field = _run_battle(petra_holder='zhongli', pickup_actor='bennett')
    assert off_field.completed
    assert not any(e.kind == 'buff' and e.details.get('effect') == 'archaicpetra' for e in off_field.logs)

    # 验证班尼特在磐岩生效期间的战技伤害高于未触发时，且到期后回到未触发水平
    def bennett_skills(result):
        return [e.details['amount'] for e in result.logs
                if e.kind == 'damage' and e.actor == 10000032]

    on_hits = bennett_skills(on_field)
    off_hits = bennett_skills(off_field)
    assert len(on_hits) == len(off_hits) == 3
    # 第 2 次战技在 10 秒内（+35% 火伤），第 3 次战技在 10 秒后（已过期）
    assert on_hits[1] > off_hits[1] * 1.2
    assert on_hits[2] == pytest.approx(off_hits[2])
