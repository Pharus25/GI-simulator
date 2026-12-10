"""云堇（yunjin）的数据校验、显式动作、命座天赋与按帧战斗测试。"""
import copy
import json

import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    SimulationRequest,
    Swap,
    Wait,
    apply_action_result,
    artifacts_from_stats,
    calculate_action,
    calculate_damage,
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.data.paths import genshindb_directory
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import ReactionEvent, ShieldEvent
from gi_simulator.models.reactions import Reaction
from gi_simulator.skills.bennett.actions import cast_normal_attack as bennett_na_cast
from gi_simulator.skills.yunjin import (
    YunjinState,
    burst,
    cast_burst,
    cast_skill,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    plunge_collision,
    skill_charge_1,
    skill_charge_2,
    skill_press,
)
from gi_simulator.skills.yunjin.definition import (
    CHARACTER_ID,
    DEFINITION,
    SKILL_SHIELD_KEY,
)
from gi_simulator.skills.yunjin.mechanics import build_effects, expire_yunjin, on_event
from gi_simulator.skills.yunjin.validation import validate_data


def _yunjin(cons: int = 0, ascension: int = 6, weapon: str | None = None, sets: dict | None = None) -> PartyMember:
    return PartyMember(
        character=load_character('yunjin', level=90, ascension=ascension),
        constellation=cons,
        weapon=load_weapon(weapon) if weapon else None,
        artifacts=artifacts_from_stats(
            main_stats=dict(sands='defense_percent', goblet='defense_percent', circlet='defense_percent'),
            substats={'defense_percent': 30.0, 'energy_recharge': 30.0},
            sets=sets or {},
        ),
    )


def _teammate(key: str, *, cons: int = 0) -> PartyMember:
    weapon = 'skywardblade' if key in ('bennett', 'xingqiu') else None
    return PartyMember(
        character=load_character(key, level=90, ascension=6),
        constellation=cons,
        weapon=load_weapon(weapon) if weapon else None,
        artifacts=artifacts_from_stats(
            main_stats=dict(sands='attack_percent', goblet='attack_percent', circlet='crit_rate'),
            substats={'crit_rate': 100.0},
        ),
    )


def test_registration_and_upstream_data():
    registration = character_registration('yunjin')
    resolve(registration.validate_data)(None)
    validate_data(genshindb_directory())


def test_data_validation_detects_changed_names(tmp_path):
    src = genshindb_directory()
    for rel in (
        'ChineseSimplified/talents/yunjin.json',
        'ChineseSimplified/constellations/yunjin.json',
        'stats/talents.json',
    ):
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text((src / rel).read_text(encoding='utf-8'), encoding='utf-8')

    talents_path = tmp_path / 'ChineseSimplified/talents/yunjin.json'
    data = json.loads(talents_path.read_text(encoding='utf-8'))
    data['combat2']['name'] = '已改名'
    talents_path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')

    with pytest.raises(ValueError):
        validate_data(tmp_path)


def test_single_component_multipliers_and_talent_upgrades():
    # 独立查表校验：点按/一段/二段蓄力为防御力倍率岩伤，爆发为攻击力倍率岩伤，普攻为物理
    s_press = skill_press(level=10)
    assert s_press.element.name == 'GEO'
    assert s_press.scaling_stat == 'defense'
    assert s_press.damage_type == 'skill'
    assert s_press.multiplier == pytest.approx(DEFINITION.parameter('combat2', 'param3', 10))

    s_c1 = skill_charge_1(level=10)
    s_c2 = skill_charge_2(level=10)
    assert s_c1.multiplier == pytest.approx(DEFINITION.parameter('combat2', 'param4', 10))
    assert s_c2.multiplier == pytest.approx(DEFINITION.parameter('combat2', 'param5', 10))

    q = burst(level=10)
    assert q.element.name == 'GEO'
    assert q.scaling_stat == 'attack'
    assert q.damage_type == 'burst'
    assert q.multiplier == pytest.approx(DEFINITION.parameter('combat3', 'param1', 10))

    assert normal_attack_1(level=10).element.name == 'NONE'
    assert charged_attack(level=10).damage_type == 'charged'
    assert plunge_collision(level=10).damage_type == 'plunge'
    assert low_plunge(level=10).damage_type == 'plunge'
    assert high_plunge(level=10).damage_type == 'plunge'

    # 命座加级：C3 爆发+3，C5 战技+3
    assert DEFINITION.talent_level('combat3', 10, 2, 'base') == 10
    assert DEFINITION.talent_level('combat3', 10, 3, 'base') == 13
    assert DEFINITION.talent_level('combat2', 10, 4, 'base') == 10
    assert DEFINITION.talent_level('combat2', 10, 5, 'base') == 13


def test_skill_tiers_shield_and_param_validation():
    yj = _yunjin(cons=0)
    req = ActionRequest(party=[yj], caster_index=0, active_index=0, action=cast_skill(hold=0))
    stats = resolve_member_stats(req, 0)
    expected_abs = DEFINITION.parameter('combat2', 'param1', 10) * stats['hp'] + DEFINITION.parameter('combat2', 'param2', 10)

    # 点按：生成 13/60s 护盾，打出点按倍率
    eff0 = build_effects(req.model_copy(deep=True))
    shield0 = [e for e in eff0.emitted_events if isinstance(e, ShieldEvent)]
    assert len(shield0) == 1
    assert shield0[0].key == SKILL_SHIELD_KEY
    assert shield0[0].element == 'geo'
    assert shield0[0].absorption == pytest.approx(expected_abs)
    assert shield0[0].duration == pytest.approx(13.0 / 60.0)
    assert shield0[0].protects == 'target' and shield0[0].target_id == CHARACTER_ID

    res0 = calculate_action(req)
    assert res0.damages[0].expected == pytest.approx(
        calculate_damage(SimulationRequest(character=yj.character, weapon=yj.weapon, artifacts=yj.artifacts, skill=skill_press(level=10))).expected
    )

    # 一段蓄力：50/60s 护盾
    req1 = req.model_copy(update={'action': cast_skill(hold=1)})
    eff1 = build_effects(req1.model_copy(deep=True))
    assert eff1.emitted_events[0].duration == pytest.approx(50.0 / 60.0)
    assert calculate_action(req1).damages[0].expected == pytest.approx(
        calculate_damage(SimulationRequest(character=yj.character, weapon=yj.weapon, artifacts=yj.artifacts, skill=skill_charge_1(level=10))).expected
    )

    # 二段蓄力：93/60s 护盾
    req2 = req.model_copy(update={'action': cast_skill(hold=2)})
    eff2 = build_effects(req2.model_copy(deep=True))
    assert eff2.emitted_events[0].duration == pytest.approx(93.0 / 60.0)
    res2 = calculate_action(req2)
    assert res2.damages[0].expected == pytest.approx(
        calculate_damage(SimulationRequest(character=yj.character, weapon=yj.weapon, artifacts=yj.artifacts, skill=skill_charge_2(level=10))).expected
    )

    # 完美反击：13/60s 护盾 + 二段蓄力伤害
    req_p = req.model_copy(update={'action': cast_skill(hold=0, perfect=1)})
    eff_p = build_effects(req_p.model_copy(deep=True))
    assert eff_p.emitted_events[0].duration == pytest.approx(13.0 / 60.0)
    assert calculate_action(req_p).damages[0].expected == pytest.approx(res2.damages[0].expected)

    # 非法参数校验
    with pytest.raises(ValueError, match='hold'):
        cast_skill(hold=3)
    with pytest.raises(ValueError, match='perfect'):
        cast_skill(perfect=2)
    with pytest.raises(ValueError, match='does not accept'):
        build_effects(req.model_copy(update={'action': cast_skill().model_copy(update={'params': {'foo': 1}})}))


def test_burst_flag_a4_elements():
    # 3 种元素类型（岩 + 火 + 雷）-> A4 +7.5% 防御力
    yj = _yunjin(cons=0, ascension=6)
    bennett = _teammate('bennett')
    fischl = _teammate('fischl')
    party = [yj, bennett, fischl]

    req = ActionRequest(party=party, caster_index=0, active_index=0, action=cast_burst())
    snapshot = copy.deepcopy(req)
    burst_res = calculate_action(req)
    assert req == snapshot

    next_req = apply_action_result(req, burst_res)
    state = next_req.character_states[CHARACTER_ID]
    assert isinstance(state, YunjinState)
    assert state.flag_active is True
    assert state.flag_stacks == {yj.character.id: 30, bennett.character.id: 30, fischl.character.id: 30}

    yj_def = resolve_member_stats(next_req, 0)['defense']
    expected_ratio = DEFINITION.parameter('combat3', 'param2', 10) + 0.075
    expected_add = expected_ratio * yj_def

    base_bennett_na = calculate_action(
        ActionRequest(party=party, caster_index=1, active_index=1, action=bennett_na_cast(1))
    ).damages[0].expected

    na_req = next_req.model_copy(update={'caster_index': 1, 'active_index': 1, 'action': bennett_na_cast(1)})
    buffed_res = calculate_action(na_req)
    assert buffed_res.damages[0].expected > base_bennett_na
    usages = [u for u in buffed_res.damages[0].buff_usages if '飞云旗阵' in u.name]
    assert len(usages) == 1
    assert usages[0].values['additive_base_damage'] == pytest.approx(expected_add)

    after_na = apply_action_result(na_req, buffed_res)
    assert after_na.character_states[CHARACTER_ID].flag_stacks[bennett.character.id] == 29
    assert after_na.character_states[CHARACTER_ID].flag_stacks[fischl.character.id] == 30

    expired = expire_yunjin(after_na, 'flag')
    assert expired.character_states[CHARACTER_ID].flag_active is False
    assert expired.character_states[CHARACTER_ID].flag_stacks == {}


def test_c2_c4_and_a4_four_elements():
    # 4 种元素类型（岩 + 火 + 雷 + 水）-> A4 +11.5% 防御力
    yj = _yunjin(cons=4, ascension=6)
    party = [yj, _teammate('bennett'), _teammate('fischl'), _teammate('xingqiu')]
    req = ActionRequest(party=party, caster_index=0, active_index=0, action=cast_burst())
    burst_res = calculate_action(req)
    c2_effects = [e for e in burst_res.applied_effects if e.effect_id == 'yunjin.c2']
    assert len(c2_effects) == 4
    assert c2_effects[0].buff.damage_bonus == pytest.approx(0.15)

    # C4：云堇触发结晶反应后防御力提升 20%
    next_req = apply_action_result(req, burst_res)
    effects = ActionEffects()
    on_event(
        next_req,
        ReactionEvent(source_id=CHARACTER_ID, reaction=Reaction.CRYSTALLIZE, elements=['geo', 'pyro']),
        effects,
    )
    c4_effects = [e for e in effects.applied_effects if e.effect_id == 'yunjin.c4']
    assert len(c4_effects) == 1
    assert c4_effects[0].buff.defense_percent == pytest.approx(0.20)


def test_battle_c1_cooldown_and_c6_attack_speed():
    # C1 冷却缩短 18%：540 -> 443 帧（第 11 帧起算，62 帧动作完成后需再等 392 帧至 454 帧就绪）
    yj_c0 = _yunjin(cons=0)
    yj_c1 = _yunjin(cons=1)
    # skill duration 62, cd starts at 11 -> ready at 11 + 443 = 454 -> wait 392 frames after skill ends
    req_ok = BattleRequest(
        party=[yj_c1],
        rotations=[Rotation(steps=[ActionCommand(actor='yunjin', action='skill'), Wait(frames=392), ActionCommand(actor='yunjin', action='skill')])],
    )
    res_ok = simulate_battle(req_ok)
    assert res_ok.error is None

    req_early = BattleRequest(
        party=[yj_c1],
        rotations=[Rotation(steps=[ActionCommand(actor='yunjin', action='skill'), Wait(frames=391), ActionCommand(actor='yunjin', action='skill')])],
    )
    res_early = simulate_battle(req_early)
    assert res_early.error is not None and 'cooldown' in res_early.error

    res_c0 = simulate_battle(req_ok.model_copy(update={'party': [yj_c0]}))
    assert res_c0.error is not None and 'cooldown' in res_c0.error

    # C6：飞云旗阵期间队友普攻攻速 +12%，缩短总帧数
    bennett = _teammate('bennett')
    steps = [
        ActionCommand(actor='yunjin', action='burst'),
        Swap(actor='bennett'),
        *[ActionCommand(actor='bennett', action='normal') for _ in range(5)],
    ]
    res_no_c6 = simulate_battle(BattleRequest(party=[_yunjin(cons=5), bennett], rotations=[Rotation(steps=steps)]))
    res_c6 = simulate_battle(BattleRequest(party=[_yunjin(cons=6), bennett], rotations=[Rotation(steps=steps)]))
    assert res_no_c6.error is None and res_c6.error is None
    assert res_c6.duration_frames < res_no_c6.duration_frames
