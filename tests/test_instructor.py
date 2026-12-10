"""教官（instructor）验收测试。"""
import importlib
import pytest

from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, NightsoulBurstEvent,
    PartyMember, Reaction, ReactionEvent, Rotation, ShieldEvent,
    SimulationRequest, Skill, Swap, active_buffs, apply_action_result,
    artifacts_from_stats, calculate_damage, load_character,
    record_combat_events, simulate_battle,
)
from gi_simulator.data.artifacts import normalize_sets, read_artifact_set
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.stats import sum_buffs
from gi_simulator.equipment.artifacts.instructor.definition import (
    ARTIFACT_RULES, MECHANISMS,
)
from gi_simulator.equipment.artifacts.instructor.validation import validate_record
from gi_simulator.equipment.artifacts.stats import artifact_buffs
from gi_simulator.extensions.registry import equipment_registration


def _artifacts(count=4, key='instructor'):
    return artifacts_from_stats(
        main_stats={'sands': 'attack_percent', 'goblet': 'pyro_damage_bonus', 'circlet': 'crit_damage'},
        substats={},
        sets={key: count} if count else {},
    )


def _party(holder_pieces=4, second_holder_pieces=0):
    members = [
        PartyMember(character=load_character('bennett'), artifacts=_artifacts(holder_pieces)),
        PartyMember(character=load_character('xiangling'), artifacts=_artifacts(second_holder_pieces)),
        PartyMember(character=load_character('xingqiu')),
    ]
    return ActionRequest(
        action=Skill(name='hit', element='pyro', multiplier=100, damage_type='skill'),
        party=members,
        caster_index=0,
        active_index=0,
    )


def _em_bonus(request, member_index):
    buffs = active_buffs(request.party[member_index].buffs)
    return sum_buffs(buffs)['elemental_mastery']


def test_registration_validation_and_mechanisms():
    registration = equipment_registration('artifact:instructor')
    assert registration.key == 'instructor'
    assert registration.identity == 10007
    assert registration.min_pieces == 4

    assert normalize_sets({'教官': 4}) == {'instructor': 4}
    assert normalize_sets({10007: 2}) == {'instructor': 2}

    record = read_artifact_set('instructor')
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
    assert len(ARTIFACT_RULES['manual']) == 1


def test_two_piece_mastery_bonus():
    bennett = load_character('bennett')
    for pieces, expected in [(0, 0), (1, 0), (2, 80), (4, 80)]:
        build = _artifacts(pieces)
        em_total = sum(b.elemental_mastery for b in artifact_buffs(build, bennett))
        assert em_total == pytest.approx(expected)

    base = calculate_damage(SimulationRequest(
        character=bennett,
        artifacts=_artifacts(0),
        skill=Skill(name='pyro', element='pyro', multiplier=100, damage_type='skill'),
        reaction=Reaction.VAPORIZE,
    )).expected
    two_pc = calculate_damage(SimulationRequest(
        character=bennett,
        artifacts=_artifacts(2),
        skill=Skill(name='pyro', element='pyro', multiplier=100, damage_type='skill'),
        reaction=Reaction.VAPORIZE,
    )).expected
    four_pc = calculate_damage(SimulationRequest(
        character=bennett,
        artifacts=_artifacts(4),
        skill=Skill(name='pyro', element='pyro', multiplier=100, damage_type='skill'),
        reaction=Reaction.VAPORIZE,
    )).expected
    assert two_pc > base
    assert four_pc == pytest.approx(two_pc)


def test_four_piece_reaction_event_explicit():
    # 装备者在场触发元素反应 -> 全队元素精通 +120，不修改原请求
    req = _party(holder_pieces=4)
    before = req.model_copy(deep=True)
    res = record_combat_events(req, [
        ReactionEvent(source_id=10000032, reaction=Reaction.VAPORIZE, elements=['pyro', 'hydro']),
    ])
    assert req == before
    assert len(res.applied_effects) == len(req.party)
    assert all(e.duration == 8 for e in res.applied_effects)
    carried = apply_action_result(req, res)
    for idx in range(len(carried.party)):
        assert _em_bonus(carried, idx) == pytest.approx(120)

    # 非 Extra 精通：non_extra=True 同样计入 120 点（gcsim AddStatMod 未设 Extra）
    base_non_extra = resolve_member_stats(req, 1, non_extra=True)['elemental_mastery']
    buffed_non_extra = resolve_member_stats(carried, 1, non_extra=True)['elemental_mastery']
    assert buffed_non_extra - base_non_extra == pytest.approx(120)

    # 装备者不在场触发反应 -> 不触发
    off_field = _party(holder_pieces=4)
    off_field.active_index = 1
    res_off = record_combat_events(off_field, [
        ReactionEvent(source_id=10000032, reaction=Reaction.VAPORIZE, elements=['pyro', 'hydro']),
    ])
    assert apply_action_result(off_field, res_off).party[0].buffs == []

    # 队友触发反应（即使装备者在场）-> 不触发
    teammate_react = _party(holder_pieces=4)
    res_tm = record_combat_events(teammate_react, [
        ReactionEvent(source_id=10000023, reaction=Reaction.VAPORIZE, elements=['pyro', 'hydro']),
    ])
    assert apply_action_result(teammate_react, res_tm).party[0].buffs == []

    # 燃烧进行中（ongoing=True）不触发；初次点燃（ongoing=False）触发
    burning_ongoing = record_combat_events(req, [
        ReactionEvent(source_id=10000032, reaction=Reaction.BURNING, elements=['pyro', 'dendro'], ongoing=True),
    ])
    assert apply_action_result(req, burning_ongoing).party[0].buffs == []
    burning_start = record_combat_events(req, [
        ReactionEvent(source_id=10000032, reaction=Reaction.BURNING, elements=['pyro', 'dendro'], ongoing=False),
    ])
    assert _em_bonus(apply_action_result(req, burning_start), 2) == pytest.approx(120)

    # 碎冰同样触发（与 gcsim ReactionEventStartDelim..ReactionEventEndDelim 一致）
    shatter = record_combat_events(req, [
        ReactionEvent(source_id=10000032, reaction=Reaction.SHATTER, elements=['cryo']),
    ])
    assert _em_bonus(apply_action_result(req, shatter), 1) == pytest.approx(120)

    # 非反应事件 -> 忽略
    non_reaction = record_combat_events(req, [
        ShieldEvent(source_id=10000032, shield_type='character', element='pyro', absorption=1000, duration=10),
        NightsoulBurstEvent(source_id=10000032),
    ])
    assert apply_action_result(req, non_reaction).party[0].buffs == []

    # 仅装备 2 件 -> 不触发四件套
    two_pc = _party(holder_pieces=2)
    res_2pc = record_combat_events(two_pc, [
        ReactionEvent(source_id=10000032, reaction=Reaction.VAPORIZE, elements=['pyro', 'hydro']),
    ])
    assert apply_action_result(two_pc, res_2pc).party[0].buffs == []


def test_multiple_holders_do_not_stack():
    dual = _party(holder_pieces=4, second_holder_pieces=4)
    dual.active_index = 0
    dual = apply_action_result(dual, record_combat_events(dual, [
        ReactionEvent(source_id=10000032, reaction=Reaction.VAPORIZE, elements=['pyro', 'hydro']),
    ]))
    dual.active_index = 1
    dual = apply_action_result(dual, record_combat_events(dual, [
        ReactionEvent(source_id=10000023, reaction=Reaction.MELT, elements=['pyro', 'cryo']),
    ]))
    for idx in range(len(dual.party)):
        assert _em_bonus(dual, idx) == pytest.approx(120)


def _run_battle(bennett_pieces, *, log_mode='full'):
    """芭芭拉挂水 → 班尼特战技在场触发蒸发（教官 4 生效 8 秒）→ 可莉挂火 → 凯亚在 8 秒内和 8 秒后各融化一次。"""
    party = [
        PartyMember(character=load_character('barbara')),
        PartyMember(character=load_character('bennett'), artifacts=_artifacts(bennett_pieces)),
        PartyMember(character=load_character('klee')),
        PartyMember(character=load_character('kaeya')),
    ]
    steps = [
        ActionCommand(actor='barbara', action='normal'),
        Swap(actor='bennett'),
        ActionCommand(actor='bennett', action='skill'),
        Swap(actor='klee'),
        ActionCommand(actor='klee', action='normal'),
        Swap(actor='kaeya'),
        ActionCommand(actor='kaeya', action='skill'),
        Swap(actor='klee'),
        ActionCommand(actor='klee', action='walk_420'),
        ActionCommand(actor='klee', action='normal'),
        Swap(actor='kaeya'),
        ActionCommand(actor='kaeya', action='skill'),
    ]
    return simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=steps)],
        damage_mode='expected',
        log_mode=log_mode,
    ))


def test_simulate_battle_on_field_trigger_refresh_and_expiry():
    # 班尼特 4 教官 vs 2 教官（两者班尼特自身 2 件精通相同，区别只在 4 件全队精通）
    with_4pc = _run_battle(4)
    with_2pc = _run_battle(2)
    assert with_4pc.completed and with_2pc.completed

    inst_logs = [e for e in with_4pc.logs if e.kind == 'buff' and e.details.get('effect') == 'instructor']
    assert any(e.details.get('operation') == 'refresh' for e in inst_logs)
    assert any(e.details.get('operation') == 'expire' for e in inst_logs)
    assert not any(e.kind == 'buff' and e.details.get('effect') == 'instructor' for e in with_2pc.logs)

    # 凯亚第一次战技在教官 8 秒内触发融化，伤害高于 2 件套；第二次战技在 8 秒到期后融化，回到 2 件套水平
    def kaeya_skills(result):
        return [e.details['amount'] for e in result.logs
                if e.kind == 'damage' and e.actor == 10000015]

    hits_4 = kaeya_skills(with_4pc)
    hits_2 = kaeya_skills(with_2pc)
    assert len(hits_4) == len(hits_2) == 2
    assert hits_4[0] > hits_2[0] * 1.15
    assert hits_4[1] == pytest.approx(hits_2[1])

    # 日志开关不影响数值
    no_log = _run_battle(4, log_mode='none')
    assert no_log.total_damage == pytest.approx(with_4pc.total_damage)


def test_simulate_battle_refresh_extends_duration():
    # 第 1 次触发后约 4 秒再次在场触发反应 -> 刷新 8 秒计时，旧到期不清除新 Buff
    party = [
        PartyMember(character=load_character('barbara')),
        PartyMember(character=load_character('bennett'), artifacts=_artifacts(4)),
        PartyMember(character=load_character('klee')),
        PartyMember(character=load_character('kaeya')),
    ]
    steps = [
        ActionCommand(actor='barbara', action='normal'),
        Swap(actor='bennett'),
        ActionCommand(actor='bennett', action='skill'),
        ActionCommand(actor='bennett', action='walk_240'),
        Swap(actor='barbara'),
        ActionCommand(actor='barbara', action='normal'),
        Swap(actor='bennett'),
        ActionCommand(actor='bennett', action='skill'),
        Swap(actor='klee'),
        ActionCommand(actor='klee', action='walk_240'),
        ActionCommand(actor='klee', action='normal'),
        Swap(actor='kaeya'),
        ActionCommand(actor='kaeya', action='skill'),
    ]
    refreshed = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=steps)],
        damage_mode='expected',
        log_mode='full',
    ))
    assert refreshed.completed
    refreshes = [e.frame for e in refreshed.logs
                 if e.kind == 'buff' and e.details.get('effect') == 'instructor' and e.details.get('operation') == 'refresh']
    expires = [e.frame for e in refreshed.logs
               if e.kind == 'buff' and e.details.get('effect') == 'instructor' and e.details.get('operation') == 'expire']
    # 两次触发分别给 4 名队员施加 -> 共 8 条 refresh，第一次到期被版本取消，到凯亚出手时仍在第 2 次 8 秒窗口内
    assert len(refreshes) == 8
    kaeya_hit = next(e for e in refreshed.logs if e.kind == 'damage' and e.actor == 10000015)
    assert any(u['name'] == '教官·元素精通' for u in kaeya_hit.details['buff_usages'])
    assert not any(frame < kaeya_hit.frame for frame in expires)


def test_simulate_battle_off_field_holder_does_not_trigger():
    # 菲谢尔装备教官 4 召唤奥兹后退场，行秋挂水，奥兹后台触发感电 -> 菲谢尔不在场，不触发教官 4
    party = [
        PartyMember(character=load_character('fischl'), artifacts=_artifacts(4)),
        PartyMember(character=load_character('xingqiu')),
    ]
    steps = [
        ActionCommand(actor='fischl', action='skill'),
        Swap(actor='xingqiu'),
        ActionCommand(actor='xingqiu', action='skill'),
        ActionCommand(actor='xingqiu', action='walk_120'),
    ]
    result = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=steps)],
        damage_mode='expected',
        log_mode='full',
    ))
    assert result.completed
    assert any(e.kind == 'reaction' and e.actor == 10000031 for e in result.logs)
    assert not any(e.kind == 'buff' and e.details.get('effect') == 'instructor' for e in result.logs)
