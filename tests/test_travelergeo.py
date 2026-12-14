"""旅行者（岩）完整机制与按帧战斗测试。"""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.battle.config import compile_battle
from gi_simulator.engine.stats import resolve_stats
from gi_simulator.models.actions import EquipmentState, Talents
from gi_simulator.models.battle_config import RunConfig, SequenceConfig, TeamConfig
from gi_simulator.skills.traveler import AETHER_CHARGED_RATIO
from gi_simulator.skills.traveler_geo.actions import cast_burst, cast_skill
from gi_simulator.skills.traveler_geo.definition import DEFINITION
from gi_simulator.skills.traveler_geo.models import TravelerGeoInputs, TravelerGeoState
from gi_simulator.skills.traveler_geo.validation import validate_data


def _traveler(*, level=90, ascension=6, constellation=0, variant=None, talents=None):
    return PartyMember(
        character=load_character('travelergeo', level=level, ascension=ascension),
        constellation=constellation,
        variant=variant,
        talents=talents or Talents(normal=10, skill=10, burst=10),
    )


def _hutao():
    return PartyMember(character=load_character('hutao'), constellation=0)


def _damage_logs(result, *, actor=None, action=None):
    return [
        log for log in result.logs
        if log.kind == 'damage'
        and (actor is None or log.actor == actor)
        and (action is None or log.details.get('action') == action or log.details.get('source_key') == action)
    ]


def _expected_geo_damage(member, multiplier_pct: float, enemy_res: float = 0.1):
    stats = resolve_stats(member.character, {})
    atk = stats['attack']
    geo_bonus = stats.get('geo_damage_bonus', 0.0)
    cr = min(1.0, max(0.0, stats['crit_rate']))
    cd = stats['crit_damage']
    lvl_char = member.character.level
    lvl_enemy = 110
    def_mult = (lvl_char + 100) / ((lvl_char + 100) + (lvl_enemy + 100))
    res_mult = 1.0 - enemy_res
    return atk * (multiplier_pct / 100.0) * (1.0 + geo_bonus) * (1.0 + cr * cd) * def_mult * res_mult


def test_validation_and_parameters():
    validate_data(None)
    assert DEFINITION.named_parameter('skill_cooldown', 10) == 8.0
    assert DEFINITION.named_parameter('meteorite_duration', 10) == 30.0
    assert DEFINITION.named_parameter('wall_duration', 10) == 15.0
    assert DEFINITION.named_parameter('burst_cooldown', 10) == 15.0
    assert DEFINITION.named_parameter('burst_energy', 10) == 60.0
    # C3 提升爆发（combat3），C5 提升战技（combat2）
    assert DEFINITION.talent_level('combat3', 10, 3, 'base') == 13
    assert DEFINITION.talent_level('combat2', 10, 3, 'base') == 10
    assert DEFINITION.talent_level('combat2', 10, 5, 'base') == 13


def test_variant_charged_attack_and_a4_explicit():
    lumine = _traveler(level=70, ascension=4)
    aether = _traveler(level=70, ascension=4, variant='aether')
    no_a4 = _traveler(level=60, ascension=3)

    req_l = ActionRequest(party=[lumine], action=DEFINITION.action('charged_attack', 10))
    req_a = ActionRequest(party=[aether], action=DEFINITION.action('charged_attack', 10))
    res_l = calculate_action(req_l)
    res_a = calculate_action(req_a)
    assert len(res_l.damages) == 2 and len(res_a.damages) == 2
    assert res_l.damages[0].expected == pytest.approx(res_a.damages[0].expected)
    assert res_a.damages[1].expected == pytest.approx(res_l.damages[1].expected * AETHER_CHARGED_RATIO)

    # 突破四：N5 附带 60% 攻击力岩元素普攻伤害；未到突破四不附带
    n5_a4 = calculate_action(ActionRequest(party=[lumine], action=DEFINITION.action('normal_attack_5', 10)))
    n5_no = calculate_action(ActionRequest(party=[no_a4], action=DEFINITION.action('normal_attack_5', 10)))
    assert len(n5_a4.damages) == 2
    assert n5_a4.damages[1].expected == pytest.approx(_expected_geo_damage(lumine, 60.0))
    assert len(n5_no.damages) == 1


def test_skill_meteorite_limit_and_c2_explicit():
    c0 = _traveler(constellation=0)
    c2 = _traveler(constellation=2)
    req = ActionRequest(party=[c2], action=cast_skill())
    snapshot = req.model_copy(deep=True)

    # 连续施放 3 次战技，不触发二命爆炸，荒星达到上限 3
    for expected_count in (1, 2, 3):
        res = calculate_action(req)
        assert len(res.followups) == 0
        req = apply_action_result(req, res)
        assert req.character_states[c2.character.id].meteorites_active == expected_count

    # 输入请求未被修改
    assert snapshot.character_states == {}

    # 第 4 次施放顶掉最早荒星：C2 触发一次等同战技伤害的爆炸；C0 不触发
    res_4 = calculate_action(req)
    assert len(res_4.followups) == 1
    assert res_4.followups[0].skill.source.key == 'c2_explosion'
    followup_dmg = calculate_action(ActionRequest(party=[c2], action=DEFINITION.action('c2_explosion', 10)))
    assert followup_dmg.damages[0].expected == pytest.approx(res_4.damages[0].expected)

    req_c0 = ActionRequest(party=[c0], action=cast_skill(),
                           character_states={c0.character.id: TravelerGeoState(meteorites_active=3)})
    res_c0 = calculate_action(req_c0)
    assert len(res_c0.followups) == 0


def test_burst_c1_c4_explicit():
    c1 = _traveler(constellation=1)
    c4 = _traveler(constellation=4)
    hutao = _hutao()

    # C1 未放爆发时不加暴击；放爆发后给场上角色加 10% 暴击率
    req_before = ActionRequest(party=[c1, hutao], caster_index=0, active_index=1, action=cast_burst())
    res_burst = calculate_action(req_before)
    assert len(res_burst.damages) == 4
    expected_wave = _expected_geo_damage(c1, DEFINITION.parameter('combat3', 'param1', 10) * 100)
    assert res_burst.damages[0].expected == pytest.approx(expected_wave)

    req_after = apply_action_result(req_before, res_burst)
    probe_skill = Skill(name='probe', multiplier=100, element='pyro', damage_type='normal')
    probe_hutao = calculate_action(req_after.model_copy(update={'caster_index': 1, 'action': probe_skill}))
    probe_base = calculate_action(ActionRequest(party=[c1, hutao], caster_index=1, active_index=1, action=probe_skill))
    assert probe_hutao.damages[0].expected > probe_base.damages[0].expected

    # 后台角色（travelergeo）不获得 C1 暴击率
    probe_bg = calculate_action(req_after.model_copy(update={'caster_index': 0, 'action': DEFINITION.action('normal_attack_1', 10)}))
    probe_bg_base = calculate_action(ActionRequest(party=[c1, hutao], caster_index=0, active_index=1,
                                                   action=DEFINITION.action('normal_attack_1', 10)))
    assert probe_bg.damages[0].expected == pytest.approx(probe_bg_base.damages[0].expected)

    # C4 最多计 5 个敌人（25 能量），C1 不回能
    assert len(res_burst.energy_events) == 0
    req_c4 = ActionRequest(
        party=[c4],
        action=cast_burst(),
        character_inputs={c4.character.id: TravelerGeoInputs(burst_enemies_hit=5)},
    )
    res_c4 = calculate_action(req_c4)
    assert len(res_c4.energy_events) == 1
    assert res_c4.energy_events[0].amount == 25.0


def test_state_and_inputs_json_roundtrip():
    state = TravelerGeoState(meteorites_active=2, wall_active=True, c1_active=True)
    inputs = TravelerGeoInputs(no_meteorite=True, destroy_meteorite=True, burst_hits=3, burst_enemies_hit=4)
    assert TravelerGeoState.model_validate_json(state.model_dump_json()) == state
    assert TravelerGeoInputs.model_validate_json(inputs.model_dump_json()) == inputs


def test_battle_skill_tap_hold_a1_and_snapshot():
    lumine = _traveler(level=40, ascension=1, constellation=0)
    no_a1 = _traveler(level=20, ascension=0, constellation=0)

    # A1 减冷却 2 秒：6 秒（360 帧）可再次施放；第 383 帧（cooldown_start=23 + 360）就绪
    res_a1 = simulate_battle(BattleRequest(
        party=[lumine],
        rotations=[Rotation(steps=[
            ActionCommand(actor='travelergeo', action='skill'),
            Wait(frames=303),  # skill duration 80 + wait 303 = 383 >= 23 + 360
            ActionCommand(actor='travelergeo', action='skill_hold'),
        ])],
        seed=1,
        damage_mode='expected',
    ))
    assert res_a1.completed
    skill_hits = [e for e in _damage_logs(res_a1) if e.details.get('action') in ('skill', 'skill_hold')]
    assert len(skill_hits) == 2
    assert skill_hits[0].frame == 62
    assert skill_hits[1].frame == 412

    # 未突破一冷却 8 秒（480 帧）：502 帧（23 + 480 - 1）仍处于冷却中，503 帧就绪
    res_no_a1_early = simulate_battle(BattleRequest(
        party=[no_a1],
        rotations=[Rotation(steps=[
            ActionCommand(actor='travelergeo', action='skill'),
            Wait(frames=422),  # 80 + 422 = 502 < 503
            ActionCommand(actor='travelergeo', action='skill_hold'),
        ])],
        seed=1,
        damage_mode='expected',
    ))
    assert not res_no_a1_early.completed

    res_no_a1_ready = simulate_battle(BattleRequest(
        party=[no_a1],
        rotations=[Rotation(steps=[
            ActionCommand(actor='travelergeo', action='skill'),
            Wait(frames=423),  # 80 + 423 = 503 == 23 + 480
            ActionCommand(actor='travelergeo', action='skill_hold'),
        ])],
        seed=1,
        damage_mode='expected',
    ))
    assert res_no_a1_ready.completed
    hits_no_a1 = [e for e in _damage_logs(res_no_a1_ready) if e.details.get('action') in ('skill', 'skill_hold')]
    assert hits_no_a1[1].frame == 503 + 29

    # 快照在 24 帧：点按和短长按都在 24 帧锁面板
    base = simulate_battle(BattleRequest(
        party=[lumine],
        rotations=[Rotation(steps=[ActionCommand(actor='travelergeo', action='skill')])],
        seed=1,
        damage_mode='expected',
    ))
    assert base.total_damage == pytest.approx(_expected_geo_damage(lumine, DEFINITION.parameter('combat2', 'param1', 10) * 100))


def test_battle_a4_variant_frames():
    lumine = _traveler(level=70, ascension=4, variant='lumine')
    aether = _traveler(level=70, ascension=4, variant='aether')
    cmds = [ActionCommand(actor='travelergeo', action='normal') for _ in range(5)]

    res_l = simulate_battle(BattleRequest(party=[lumine], rotations=[Rotation(steps=cmds)], seed=1, damage_mode='expected'))
    res_a = simulate_battle(BattleRequest(party=[aether], rotations=[Rotation(steps=cmds)], seed=1, damage_mode='expected'))
    a4_l = _damage_logs(res_l, action='a4_collapse')
    a4_a = _damage_logs(res_a, action='a4_collapse')
    assert len(a4_l) == 1 and len(a4_a) == 1
    n5_l = _damage_logs(res_l, action='normal_attack_5')[0]
    n5_a = _damage_logs(res_a, action='normal_attack_5')[0]
    assert a4_l[0].frame - (n5_l.frame - 14) == 20
    assert a4_a[0].frame - (n5_a.frame - 25) == 18


def test_battle_c2_expiry_and_overwrite():
    c2 = _traveler(ascension=6, constellation=2)
    cmds = [
        ActionCommand(actor='travelergeo', action='skill_hold'),
        Wait(frames=400),
        ActionCommand(actor='travelergeo', action='skill_hold'),
        Wait(frames=400),
        ActionCommand(actor='travelergeo', action='skill_hold'),
        Wait(frames=400),
        ActionCommand(actor='travelergeo', action='skill_hold'),
        Wait(frames=2000),
    ]
    res = simulate_battle(BattleRequest(party=[c2], rotations=[Rotation(steps=cmds)], seed=1, damage_mode='expected'))
    assert res.completed
    explosions = _damage_logs(res, action='c2_explosion')
    assert len(explosions) == 4


def test_battle_burst_c1_c4_and_c6():
    c1 = _traveler(ascension=6, constellation=1)
    c4 = _traveler(ascension=6, constellation=4)
    c6 = _traveler(ascension=6, constellation=6)
    hutao = _hutao()

    # C4：4 次震荡波在 66, 81, 96, 111 帧命中，但同一敌人只回 1 次 5 点能量
    res_c4 = simulate_battle(BattleRequest(
        party=[c4],
        rotations=[Rotation(steps=[ActionCommand(actor='travelergeo', action='burst'), Wait(frames=150)])],
        equipment_states={c4.character.id: EquipmentState(energy=60.0)},
        seed=1,
        damage_mode='expected',
    ))
    assert res_c4.completed
    waves = _damage_logs(res_c4, action='burst')
    assert [w.frame for w in waves] == [66, 81, 96, 111]
    assert res_c4.final_state['equipment'][str(c4.character.id)]['energy'] == pytest.approx(5.0)

    # C1 边界：C1 在 35 帧生成岩嶂，95 帧起每秒检查一次（最多 15 次：最后一次在 935 帧，持续 2 秒到 1055 帧）
    # 1054 帧前普攻吃到 +10% 暴击率，1055 帧后普攻吃不到
    res_c1 = simulate_battle(BattleRequest(
        party=[c1, hutao],
        rotations=[Rotation(steps=[
            ActionCommand(actor='travelergeo', action='burst'),
            Swap(actor='hutao'),
            Wait(frames=900),
            ActionCommand(actor='hutao', action='normal'),
            Wait(frames=150),
            ActionCommand(actor='hutao', action='normal'),
        ])],
        equipment_states={c1.character.id: EquipmentState(energy=60.0)},
        seed=1,
        damage_mode='expected',
    ))
    assert res_c1.completed
    hutao_normals = _damage_logs(res_c1, actor=hutao.character.id)
    assert len(hutao_normals) == 2
    assert hutao_normals[0].frame < 1055
    assert hutao_normals[1].frame >= 1055
    assert hutao_normals[0].details['amount'] > hutao_normals[1].details['amount']

    # C6 延长时间：20 次检查（最后一次在 35 + 1200 = 1235 帧，持续到 1355 帧）
    res_c6 = simulate_battle(BattleRequest(
        party=[c6, hutao],
        rotations=[Rotation(steps=[
            ActionCommand(actor='travelergeo', action='burst'),
            Swap(actor='hutao'),
            Wait(frames=1180),
            ActionCommand(actor='hutao', action='normal'),
        ])],
        equipment_states={c6.character.id: EquipmentState(energy=60.0)},
        seed=1,
        damage_mode='expected',
    ))
    assert res_c6.completed
    hutao_c6 = _damage_logs(res_c6, actor=hutao.character.id)[0]
    assert 1235 < hutao_c6.frame < 1355
    assert hutao_c6.details['amount'] == pytest.approx(hutao_normals[0].details['amount'])


def test_battle_config_compile_with_params():
    team = {'party': [{'character': 'travelergeo', 'constellation': 6, 'variant': 'aether'}]}
    seq = {'rotations': [{'steps': [
        {'actor': 'travelergeo', 'actions': ['skill[no_meteorite=1]', 'burst[hits=2,construct_limit=4]']},
        {'wait_seconds': 1.0},
    ]}]}
    req = compile_battle(
        TeamConfig.model_validate(team),
        SequenceConfig.model_validate(seq),
        RunConfig.model_validate({'team': 't', 'sequence': 's', 'seed': 1, 'damage_mode': 'expected', 'ignore_burst_energy': True}),
    )
    res = simulate_battle(req)
    assert res.completed
    waves = _damage_logs(res, action='burst')
    assert len(waves) == 2
