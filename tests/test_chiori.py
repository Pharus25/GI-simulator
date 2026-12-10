"""character chiori: acceptance tests."""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    PartyMember,
    Rotation,
    SimulationRequest,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    simulate_battle,
)
from gi_simulator.models.actions import SkillAction
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.chiori import (
    CHARACTER_ID,
    a1_tapestry,
    burst,
    cast_burst,
    cast_skill,
    kinu,
    normal_attack_1,
    skill_upward_sweep,
    tamoto,
)
from gi_simulator.skills.chiori.definition import C6_NA_DEF_RATIO, DEFINITION, KINU_DMG_RATIO
from gi_simulator.skills.chiori.models import ChioriInputs, ChioriState


def test_registration_and_upstream_data():
    registration = character_registration('chiori')
    resolve(registration.validate_data)(None)
    assert registration.energy_max == 50


def test_dual_scaling_and_kinu_damage():
    chiori = PartyMember(character=load_character('chiori', level=90, ascension=6), constellation=0)
    req = ActionRequest(party=[chiori], caster_index=0, active_index=0, action=cast_skill())
    stats = resolve_member_stats(req, 0)
    atk, defense = stats['attack'], stats['defense']

    res_e = calculate_action(req)
    sweep_atk = DEFINITION.parameter('combat2', 'param5', 10)
    sweep_def = DEFINITION.parameter('combat2', 'param6', 10)
    expected_base = atk * sweep_atk + defense * sweep_def
    res_manual = calculate_damage(SimulationRequest(
        character=chiori.character,
        skill=skill_upward_sweep(level=10),
        additive_base_damage=defense * sweep_def,
    ))
    assert res_e.damages[0].expected == pytest.approx(res_manual.expected, rel=1e-6)

    # 「绢」为「袖」伤害的 170%（攻击力与防御力同时放大 1.7 倍）
    res_tamoto = calculate_action(req.model_copy(update={'action': tamoto(level=10)}))
    res_kinu = calculate_action(req.model_copy(update={'action': kinu(level=10)}))
    assert res_kinu.damages[0].expected == pytest.approx(res_tamoto.damages[0].expected * KINU_DMG_RATIO, rel=1e-6)


def test_c1_and_a4_and_a1_branches():
    chiori_c1 = PartyMember(character=load_character('chiori', level=90, ascension=6), constellation=1)
    zhongli = PartyMember(character=load_character('zhongli', level=90, ascension=6), constellation=0)
    bennett_c6 = PartyMember(character=load_character('bennett', level=90, ascension=6), constellation=6)

    # C1 双岩施放战技直接唤出第二只袖并触发 A4 (+20% 岩伤)
    req = ActionRequest(party=[chiori_c1, zhongli, bennett_c6], caster_index=0, active_index=0, action=cast_skill())
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)
    state = req.character_states[CHARACTER_ID]
    assert state.tamoto_active is True
    assert state.tamoto_construct_active is True
    assert state.a1_window is True
    assert any(e.buff.elemental_damage_bonus for e in res_e.applied_effects)

    # A1 织锦：再次点按战技激活 2 次「当意即妙」
    res_recast = calculate_action(req.model_copy(update={'action': cast_skill()}))
    req = apply_action_result(req, res_recast)
    state = req.character_states[CHARACTER_ID]
    assert state.seize_the_moment is True
    assert state.seize_hits_left == 2

    # 切到钟离普攻触发「当意即妙」协同攻击
    req_zl = req.model_copy(update={
        'caster_index': 1,
        'active_index': 1,
        'action': SkillAction(character_key='zhongli', character_id=zhongli.character.id, key='normal_attack_1', level=10),
    })
    res_zl = calculate_action(req_zl)
    assert len(res_zl.followups) == 1
    assert res_zl.followups[0].skill.source.key == 'a1_tapestry'

    # A1 裁锦：不可被班尼特 6 命火附魔覆盖
    req_tailoring = req.model_copy(update={
        'caster_index': 0,
        'active_index': 0,
        'action': DEFINITION.action('normal_attack_1', 10),
        'character_states': {CHARACTER_ID: ChioriState(a1_window=True)},
    })
    res_na = calculate_action(req_tailoring)
    assert res_na.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.2)


def test_c4_and_c6_normal_attack_scaling():
    chiori_c6 = PartyMember(character=load_character('chiori', level=90, ascension=6), constellation=6)
    req = ActionRequest(
        party=[chiori_c6],
        caster_index=0,
        active_index=0,
        action=DEFINITION.action('normal_attack_1', 10),
        character_states={CHARACTER_ID: ChioriState(a1_window=True)},
    )
    stats = resolve_member_stats(req, 0)
    res = calculate_action(req)
    req_after = apply_action_result(req, res)
    state = req_after.character_states[CHARACTER_ID]
    assert state.c4_active is True
    assert state.c4_hits_left == 2
    assert len(res.followups) == 1
    assert res.followups[0].skill.source.key == 'kinu'

    # C6 普攻增加 235% 防御力基础伤害
    res_manual = calculate_damage(SimulationRequest(
        character=chiori_c6.character,
        skill=normal_attack_1(level=10),
        additive_base_damage=stats['defense'] * C6_NA_DEF_RATIO,
    ))
    assert res.damages[0].expected == pytest.approx(res_manual.expected, rel=1e-6)


def test_battle_simulation_and_c2_c6():
    # 验证 0 命、2 命、6 命完整按帧战斗
    for cons in (0, 2, 6):
        battle = simulate_battle(BattleRequest(
            party=[
                PartyMember(character=load_character('zhongli'), constellation=0),
                PartyMember(character=load_character('bennett'), constellation=5),
                PartyMember(character=load_character('chiori'), constellation=cons),
                PartyMember(character=load_character('navia'), constellation=0),
            ],
            rotations=[Rotation(steps=[
                ActionCommand(action='skill'),
                Swap(actor='bennett'),
                ActionCommand(action='burst'),
                ActionCommand(action='skill'),
                Swap(actor='chiori'),
                ActionCommand(action='skill'),
                ActionCommand(action='skill'),
                Swap(actor='navia'),
                ActionCommand(action='burst'),
                ActionCommand(action='skill'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                Swap(actor='chiori'),
                ActionCommand(action='burst'),
                ActionCommand(action='normal'),
                ActionCommand(action='normal'),
                Wait(frames=300),
            ])],
            damage_mode='expected',
            log_mode='full',
            seed=0,
        ))
        assert battle.completed, battle.error
        assert battle.damage_by_character[CHARACTER_ID] > 0
        # 6 命时释放 E 触发织锦，12 秒冷却缩减后，爆发与普攻后战技应已冷却完毕
        if cons == 6:
            assert battle.final_state['cooldowns'].get(f'{CHARACTER_ID}.skill', 0) <= battle.duration_frames


def test_battle_tapestry_forced_swap_ignores_swap_cooldown():
    """织锦（再按战技）在下一帧强制切到下一名队友，不受切人冷却限制（gcsim 直接执行切人）。"""
    from gi_simulator import ActionCommand, BattleRequest, PartyMember, Rotation, Swap, load_character, simulate_battle
    from gi_simulator.catalog.characters import BENNETT, CHIORI
    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('chiori'), constellation=0),
               PartyMember(character=load_character('bennett'), constellation=0)],
        equipment_states={'bennett': {'energy': 60}},
        rotations=[Rotation(steps=[
            Swap(actor='bennett'),
            Swap(actor='chiori'),
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
            Swap(actor='bennett'),
            ActionCommand(action='burst'),
        ])],
        damage_mode='expected', log_mode='full', seed=0,
    ))
    assert battle.completed
    recast = next(log.frame for log in battle.logs if log.kind == 'action_start' and log.actor == CHIORI.character_id
                  and log.details.get('action') == 'skill_recast')
    burst = next(log.frame for log in battle.logs if log.kind == 'action_start' and log.actor == BENNETT.character_id
                 and log.details.get('action') == 'burst')
    assert not any(log.kind == 'swap_wait' and log.frame >= recast for log in battle.logs)
    assert burst - recast == 1 + 12
