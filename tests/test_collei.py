"""柯莱：数据校验、单步规则、命座与按帧战斗验收测试。"""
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
    load_weapon,
    simulate_battle,
)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.collei import (
    CHARACTER_ID,
    DEFINITION,
    ColleiState,
    aimed_shot,
    burst_explosion,
    burst_leap,
    c6_mini_cuilein,
    cast_burst,
    cast_charged_attack,
    cast_skill,
    charged_attack,
    sprout,
)


def _collei(cons: int = 0, ascension: int = 6, weapon_key: str | None = None) -> PartyMember:
    weapon = load_weapon(weapon_key, level=90, refinement=1) if weapon_key else None
    return PartyMember(
        character=load_character('collei', level=90, ascension=ascension),
        constellation=cons,
        weapon=weapon,
    )


def _fischl() -> PartyMember:
    return PartyMember(character=load_character('fischl', level=90, ascension=6), constellation=6)


def test_registration_and_upstream_data():
    registration = character_registration('collei')
    resolve(registration.validate_data)(None)
    assert registration.energy_max == 60
    assert len(DEFINITION.components) == 14


def test_explicit_aimed_skill_burst_and_c1_c4():
    collei = _collei(cons=4)
    fischl = _fischl()

    # 1. 瞄准射击（物理 vs 满蓄力草）
    req = ActionRequest(party=[collei, fischl], caster_index=0, active_index=0, action=cast_charged_attack(hold=0))
    res_phys = calculate_action(req)
    res_dendro = calculate_action(req.model_copy(update={'action': cast_charged_attack(hold=1)}))
    assert res_phys.damages[0].expected < res_dendro.damages[0].expected
    assert aimed_shot().element.name == 'NONE'
    assert charged_attack().element.name == 'DENDRO'

    # 2. 战技两段伤害
    res_skill = calculate_action(req.model_copy(update={'action': cast_skill()}))
    assert len(res_skill.damages) == 2

    # 3. 一命后台充能：在场无加成，切后台立即 +20%，切回立即失去
    stats_on = resolve_member_stats(req, 0)
    stats_off = resolve_member_stats(req.model_copy(update={'active_index': 1}), 0)
    assert stats_off['energy_recharge'] - stats_on['energy_recharge'] == pytest.approx(0.2)

    # 4. 四命施放爆发：其他队友精通 +60，柯莱自身不获得
    em_fischl_before = resolve_member_stats(req, 1)['elemental_mastery']
    em_collei_before = resolve_member_stats(req, 0)['elemental_mastery']
    res_burst = calculate_action(req.model_copy(update={'action': cast_burst()}))
    req_after_burst = apply_action_result(req, res_burst)
    assert resolve_member_stats(req_after_burst, 1)['elemental_mastery'] - em_fischl_before == pytest.approx(60.0)
    assert resolve_member_stats(req_after_burst, 0)['elemental_mastery'] == pytest.approx(em_collei_before)

    # 5. 新叶与六命倍率/伤害类型
    assert sprout().multiplier == pytest.approx(0.4)
    assert sprout().damage_type == 'skill'
    assert c6_mini_cuilein().multiplier == pytest.approx(2.0)
    assert c6_mini_cuilein().damage_type is None
    assert burst_explosion().damage_type == 'burst'
    assert burst_leap().damage_type == 'burst'


def test_battle_skill_cancel_and_c6_no_skill_bonus():
    # 绝弦只加战技/爆发伤害，六命 damage_type=None 不吃绝弦加成
    res_c0 = simulate_battle(BattleRequest(
        party=[_collei(cons=0, weapon_key='thestringless'), _fischl()],
        damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(actor='collei', action='skill'),
            ActionCommand(actor='collei', action='dash'),  # 第 54 帧冲刺取消
            Swap(actor='fischl'),
            Wait(frames=120),
        ])],
    ))
    assert res_c0.completed
    # 两段战技都命中
    skill_logs_c0 = [l for l in res_c0.logs if l.kind == 'damage' and l.details.get('action') == 'skill']
    assert len(skill_logs_c0) == 2

    res_c6 = simulate_battle(BattleRequest(
        party=[_collei(cons=6, weapon_key='thestringless'), _fischl()],
        damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(actor='collei', action='skill'),
            Wait(frames=120),
        ])],
    ))
    c6_logs = [log for log in res_c6.logs if log.kind == 'damage' and log.details.get('action') == 'c6_mini_cuilein']
    assert len(c6_logs) == 1
    assert c6_logs[0].frame == 34 + 22
    buff_names = [u['name'] for u in c6_logs[0].details['buff_usages']]
    assert all('绝弦' not in name for name in buff_names)


def test_battle_sprout_c0_vs_c2_and_extensions():
    # 0 命无反应：不产生新叶
    res_c0_no_react = simulate_battle(BattleRequest(
        party=[_collei(cons=0)],
        damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(actor='collei', action='skill'),
            Wait(frames=360),
        ])],
    ))
    sprouts_c0 = [l for l in res_c0_no_react.logs if l.kind == 'damage' and l.details.get('action') == 'sprout']
    assert len(sprouts_c0) == 0

    # 2 命无反应：仍产生新叶（2 跳：第 157+86=243, 243+89=332 帧）
    res_c2_no_react = simulate_battle(BattleRequest(
        party=[_collei(cons=2)],
        damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(actor='collei', action='skill'),
            Wait(frames=400),
        ])],
    ))
    sprouts_c2 = [l for l in res_c2_no_react.logs if l.kind == 'damage' and l.details.get('action') == 'sprout']
    assert [l.frame for l in sprouts_c2] == [243, 332]

    # 2 命有反应（先挂雷后放 E 触发原激化）：延长 3 秒，变为 4 跳
    res_c2_react = simulate_battle(BattleRequest(
        party=[_fischl(), _collei(cons=2)],
        damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(actor='fischl', action='skill'),
            Swap(actor='collei'),
            ActionCommand(actor='collei', action='skill'),
            Wait(frames=450),
        ])],
    ))
    sprouts_c2_ext = [l for l in res_c2_react.logs if l.kind == 'damage' and l.details.get('action') == 'sprout']
    assert len(sprouts_c2_ext) == 4


def test_battle_burst_12_leaps_a4_and_two_bursts():
    # 单纯爆发无反应：12 跳，爆发与第 218 帧跳附着（180 帧冷却）
    res_base = simulate_battle(BattleRequest(
        party=[_collei(cons=0)],
        damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(actor='collei', action='burst'),
            Wait(frames=500),
        ])],
    ))
    leaps = [l for l in res_base.logs if l.kind == 'damage' and l.details.get('action') == 'leap']
    assert len(leaps) == 12
    assert leaps[0].frame == 68
    assert leaps[-1].frame == 398

    # 两次爆发：第二次仍能延长 3 次（每次 18 跳，共 36 跳）
    from gi_simulator import build_artifacts
    er_artifacts = build_artifacts({
        'mode': 'manual',
        'main_stats': {'sands': 'energy_recharge', 'goblet': 'dendro_damage_bonus', 'circlet': 'crit_rate'},
        'substats': {'energy_recharge': 150.0},
        'sets': {},
    })
    collei_er = PartyMember(
        character=load_character('collei', level=90, ascension=6),
        constellation=0,
        artifacts=er_artifacts,
    )
    res_two = simulate_battle(BattleRequest(
        party=[_fischl(), collei_er],
        character_states={CHARACTER_ID: ColleiState()},
        damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(actor='fischl', action='skill'),
            Swap(actor='collei'),
            ActionCommand(actor='collei', action='burst'),
            ActionCommand(actor='collei', action='skill'),
            Swap(actor='fischl'),
            ActionCommand(actor='fischl', action='normal'),
            ActionCommand(actor='fischl', action='normal'),
            ActionCommand(actor='fischl', action='normal'),
            Wait(frames=800),
            Swap(actor='collei'),
            ActionCommand(actor='collei', action='skill'),
            Swap(actor='fischl'),
            ActionCommand(actor='fischl', action='burst'),
            Swap(actor='collei'),
            ActionCommand(actor='collei', action='burst'),
            Swap(actor='fischl'),
            ActionCommand(actor='fischl', action='normal'),
            ActionCommand(actor='fischl', action='normal'),
            ActionCommand(actor='fischl', action='normal'),
            Wait(frames=600),
        ])],
    ))
    assert res_two.completed
    leaps_two = [l for l in res_two.logs if l.kind == 'damage' and l.details.get('action') == 'leap']
    assert len(leaps_two) == 36
    state = res_two.final_state['characters'][str(CHARACTER_ID)]
    assert state['burst_extend_count'] == 3


def test_battle_normal_to_aim_cancels_on_release_and_reports_state():
    """弓的普攻接瞄准从箭离弦帧起衔接（gcsim InitNormalCancelSlice），接普攻走完整段动画；战斗状态会写回结果。"""
    def starts(follow):
        steps = [ActionCommand(action='normal'), ActionCommand(action=follow), Wait(frames=60)]
        result = simulate_battle(BattleRequest(party=[_collei()], rotations=[Rotation(steps=steps)], log_mode='full'))
        assert result.final_state['characters'][str(CHARACTER_ID)]['battle_managed']
        return [log.frame for log in result.logs if log.kind == 'action_start'][:2]

    assert starts('charged_attack') == [0, 16]
    assert starts('normal') == [0, 24]
