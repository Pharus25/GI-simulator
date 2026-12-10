"""梦见月瑞希：上游校验、显式动作规则与按帧战斗机制验收测试。"""
import json
import pathlib

import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HealthState,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest
from gi_simulator.skills.yumemizukimizuki import (
    CHARACTER_ID,
    DEFINITION,
    YumemizukimizukiState,
    burst_damage,
    cast_burst,
    cast_charged_attack,
    cast_cloud,
    cast_normal_attack,
    cast_skill,
    cast_skill_cancel,
    cast_snack,
    charged_attack,
    cloud,
    expire,
    high_plunge,
    low_plunge,
    normal_attack,
    plunge_collision,
    skill_damage,
    snack,
)
from gi_simulator.skills.yumemizukimizuki import mechanics

ID = CHARACTER_ID
XIANGLING = 10000023
FIXTURES = pathlib.Path(__file__).parent / 'fixtures' / 'yumemizukimizuki'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['yumemizukimizuki']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(action, *, cons=0, ascension=6, level=90, state=None, active=0, health=None):
    r = ActionRequest(action=action, party=[
        PartyMember(character=load_character('yumemizukimizuki', level=level, ascension=ascension), constellation=cons),
        PartyMember(character=load_character('xiangling', level=90, ascension=6))],
        caster_index=0, active_index=active,
        character_states={ID: state} if state is not None else {})
    if health is not None:
        r.health_states = health
    return r


def step(r, action, *, active=0):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': active, 'hit': True})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def mastery(r):
    return resolve_member_stats(r, 0)['elemental_mastery']


def test_registration_and_upstream_data(tmp_path):
    reg = character_registration('yumemizukimizuki')
    assert reg.character_id == ID
    assert reg.energy_max == 60
    validate = resolve(reg.validate_data)
    validate(None)
    validate(FIXTURES)

    broken = tmp_path / 'broken'
    for rel in ('ChineseSimplified/talents/yumemizukimizuki.json',
                'ChineseSimplified/constellations/yumemizukimizuki.json', 'stats/talents.json'):
        (broken / rel).parent.mkdir(parents=True, exist_ok=True)
        (broken / rel).write_text((FIXTURES / rel).read_text(encoding='utf-8'), encoding='utf-8')
    path = broken / 'ChineseSimplified/constellations/yumemizukimizuki.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    data['c6']['description'] = '修改后的描述'
    path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    with pytest.raises(ValueError, match='c6 description changed'):
        validate(broken)


def test_action_builders_and_talent_upgrades():
    for n in (1, 2, 3):
        assert normal_attack(n, level=10).element == Element.ANEMO
        assert normal_attack(n, level=10).damage_type == 'normal'
    with pytest.raises(ValueError, match='three hits'):
        normal_attack(4)
    assert charged_attack(level=10).damage_type == 'charged'
    assert {plunge_collision().damage_type, low_plunge().damage_type, high_plunge().damage_type} == {'plunge'}
    assert skill_damage(level=10).multiplier == pytest.approx(param('combat2', 'param4'))
    assert cloud(level=10).multiplier == pytest.approx(param('combat2', 'param1'))
    assert cloud(level=10).damage_type == 'skill'
    assert burst_damage(level=10).multiplier == pytest.approx(param('combat3', 'param1'))
    assert snack(level=10).multiplier == pytest.approx(param('combat3', 'param2'))
    assert snack(level=10).damage_type == 'burst'
    # 三命战技、五命爆发 +3 级，封顶 15 级。
    assert DEFINITION.talent_level('combat2', 10, 3, 'base') == 13
    assert DEFINITION.talent_level('combat2', 13, 3, 'base') == 15
    assert DEFINITION.talent_level('combat3', 10, 5, 'base') == 13
    assert DEFINITION.talent_level('combat3', 10, 5, 'final') == 10


def test_skill_enters_dreamdrifter_blocks_attacks_and_cancel_ends_it():
    r, result = step(request(cast_skill(), cons=2), cast_skill())
    state = r.character_states[ID]
    assert state.dreamdrifter_active and state.skill_level == 10
    assert len(result.damages) == 1
    period, = result.periodic_effects
    assert period.effect_id == 'yumemizukimizuki.cloud' and period.snapshot
    event = next(e for e in result.state_events if e.key == 'yumemizukimizuki.dreamdrifter')
    assert event.duration == pytest.approx(param('combat2', 'param5'))
    # 二命：进入梦浮时按元素精通给其他队员火/水/冰/雷伤害加成，自己不获得。
    assert state.c2_bonus == pytest.approx(0.04 * mastery(r))
    other = mechanics.collect_buffs(r, 1)[0]
    assert other.elemental_damage_bonus[Element.PYRO] == pytest.approx(state.c2_bonus / 100)
    assert Element.ANEMO not in other.elemental_damage_bonus
    assert mechanics.collect_buffs(r, 0) == []

    for action in (cast_normal_attack(1), cast_charged_attack()):
        with pytest.raises(ValueError, match='Cannot use'):
            step(r, action)
    with pytest.raises(ValueError, match='skill_cancel'):
        step(r, cast_skill())
    _, tick = step(r, cast_cloud())
    assert tick.damages[0].expected > 0

    r2, cancel = step(r, cast_skill_cancel())
    assert not r2.character_states[ID].dreamdrifter_active
    assert not cancel.damages
    assert mechanics.collect_buffs(r2, 1) == []
    with pytest.raises(ValueError, match='require'):
        step(r2, cast_cloud())
    # 自然到期同样结束梦浮。
    assert not expire(r, 'dreamdrifter').character_states[ID].dreamdrifter_active


def test_swirl_bonus_c1_and_c6_reaction_modifiers():
    def prepared(cons, reaction=Reaction.SWIRL, element=Element.PYRO, **state):
        r = request(cast_skill(), cons=cons, state=YumemizukimizukiState(dreamdrifter_active=True, skill_level=10,
                                                                          **state))
        damage = ReactionDamageRequest(reaction=reaction, element=element,
                                       contributors=[ReactionContributor(source_id=ID)])
        mechanics.prepare_reaction_damage(r, damage, ActionEffects())
        return r, damage.contributors[0].modifiers

    r, (bonus,) = prepared(0)
    assert bonus.damage_bonus == pytest.approx(param('combat2', 'param2') * mastery(r) / 100)
    _, (stellar,) = prepared(0, Reaction.STELLAR_SWIRL, Element.ANEMO)
    assert stellar.damage_bonus == pytest.approx(param('combat2', 'param6') * mastery(r) / 100)
    # 六命：扩散固定 30% / 100% 暴击；星扩散暴击率 +10%、暴击伤害 +20%。
    _, (_, c6) = prepared(6)
    assert (c6.fixed_crit_rate, c6.fixed_crit_damage) == pytest.approx((.3, 1))
    _, (_, c6s) = prepared(6, Reaction.STELLAR_SWIRL, Element.ANEMO)
    assert (c6s.crit_rate, c6s.crit_damage) == pytest.approx((.1, .2))
    # 一命：二十三夜待按标记时的元素精通提升此次扩散伤害并被移除。
    r, (_, c1) = prepared(1, c1_mark=True, c1_mastery=400)
    assert c1.additive_base_damage == pytest.approx(11 * 400)
    assert not r.character_states[ID].c1_mark
    _, (_, c1s) = prepared(1, Reaction.STELLAR_SWIRL, Element.ANEMO, c1_mark=True, c1_mastery=400)
    assert c1s.additive_base_damage == pytest.approx(5.5 * 400)
    # 梦浮外不提升扩散伤害。
    r = request(cast_skill(), state=YumemizukimizukiState())
    damage = ReactionDamageRequest(reaction=Reaction.SWIRL, element=Element.PYRO,
                                   contributors=[ReactionContributor(source_id=ID)])
    mechanics.prepare_reaction_damage(r, damage, ActionEffects())
    assert not damage.contributors[0].modifiers


def test_burst_snack_explodes_heals_and_c4_energy():
    full = {ID: HealthState(current=10000, maximum=10000), XIANGLING: HealthState(current=10000, maximum=10000)}
    low = {ID: HealthState(current=5000, maximum=10000), XIANGLING: HealthState(current=5000, maximum=10000)}
    r, result = step(request(cast_burst(), health=full), cast_burst())
    assert result.periodic_effects[0].effect_id == 'yumemizukimizuki.snack'
    assert r.character_states[ID].c4_energy_left == 0
    # 生命值高于 70%：拾取后造成伤害，不治疗。
    _, picked = step(r, cast_snack(), active=1)
    assert len(picked.damages) == 1 and not picked.healings
    # 生命值不高于 70%：治疗当前场上角色（元素精通倍率 + 固定值），不造成伤害。
    r.health_states = low
    _, healed = step(r, cast_snack(), active=1)
    assert not healed.damages
    heal, = healed.healings
    assert heal.target_id == XIANGLING
    expected = param('combat3', 'param3') * mastery(r) + param('combat3', 'param7')
    assert heal.healing.amount == pytest.approx(expected)
    # 梦见月瑞希自己拾取时治疗量提升 100%。
    r.health_states = low
    _, self_heal = step(r, cast_snack(), active=0)
    assert self_heal.healings[0].healing.amount == pytest.approx(2 * expected)
    # pickup=0：点心不被拾取，自行爆炸。
    r0, _ = step(request(cast_burst(), health=low), cast_burst(pickup=0))
    _, expired = step(r0, cast_snack())
    assert len(expired.damages) == 1 and not expired.healings
    with pytest.raises(ValueError, match='pickup'):
        step(request(cast_burst()), cast_burst(pickup=2))

    # 四命：同时造成伤害与治疗并恢复 5 点能量，一次爆发至多 4 次。
    r4, _ = step(request(cast_burst(), cons=4, health=full), cast_burst())
    gains = []
    for _ in range(5):
        r4, res = step(r4, cast_snack(), active=1)
        assert len(res.damages) == 1 and len(res.healings) == 1
        gains.append(sum(e.amount for e in res.energy_events))
    assert gains == [5, 5, 5, 5, 0]


def test_state_validation():
    with pytest.raises(ValueError, match='ascension 1'):
        calculate_action(request(cast_cloud(), ascension=0, level=20,
                                 state=YumemizukimizukiState(dreamdrifter_active=True, a1_extensions=1)))
    with pytest.raises(ValueError, match='constellation 1'):
        calculate_action(request(cast_cloud(), state=YumemizukimizukiState(dreamdrifter_active=True, c1_mark=True)))
    with pytest.raises(ValueError, match='C4'):
        calculate_action(request(cast_snack(), state=YumemizukimizukiState(c4_energy_left=2)))
    state = YumemizukimizukiState(dreamdrifter_active=True, a1_extensions=2, c1_mark=True, c1_mastery=300)
    assert YumemizukimizukiState.model_validate_json(state.model_dump_json()) == state


def run_battle(cons=0, steps=None, seed=3):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('yumemizukimizuki', level=90, ascension=6), constellation=cons),
               PartyMember(character=load_character('xiangling', level=90, ascension=6))],
        equipment_states={'yumemizukimizuki': {'energy': 60}, 'xiangling': {'energy': 80}},
        rotations=[Rotation(steps=steps or [
            Swap(actor='xiangling'), ActionCommand(action='burst'), Swap(actor='yumemizukimizuki'),
            ActionCommand(action='skill'), Wait(frames=700)])],
        damage_mode='expected', log_mode='full', seed=seed))


def own(result, kind):
    return [e for e in result.logs if e.kind == kind and e.actor == ID]


def test_battle_dreamdrifter_clouds_a1_a4_particles_and_determinism():
    r = run_battle()
    assert r.completed
    assert r.total_damage == pytest.approx(run_battle().total_damage)
    start = next(e.frame for e in own(r, 'state') if e.details['key'] == 'yumemizukimizuki.dreamdrifter')
    # 突破一：触发扩散延长两次，梦浮共 5 + 2.5 × 2 秒。
    extends = [e for e in own(r, 'state') if e.details['key'] == 'yumemizukimizuki.dreamdrifter'
               and e.details['operation'] == 'extend']
    assert len(extends) == 2
    end = next(e.frame for e in own(r, 'state_expire') if e.details['key'] == 'yumemizukimizuki.dreamdrifter')
    assert end - start == 600
    # 持续攻击：首次 18 帧发射，每 44 帧一次，飞行 30 帧。
    clouds = [e.frame for e in own(r, 'damage') if e.details['skill'] == '秋沙歌枕巡礼 · 持续攻击伤害']
    assert clouds[0] == start + 18 + 30
    assert {b - a for a, b in zip(clouds, clouds[1:])} == {44}
    assert len(clouds) == 14
    # 扩散伤害：突破四在香菱攻击命中后提升元素精通，扩散伤害随之提升（按触发时的实时精通）。
    swirls = [e for e in r.logs if e.kind == 'damage' and e.details.get('reaction') == 'swirl']
    assert swirls and swirls[1].details['amount'] > swirls[0].details['amount']
    assert any(e.details['effect'] == 'yumemizukimizuki.a4' for e in own(r, 'buff'))
    # 战技命中每 0.5 秒至多产 1 个微粒，一次施放至多 4 个。
    particles = [e for e in r.logs if e.kind == 'particles_spawn' and e.actor == ID]
    assert sum(e.details['count'] for e in particles) == 4
    assert all(b.frame - a.frame >= 30 for a, b in zip(particles, particles[1:]))


def test_battle_c1_mark_and_c6_crit_raise_swirls():
    base = run_battle(0)
    swirl = lambda res: sum(e.details['amount'] for e in res.logs
                            if e.kind == 'damage' and e.details.get('reaction') == 'swirl')
    c1 = run_battle(1)
    marks = [e for e in own(c1, 'state') if e.details['key'] == 'yumemizukimizuki.c1_mark']
    assert marks and marks[1].frame - marks[0].frame == 210
    assert swirl(c1) > swirl(base)
    assert swirl(run_battle(6)) > swirl(run_battle(5))


def test_battle_cancel_and_switch_end_dreamdrifter():
    cancel = run_battle(steps=[ActionCommand(action='skill'), Wait(frames=100), ActionCommand(action='skill'),
                               Wait(frames=200)])
    assert cancel.completed
    clouds = [e for e in own(cancel, 'damage') if e.details['skill'] == '秋沙歌枕巡礼 · 持续攻击伤害']
    # 第 18/62/106/150 帧发射（最后一次与再次施放同帧），之后不再发射。
    assert len(clouds) == 4 and max(e.details['cast_frame'] for e in clouds) <= 150
    assert cancel.final_state['characters'][str(ID)]['dreamdrifter_active'] is False
    switch = run_battle(steps=[ActionCommand(action='skill'), Wait(frames=60), Swap(actor='xiangling'),
                               Wait(frames=300)])
    assert switch.final_state['characters'][str(ID)]['dreamdrifter_active'] is False
    assert len([e for e in own(switch, 'damage') if e.details['skill'] == '秋沙歌枕巡礼 · 持续攻击伤害']) == 3  # 第 110 帧切人前发射 3 次
    blocked = run_battle(steps=[ActionCommand(action='skill'), ActionCommand(action='normal')])
    assert not blocked.completed
