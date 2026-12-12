"""character freminet: acceptance tests."""
import json
from pathlib import Path
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from enka.enums.gi import Element
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.events import Reaction, ReactionEvent
from gi_simulator.skills.freminet import (
    CHARACTER_ID,
    DEFINITION,
    FreminetInputs,
    FreminetState,
    cast_burst,
    cast_skill,
    charged_attack,
    charged_attack_final,
    high_plunge,
    low_plunge,
    normal_attack_1,
    plunge_collision,
)
from gi_simulator.skills.freminet.mechanics import on_event


def test_registration_and_upstream_data():
    registration = character_registration("freminet")
    assert registration.character_id == 10000085
    assert registration.constellation_id == 8501
    assert registration.energy_max == 60
    assert DEFINITION.talent_upgrades == {"combat1": 3, "combat2": 5}
    resolve(registration.validate_data)(None)


def test_explicit_pers_time_pressure_levels_and_constellations():
    freminet = PartyMember(character=load_character("freminet", level=90, ascension=6), constellation=2)
    req_skill = ActionRequest(party=[freminet], caster_index=0, active_index=0, action=cast_skill())
    res_skill = calculate_action(req_skill)
    assert res_skill.damages[0].breakdown.skill_multiplier == pytest.approx(1.49472)
    assert res_skill.character_states[CHARACTER_ID].pers_time is True
    assert res_skill.character_states[CHARACTER_ID].skill_stacks == 0
    assert len(res_skill.followups) == 1  # 灵息之刺

    # 不触发灵息之刺的显式输入
    req_no_sb = req_skill.model_copy(
        update={"character_inputs": {CHARACTER_ID: FreminetInputs(spiritbreath_ready=False)}}
    )
    res_no_sb = calculate_action(req_no_sb)
    assert len(res_no_sb.followups) == 0

    # 普攻叠阶 0 -> 1 -> 2 -> 3 -> 4，然后第 5 次普攻替换为 4 阶高压粉碎
    req = apply_action_result(req_skill, res_skill)
    na_action = SkillAction(character_key="freminet", character_id=CHARACTER_ID, key="normal_attack_1")
    for expected_stack in (1, 2, 3, 4):
        req_na = req.model_copy(update={"action": na_action})
        res_na = calculate_action(req_na)
        assert res_na.character_states[CHARACTER_ID].skill_stacks == expected_stack
        assert len(res_na.followups) == 1
        assert res_na.followups[0].skill.source.key == "skill_frost"
        req = apply_action_result(req_na, res_na)

    res_lv4 = calculate_action(req.model_copy(update={"action": na_action}))
    assert len(res_lv4.damages) == 1
    assert res_lv4.damages[0].breakdown.skill_multiplier == pytest.approx(4.38192)
    assert res_lv4.character_states[CHARACTER_ID].pers_time is False
    assert res_lv4.character_states[CHARACTER_ID].skill_stacks == 0
    assert sum(e.amount for e in res_lv4.energy_events) == pytest.approx(3.0)


def test_charged_and_plunge_components():
    freminet = PartyMember(character=load_character("freminet", level=90, ascension=6), constellation=3)
    for fn in (charged_attack, charged_attack_final, plunge_collision, low_plunge, high_plunge):
        req = ActionRequest(party=[freminet], caster_index=0, active_index=0, action=fn())
        res = calculate_action(req)
        assert res.damages[0].expected > 0
        assert res.damages[0].breakdown.effective_talent_level == 13


def test_a4_c1_c4_c6_reaction_hooks_and_shared_icd():
    freminet = PartyMember(character=load_character("freminet", level=90, ascension=6), constellation=6)
    req_e = ActionRequest(party=[freminet], caster_index=0, active_index=0, action=cast_skill())
    res_e = calculate_action(req_e)
    req = apply_action_result(req_e, res_e)

    # 触发一次碎冰 -> 激活 A4，C4/C6 各 1 层，进入 0.3s 共用限频
    from gi_simulator.models.actions import ActionEffects
    effects = ActionEffects()
    on_event(req, ReactionEvent(reaction=Reaction.SHATTER, source_id=CHARACTER_ID, elements=[Element.CRYO]), effects)
    state = req.character_states[CHARACTER_ID]
    assert state.a4_active is True
    assert state.c4_stacks == 1
    assert state.c6_stacks == 1
    assert state.c4_c6_icd_active is True

    # 限频期间再次触发超导不会继续叠层
    on_event(req, ReactionEvent(reaction=Reaction.SUPERCONDUCT, source_id=CHARACTER_ID, elements=[Element.CRYO, Element.ELECTRO]), effects)
    assert state.c4_stacks == 1
    assert state.c6_stacks == 1

    # 非菲米尼触发不生效
    state.c4_c6_icd_active = False
    on_event(req, ReactionEvent(reaction=Reaction.SUPERCONDUCT, source_id=10000031, elements=[Element.CRYO, Element.ELECTRO]), effects)
    assert state.c4_stacks == 1

    # 解除限频后再触发两次星超导与冰冻：C4 上限 2，C6 上限 3
    on_event(req, ReactionEvent(reaction=Reaction.STELLAR_CONDUCT, source_id=CHARACTER_ID, elements=[Element.CRYO, Element.ELECTRO]), effects)
    assert state.c4_stacks == 2
    assert state.c6_stacks == 2
    state.c4_c6_icd_active = False
    on_event(req, ReactionEvent(reaction=Reaction.FREEZE, source_id=CHARACTER_ID, elements=[Element.CRYO, Element.HYDRO]), effects)
    assert state.c4_stacks == 2
    assert state.c6_stacks == 3


def test_battle_pers_expiry_clears_stacks_and_burst_switch_keeps_pers_time():
    # 1. 佩伊刻计 10 秒到期后清零压力阶级，normal 恢复普攻，skill 恢复上挑
    res_expire = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character("freminet"), constellation=0)],
        rotations=[Rotation(steps=[
            ActionCommand(action="skill"),
            ActionCommand(action="normal"),
            ActionCommand(action="normal"),
            ActionCommand(action="normal"),
            ActionCommand(action="normal"),
            Wait(frames=600),
            ActionCommand(action="normal"),
            ActionCommand(action="skill"),
            Wait(frames=60),
        ])],
        damage_mode="expected",
        log_mode="full",
    ))
    assert res_expire.completed
    actions = [ev.details["action"] for ev in res_expire.logs if ev.kind == "action_start" and not ev.details.get("background")]
    assert actions == [
        "skill",
        "normal_attack_1",
        "normal_attack_2",
        "normal_attack_3",
        "normal_attack_4",
        "normal_attack_1",
        "skill",
    ]

    # 2. 爆发中切人离场再切回：潜猎模式解除，但佩伊刻计保留
    res_switch = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character("freminet"), constellation=0),
            PartyMember(character=load_character("shenhe"), constellation=0),
        ],
        equipment_states={"freminet": {"energy": 60}},
        rotations=[Rotation(steps=[
            ActionCommand(action="burst"),
            ActionCommand(action="skill"),
            Swap(actor="shenhe"),
            ActionCommand(action="skill"),
            Swap(actor="freminet"),
            ActionCommand(action="normal"),
            ActionCommand(action="normal"),
            ActionCommand(action="skill"),
            Wait(frames=60),
        ])],
        damage_mode="expected",
        log_mode="full",
    ))
    assert res_switch.completed
    assert any(
        ev.kind == "state_expire" and ev.details.get("key") == "freminet.stalking" and ev.details.get("reason") == "switch"
        for ev in res_switch.logs
    )
    # 2 次普攻在非潜猎模式下只叠到 2 阶高压粉碎（同时造成冰和物理 2 段伤害）
    pressure_logs = [
        ev for ev in res_switch.logs
        if ev.kind == "damage" and "二阶高压粉碎" in ev.details.get("skill", "")
    ]
    assert len(pressure_logs) == 2


def test_freminet_freeze_team_example_shatter_and_a4(tmp_path):
    from scripts.compare_gcsim import ours
    data = json.loads(Path("examples/gcsim/freminet_freeze_team.json").read_text())
    res = ours(data, tmp_path)
    assert res.completed
    shatter_logs = [
        ev for ev in res.logs
        if ev.kind == "damage" and ev.details.get("skill") == "shatter" and ev.actor == CHARACTER_ID
    ]
    assert len(shatter_logs) >= 1
    pressure_logs = [
        ev for ev in res.logs
        if ev.kind == "damage" and "四阶高压粉碎" in ev.details.get("skill", "")
    ]
    assert len(pressure_logs) == 2
    assert any(
        u.get("name") == "并流式冷凝机关"
        for log in pressure_logs
        for u in log.details.get("buff_usages", [])
    )


def test_example_runs():
    from examples.freminet import main
    main()

