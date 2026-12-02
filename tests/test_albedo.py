"""阿贝多：单步显式规则、固定夹具校验与按帧战斗机制验收测试。"""
import pathlib
import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, PartyMember, PickUpCrystallize, Rotation, Swap, Wait,
    apply_action_result, calculate_action, load_character, make_followup_request, simulate_battle,
)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.events import ShieldEndEvent, ShieldEvent
from gi_simulator.skills.albedo import (
    CHARACTER_ID, DEFINITION, AlbedoState, burst, charged_attack, expire, fatal_blossom,
    normal_attack, plunge_attack, skill, transient_blossom,
)

FIXTURES = pathlib.Path(__file__).parent / 'fixtures' / 'albedo'


def _member(constellation=0, ascension=6, level=None):
    lvl = level if level is not None else {6: 90, 4: 70, 1: 40, 0: 20}[ascension]
    return PartyMember(character=load_character('albedo', level=lvl, ascension=ascension), constellation=constellation)


def _request(action, *, constellation=0, ascension=6, state=None, party=None, caster_index=0, active_index=0,
             moondrift=False, combat_events=None):
    return ActionRequest(
        party=party or [_member(constellation=constellation, ascension=ascension)],
        caster_index=caster_index, active_index=active_index, action=action,
        character_states={CHARACTER_ID: state} if state is not None else {},
        moondrift=moondrift,
        combat_events=combat_events or [],
    )


def test_registration_and_upstream_data():
    reg = character_registration('albedo')
    assert reg.key == 'albedo'
    assert reg.energy_max == 40
    assert reg.constellation_id == 3801
    validate = resolve(reg.validate_data)
    validate(None)
    validate(FIXTURES)


def test_action_builders_and_talent_upgrades():
    assert len(normal_attack(1, 10)) == 1
    assert len(normal_attack(5, 10)) == 1
    assert len(charged_attack(10)) == 2
    assert all(s.damage_type == 'charged' for s in charged_attack(10))
    assert plunge_attack('high', 10).damage_type == 'plunge'
    assert transient_blossom(10).scaling_stat.value == 'defense'
    assert fatal_blossom(10).damage_type == 'burst'
    with pytest.raises(ValueError):
        normal_attack(6, 10)
    with pytest.raises(ValueError):
        plunge_attack('mid', 10)
    assert DEFINITION.talent_level('combat2', 10, 3, 'base') == 13
    assert DEFINITION.talent_level('combat3', 10, 5, 'base') == 13


def test_skill_isotoma_transient_blossom_c1_c2_and_exclusions():
    albedo = _member(constellation=2)
    # 1. 施放战技激活阳华；初始命中本身不触发刹那之花
    cast = calculate_action(_request(skill(10), party=[albedo]))
    assert cast.character_states[CHARACTER_ID].isotoma_active is True
    assert cast.character_states[CHARACTER_ID].blossom_ready is True
    assert cast.followups == []
    assert cast.energy_events == []

    # 2. 普攻命中触发刹那之花（1 命回 1.2 能、2 命叠 1 层生灭计数、进入 2 秒间隔）
    req_na = apply_action_result(_request(skill(10), party=[albedo]), cast).model_copy(
        update={'action': DEFINITION.action('normal_attack_1', 10)})
    na = calculate_action(req_na)
    assert len(na.followups) == 1
    assert na.followups[0].skill.source.key == 'transient_blossom'
    assert na.character_states[CHARACTER_ID].blossom_ready is False
    assert na.character_states[CHARACTER_ID].c2_stacks == 1
    assert len(na.energy_events) == 1 and na.energy_events[0].amount == pytest.approx(1.2)

    # 3. 间隔中再次普攻不触发刹那之花
    req_na2 = apply_action_result(req_na, na).model_copy(
        update={'action': DEFINITION.action('normal_attack_2', 10)})
    na2 = calculate_action(req_na2)
    assert na2.followups == []
    assert na2.character_states[CHARACTER_ID].c2_stacks == 1

    # 4. 间隔到期后，爆发伤害不触发刹那之花（按天赋描述）
    req_burst = expire(req_na2, 'blossom_icd')
    assert req_burst.character_states[CHARACTER_ID].blossom_ready is True
    req_burst = req_burst.model_copy(update={'action': burst(10)})
    q_res = calculate_action(req_burst)
    assert [f.skill.source.key for f in q_res.followups] == ['fatal_blossom'] * 7
    assert q_res.character_states[CHARACTER_ID].blossom_ready is True
    assert q_res.character_states[CHARACTER_ID].c2_stacks == 0
    assert q_res.character_states[CHARACTER_ID].c2_burst_stacks == 1

    # 5. 突破四：全队元素精通 +125，持续 10 秒
    a4 = [e for e in q_res.applied_effects if e.effect_id == 'albedo.a4']
    assert len(a4) == 1 and a4[0].duration == 10 and a4[0].buff.elemental_mastery == 125


def test_a1_and_c2_damage_modifiers_explicit():
    albedo = _member(constellation=2)
    # 突破一：敌人生命值低于 50% 时刹那之花增伤 +25%
    base_b = calculate_action(_request(
        DEFINITION.action('transient_blossom', 10), party=[albedo],
        state=AlbedoState(isotoma_active=True, a1_enemy_below_half=False),
    ))
    low_hp_b = calculate_action(_request(
        DEFINITION.action('transient_blossom', 10), party=[albedo],
        state=AlbedoState(isotoma_active=True, a1_enemy_below_half=True),
    ))
    assert pytest.approx(low_hp_b.damages[0].breakdown.damage_bonus_multiplier
                         - base_b.damages[0].breakdown.damage_bonus_multiplier) == 0.25

    # 二命：4 层生灭计数使爆发初始与生灭之花均附加 120% 防御力基础伤害
    req_q0 = _request(burst(10), party=[albedo], state=AlbedoState(isotoma_active=True, c2_stacks=0))
    req_q4 = _request(burst(10), party=[albedo], state=AlbedoState(isotoma_active=True, c2_stacks=4))
    res_q0 = calculate_action(req_q0)
    res_q4 = calculate_action(req_q4)
    defense = resolve_member_stats(req_q4, 0)['defense']
    def _base(dmg):
        b = dmg.breakdown
        return dmg.non_critical / (b.damage_bonus_multiplier * b.defense_multiplier * b.resistance_multiplier)
    assert pytest.approx(_base(res_q4.damages[0]) - _base(res_q0.damages[0])) == defense * 1.2

    fb0 = calculate_action(make_followup_request(apply_action_result(req_q0, res_q0), res_q0.followups[0]))
    fb4 = calculate_action(make_followup_request(apply_action_result(req_q4, res_q4), res_q4.followups[0]))
    assert pytest.approx(_base(fb4.damages[0]) - _base(fb0.damages[0])) == defense * 1.2


def test_c4_and_c6_explicit_with_shield_and_moondrift():
    albedo = _member(constellation=6)
    state = AlbedoState(isotoma_active=True)
    # 四命：下落攻击 +30%（普通攻击不受影响）
    plunge_on = calculate_action(_request(DEFINITION.action('high_plunge', 10), party=[albedo], state=state))
    plunge_off = calculate_action(_request(DEFINITION.action('high_plunge', 10), party=[albedo],
                                           state=AlbedoState(isotoma_active=False)))
    assert pytest.approx(plunge_on.damages[0].breakdown.damage_bonus_multiplier
                         - plunge_off.damages[0].breakdown.damage_bonus_multiplier) == 0.30

    # 六命：结晶护盾或月笼存在时 +17% 全伤
    na_no_shield = calculate_action(_request(DEFINITION.action('normal_attack_1', 10), party=[albedo], state=state))
    na_shield = calculate_action(_request(
        DEFINITION.action('normal_attack_1', 10), party=[albedo],
        state=AlbedoState(isotoma_active=True, c6_crystallize_shield=True),
    ))
    na_moondrift = calculate_action(_request(
        DEFINITION.action('normal_attack_1', 10), party=[albedo], state=state, moondrift=True,
    ))
    assert pytest.approx(na_shield.damages[0].breakdown.damage_bonus_multiplier
                         - na_no_shield.damages[0].breakdown.damage_bonus_multiplier) == 0.17
    assert pytest.approx(na_moondrift.damages[0].breakdown.damage_bonus_multiplier
                         - na_no_shield.damages[0].breakdown.damage_bonus_multiplier) == 0.17

    # 显式事件触发 / 清除结晶护盾
    ev_add = calculate_action(_request(
        DEFINITION.action('normal_attack_1', 10), party=[albedo], state=state,
        combat_events=[ShieldEvent(source_id=CHARACTER_ID, shield_type='crystallize', element='pyro',
                                   absorption=1500, duration=15)],
    ))
    assert ev_add.character_states[CHARACTER_ID].c6_crystallize_shield is True
    ev_end = calculate_action(_request(
        DEFINITION.action('normal_attack_1', 10), party=[albedo], state=ev_add.character_states[CHARACTER_ID],
        combat_events=[ShieldEndEvent(source_id=CHARACTER_ID, key='crystallize', reason='expired')],
    ))
    assert ev_end.character_states[CHARACTER_ID].c6_crystallize_shield is False


def test_state_json_roundtrip():
    state = AlbedoState(isotoma_active=True, skill_level=13, blossom_ready=False,
                        a1_enemy_below_half=True, c2_stacks=3, c2_burst_stacks=2, c6_crystallize_shield=True)
    rebuilt = AlbedoState.model_validate_json(state.model_dump_json())
    assert rebuilt == state


def test_battle_snapshot_blossom_icd_reset_burst_and_c6():
    # 验证：战技第 0 帧锁面板与第 25 帧激活/重置刹那间隔、刹那之花 1 帧延迟与 2 秒间隔、一命回能、二命叠层消耗、
    # 爆发第 75 帧突破四 +125 精通与第 145 帧起生灭之花、六命拾取结晶晶片 +17% 伤害。
    out = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('bennett'), constellation=5),
            PartyMember(character=load_character('albedo'), constellation=6),
        ],
        equipment_states={'bennett': {'energy': 60}, 'albedo': {'energy': 35}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='albedo'),
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            Wait(frames=60),
            PickUpCrystallize(element='any'),
            Wait(frames=80),
            ActionCommand(action='normal'),
            Wait(frames=20),
            ActionCommand(action='burst'),
            Wait(frames=220),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert out.completed, out.error
    blossoms = [e for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'transient_blossom']
    assert len(blossoms) == 2
    assert blossoms[1].frame - blossoms[0].frame >= 120
    # 一命：两次刹那之花各触发一次 1.2 能量恢复（首朵从 35 升至 36.2）
    c1_logs = [e for e in out.logs if e.kind == 'energy' and e.details.get('reason') == '伊甸之花']
    assert len(c1_logs) == 2
    assert c1_logs[0].details['after'] - c1_logs[0].details['before'] == pytest.approx(1.2)
    # 爆发初始在第 75 帧、生灭之花首朵在爆发后第 145 帧且至少命中首朵
    q_hit = next(e for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'burst')
    fb_hits = [e for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'fatal_blossom']
    assert len(fb_hits) >= 1
    assert fb_hits[0].frame - q_hit.frame == 70
    # 突破四在第 75 帧（与爆发命中同帧）为全队施加 10 秒 +125 精通
    a4_logs = [e for e in out.logs if e.kind == 'buff' and e.details.get('effect') == 'albedo.a4'
               and e.details.get('operation') == 'refresh']
    assert len(a4_logs) == 2 and all(e.frame == q_hit.frame for e in a4_logs)
    # 六命：拾取结晶晶片后周期施加 1 秒 +17% 伤害加成
    c6_logs = [e for e in out.logs if e.kind == 'buff' and e.details.get('effect') == 'albedo.c6'
               and e.details.get('operation') == 'refresh']
    assert len(c6_logs) >= 1


def test_battle_plunge_collision_param():
    base = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('albedo'), constellation=4)],
        rotations=[Rotation(steps=[ActionCommand(action='high_plunge')])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    col = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('albedo'), constellation=4)],
        rotations=[Rotation(steps=[ActionCommand(action='high_plunge[collision=1]')])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    assert base.completed and col.completed
    base_hits = [e for e in base.logs if e.kind == 'damage']
    col_hits = [e for e in col.logs if e.kind == 'damage']
    assert len(base_hits) == 1 and base_hits[0].frame == 39
    assert len(col_hits) == 2 and [e.frame for e in col_hits] == [31, 39]
