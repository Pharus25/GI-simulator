"""瓦雷莎：数据校验、技能机制、命座、夜魂加持与按帧战斗验收测试。"""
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
from gi_simulator.catalog.characters import VARESA
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.events import NightsoulBurstEvent
from gi_simulator.skills.varesa.actions import (
    burst_kablam,
    burst_kick,
    cast_burst,
    cast_burst_kablam,
    cast_charged_attack,
    cast_fiery_high_plunge,
    cast_fiery_skill_free,
    cast_high_plunge,
    cast_skill,
    charged_attack,
    high_plunge,
    normal_attack_1,
)
from gi_simulator.skills.varesa.models import VaresaState


def _member(cons: int = 0, ascension: int = 6):
    lvl = {6: 90, 4: 70, 1: 40, 0: 20}[ascension]
    return [PartyMember(character=load_character("varesa", level=lvl, ascension=ascension), constellation=cons)]


def _battle_party(cons: int = 0):
    return [{"character": "varesa", "constellation": cons}]


def test_registration_and_upstream_data():
    registration = character_registration("varesa")
    resolve(registration.validate_data)(None)
    assert registration.energy_max == 70
    assert registration.skill_casts == ("fiery_skill", "fiery_skill_free")


def _dmg(res) -> float:
    return sum(d.expected for d in res.damages)


def test_single_hit_components_and_constellation_upgrades():
    c0 = ActionRequest(party=_member(0), action=normal_attack_1(level=10))
    c3 = ActionRequest(party=_member(3), action=burst_kick(level=10))
    c5 = ActionRequest(party=_member(5), action=high_plunge(level=10))

    assert normal_attack_1(level=10).nightsoul is False
    assert charged_attack(level=10).nightsoul is True
    assert high_plunge(level=10).nightsoul is True
    assert burst_kablam(level=10).damage_type == "plunge"
    assert burst_kablam(level=10).nightsoul is True

    # C3 upgrades burst (combat3), C5 upgrades normal/plunge (combat1)
    assert _dmg(calculate_action(c3)) > _dmg(calculate_action(
        ActionRequest(party=_member(0), action=burst_kick(level=10))
    ))
    assert _dmg(calculate_action(c5)) > _dmg(calculate_action(
        ActionRequest(party=_member(0), action=high_plunge(level=10))
    ))
    assert _dmg(calculate_action(c0)) > 0


def test_explicit_skill_plunge_fiery_passion_and_kablam():
    req = ActionRequest(party=_member(0), action=cast_skill())
    res_skill = calculate_action(req)
    state = res_skill.character_states[VARESA.character_id]
    assert isinstance(state, VaresaState)
    assert state.nightsoul == 20.0
    assert state.follow_up is True
    assert state.rainbow_crash is True
    assert state.blessing is False

    # Follow-up charged attack consumes follow_up
    req = apply_action_result(req, res_skill).model_copy(update={"action": cast_charged_attack()})
    res_ca = calculate_action(req)
    state = res_ca.character_states[VARESA.character_id]
    assert state.follow_up is False
    assert state.rainbow_crash is True

    # Plunge reaches 40 nightsoul -> enters Fiery Passion (blessing) & grants free skill + apex_drive
    req = apply_action_result(req, res_ca).model_copy(update={"action": cast_high_plunge()})
    res_plunge = calculate_action(req)
    state = res_plunge.character_states[VARESA.character_id]
    assert state.blessing is True
    assert state.nightsoul == 40.0
    assert state.free_skill is True
    assert state.apex_drive is False
    assert state.rainbow_crash is False

    # Free fiery skill consumes free_skill and keeps blessing
    req = apply_action_result(req, res_plunge).model_copy(update={"action": cast_fiery_skill_free()})
    res_free = calculate_action(req)
    state = res_free.character_states[VARESA.character_id]
    assert state.free_skill is False
    assert state.apex_drive is False
    assert state.rainbow_crash is True

    # Fiery plunge consumes all nightsoul and exits blessing
    req = apply_action_result(req, res_free).model_copy(update={"action": cast_fiery_high_plunge()})
    res_fiery_plunge = calculate_action(req)
    state = res_fiery_plunge.character_states[VARESA.character_id]
    assert state.nightsoul == 0.0
    assert state.blessing is False
    assert state.apex_drive is True

    # Volcano Kablam consumes apex_drive on hit
    req = apply_action_result(req, res_fiery_plunge).model_copy(update={"action": cast_burst_kablam()})
    res_kablam = calculate_action(req)
    state = res_kablam.character_states[VARESA.character_id]
    assert state.apex_drive is False


def test_a1_a4_and_c1_c2_c4_c6():
    # A4: 2 stacks from NightsoulBurstEvent (+70% ATK)
    req_a4 = ActionRequest(
        party=_member(0),
        action=normal_attack_1(level=10),
        combat_events=[
            NightsoulBurstEvent(source_id=VARESA.character_id),
            NightsoulBurstEvent(source_id=VARESA.character_id),
        ],
    )
    res_base = calculate_action(ActionRequest(party=_member(0), action=normal_attack_1(level=10)))
    res_a4_event = calculate_action(req_a4)
    assert res_a4_event.character_states[VARESA.character_id].a4_stacks == 2
    res_a4 = calculate_action(apply_action_result(req_a4, res_a4_event))
    assert _dmg(res_a4) > _dmg(res_base)

    # C2: plunge always grants apex_drive & restores 11.5 energy on hit
    req_c2 = ActionRequest(party=_member(2), action=cast_high_plunge())
    res_c2 = calculate_action(req_c2)
    assert res_c2.character_states[VARESA.character_id].apex_drive is True
    assert any(ev.amount == 11.5 for ev in res_c2.energy_events)

    # C4: non-blessing burst grants c4_plunge_buff; blessing/apex burst gets +100% dmg
    req_c4_non = ActionRequest(party=_member(4), action=cast_burst())
    res_c4_non = calculate_action(req_c4_non)
    assert res_c4_non.character_states[VARESA.character_id].c4_plunge_buff is True

    req_c4_apex = ActionRequest(
        party=_member(4),
        action=cast_burst_kablam(),
        character_states={VARESA.character_id: VaresaState(blessing=True, apex_drive=True)},
    )
    req_c3_apex = ActionRequest(
        party=_member(3),
        action=cast_burst_kablam(),
        character_states={VARESA.character_id: VaresaState(blessing=True, apex_drive=True)},
    )
    assert _dmg(calculate_action(req_c4_apex)) > _dmg(calculate_action(req_c3_apex)) * 1.5

    # C6: apex_drive grants 30 energy + plunge/burst +10% CR / +100% CD
    req_c6 = ActionRequest(party=_member(6), action=cast_high_plunge())
    res_c6 = calculate_action(req_c6)
    assert any(ev.amount == 30.0 for ev in res_c6.energy_events)


def test_battle_rotation_free_skill_and_kablam_after_fiery_plunge():
    request = BattleRequest(
        party=_battle_party(0),
        damage_mode="expected",
        rotations=[
            Rotation(
                steps=[
                    ActionCommand(action="skill"),
                    ActionCommand(action="normal"),
                    ActionCommand(action="high_plunge"),
                    ActionCommand(action="skill"),
                    ActionCommand(action="normal"),
                    ActionCommand(action="high_plunge"),
                    ActionCommand(action="burst"),
                    Wait(frames=60),
                ]
            )
        ],
    )
    result = simulate_battle(request)
    assert result.completed, result.error
    actions = [log.details["action"] for log in result.logs if log.kind == "action_start"]
    assert actions == [
        "skill",
        "charged_attack",
        "high_plunge",
        "fiery_skill_free",
        "fiery_charged_attack",
        "fiery_high_plunge",
        "burst_kablam",
    ]
    final_varesa = result.final_state["characters"][str(VARESA.character_id)]
    assert final_varesa["blessing"] is False
    assert final_varesa["apex_drive"] is False
    assert final_varesa["nightsoul"] == 0.0


def test_battle_plunge_without_charge_or_xianyun_fails():
    request = BattleRequest(
        party=_battle_party(0),
        rotations=[Rotation(steps=[ActionCommand(action="high_plunge")])],
    )
    result = simulate_battle(request)
    assert not result.completed
    assert "high_plunge" in (result.error or "")


def test_battle_xianyun_adeptal_assist_plunge():
    request = BattleRequest(
        party=[
            {"character": "xianyun", "constellation": 0},
            {"character": "varesa", "constellation": 0},
        ],
        rotations=[
            Rotation(
                steps=[
                    ActionCommand(action="burst"),
                    Swap(actor="varesa"),
                    ActionCommand(action="jump"),
                    ActionCommand(action="high_plunge[collision=1]"),
                    ActionCommand(action="jump"),
                    ActionCommand(action="low_plunge"),
                ]
            )
        ],
    )
    result = simulate_battle(request)
    assert result.completed, result.error
    assert "角力搏摔 · 下坠期间伤害" in result.damage_by_skill
    assert "角力搏摔 · 低空/高空坠地冲击伤害 [param8]" in result.damage_by_skill
    assert "角力搏摔 · 低空/高空坠地冲击伤害 [param7]" in result.damage_by_skill
