"""尼可：固定数据、虚己之赐 / 圣祝之引、默观颂祷与奥迹造影、命座及按帧战斗的验收用例。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, make_followup_request,
                          simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.nicole import actions as n
from gi_simulator.skills.nicole.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.nicole.mechanics import expire_nicole
from gi_simulator.skills.nicole.validation import validate_data

ID = 10000131
XQ = 10000025
SUCROSE = 10000043
FIXTURES = Path(__file__).with_name('fixtures') / 'nicole'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['nicole']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, partner='xingqiu', third=None):
    party = [PartyMember(character=load_character('nicole'), constellation=cons),
             PartyMember(character=load_character(partner))]
    if third is not None:
        party.append(PartyMember(character=load_character(third)))
    return ActionRequest(action=n.cast_skill(), party=party)


def step(r, action, *, caster=0, active=None, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster,
                                        'active_index': caster if active is None else active, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def attack(r, index):
    return resolve_member_stats(r, index)['attack']


def e_frame(out, kind):
    return next(e.frame for e in out.logs if e.kind == kind)


def usages(damage):
    return [u.name for u in damage.buff_usages or ()]


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('nicole')
    assert registration.energy_max == 60 and registration.constellation_id == 13101
    resolve(registration.validate_data)(None)


@pytest.mark.parametrize('key', [k for k, c in DEFINITION.components.items() if c.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    combat, name, _, _ = DEFINITION.components[key].rule
    skill = n.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.element == Element.PYRO
    assert n.damage('c1_projection').multiplier == pytest.approx(6)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/nicole.json'
    data = json.loads(path.read_text())
    data['passive1']['description'] = data['passive1']['description'].replace('300点', '200点')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive1'):
        validate_data(tmp_path)


def test_mechanism_ids_unique_and_resolvable():
    ids = [m['id'] for m in MECHANISMS]
    assert len(ids) == len(set(ids))
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


# ---- 显式动作 --------------------------------------------------------------------------------

def test_skill_grants_capped_kenosis_to_party_and_shield():
    base = request()
    before = attack(base, 0), attack(base, 1)
    r, skill = step(base, n.cast_skill())
    expected = min(before[0] * param('combat2', 'param5'), param('combat2', 'param6'))
    assert r.character_states[ID].kenosis_attack == pytest.approx(expected)
    # 尼可自己的战技命中触发突破四，另有圣祝之引的三百点攻击力。
    assert attack(r, 0) == pytest.approx(before[0] + expected + 300)
    assert attack(r, 1) == pytest.approx(before[1] + expected)
    assert skill.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1'))
    # 本次战技伤害已受虚己之赐影响（gcsim：第 8 帧赋予、第 9 帧命中）。
    assert skill.damages[0].breakdown.scaling_stat_value == pytest.approx(before[0] + expected)
    out = battle(0, [act('skill')])
    shield = next(e.details['event'] for e in out.logs if e.kind == 'reaction_event'
                  and e.details['event']['kind'] == 'shield')
    assert e_frame(out, 'reaction_event') == 8
    assert shield['absorption'] == pytest.approx(param('combat2', 'param2') * before[0] + param('combat2', 'param3'))
    assert shield['duration'] == 20 and shield['target_id'] == ID
    r = expire_nicole(r, 'kenosis')
    assert attack(r, 1) == pytest.approx(before[1])


def test_c2_adds_uncapped_attack_and_c3_raises_skill_level():
    base = request(3)
    r, skill = step(base, n.cast_skill())
    assert skill.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1', 13))
    r2, _ = step(request(2), n.cast_skill())
    state = r2.character_states[ID]
    assert attack(r2, 1) == pytest.approx(attack(request(2), 1) + state.kenosis_attack + 300)


def test_a4_upgrade_takes_effect_from_the_next_hit():
    r, _ = step(request(), n.cast_skill())
    # 战技命中本身是场上角色的火元素伤害，触发突破四；三百点攻击力从下一次命中起生效。
    state = r.character_states[ID]
    assert state.theosis == [ID] and not state.theosis_pending
    kenosis = state.kenosis_attack
    r = expire_nicole(r, 'self_theosis')
    assert r.character_states[ID].theosis == []
    r, hit = step(r, n.cast_normal_attack(1))
    assert hit.damages[0].breakdown.scaling_stat_value == pytest.approx(attack(request(), 0) + kenosis)
    assert r.character_states[ID].theosis == [ID]
    _, second = step(r, n.cast_normal_attack(2))
    assert second.damages[0].breakdown.scaling_stat_value == pytest.approx(attack(request(), 0) + kenosis + 300)
    # 后台角色的攻击不触发；物理伤害不触发突破四。
    r = expire_nicole(r, 'self_theosis')
    r, _ = step(r, n.cast_normal_attack(1), active=1)
    assert r.character_states[ID].theosis == []


def test_c4_blessing_adds_damage_for_eight_hits_and_reapplies_after_sixteen_seconds():
    r, skill = step(request(4), n.cast_skill())
    state = r.character_states[ID]
    # 战技命中触发突破四升变，四命的先导之佑当次即生效。
    assert state.c4_stacks == {ID: 7} and state.c4_cooldown == [ID]
    assert '先导之佑' in usages(skill.damages[0])
    # 按命中时尼可的实时攻击力计算（gcsim TotalAtk）：已含虚己之赐与本次命中前刚升变的圣祝之引。
    hit = skill.damages[0].breakdown
    assert hit.additive_base_damage == pytest.approx(0.7 * (hit.scaling_stat_value + 300))
    for _ in range(7):
        r, _ = step(r, n.cast_normal_attack(1))
    assert r.character_states[ID].c4_stacks[ID] == 0
    _, plain = step(r, n.cast_normal_attack(1))
    assert '先导之佑' not in usages(plain.damages[0])
    r = expire_nicole(expire_nicole(r, 'c4', ID), 'c4_icd', ID)
    r, again = step(r, n.cast_normal_attack(1))
    assert r.character_states[ID].c4_stacks == {ID: 7}


def test_c6_upgrades_party_and_ignores_defense():
    r, skill = step(request(6), n.cast_skill())
    state = r.character_states[ID]
    assert set(state.theosis) == {ID, XQ}
    plain_r, plain = step(request(5), n.cast_skill())
    assert skill.damages[0].breakdown.defense_multiplier > plain.damages[0].breakdown.defense_multiplier
    # 六命：圣祝之引不再还原（突破四的自身升变也持续到虚己之赐结束）。
    r = expire_nicole(r, 'self_theosis')
    assert ID not in r.character_states[ID].theosis  # 显式接口由调用方推进；按帧战斗六命不产生该到期


def test_c2_shred_applies_to_the_triggering_hit():
    r, skill = step(request(2), n.cast_skill())
    shred = [e for e in skill.applied_effects if e.effect_id == 'nicole.c2_pyro']
    assert shred and shred[0].buff.elemental_resistance_shred[Element.PYRO] == pytest.approx(0.25)
    _, plain = step(request(1), n.cast_skill())
    assert skill.damages[0].breakdown.resistance_multiplier > plain.damages[0].breakdown.resistance_multiplier


def test_projection_credited_to_active_member_with_its_element_and_rite():
    r, _ = step(request(partner='sucrose', third='xingqiu'), n.cast_skill())
    r, burst = step(r, n.cast_burst())
    state = r.character_states[ID]
    assert state.burst_active and state.projections == 0
    r, hit = step(r, hit_action('sucrose', SUCROSE), caster=1)
    follow = hit.followups[0]
    assert follow.source_id == SUCROSE and follow.skill.element == Element.ANEMO and follow.skill.damage_type is None
    assert r.character_states[ID].projections == 1 and not r.character_states[ID].projection_ready
    request_ = make_followup_request(r, follow)
    result = calculate_action(request_)
    damage = result.damages[0]
    assert damage.breakdown.skill_multiplier == pytest.approx(param('combat3', 'param2'))
    assert damage.breakdown.scaling_stat_value == pytest.approx(attack(request_, 1))
    # 魔导·秘仪（砂糖与尼可均为魔女会角色）：额外造成尼可攻击力 300% 的伤害。
    assert damage.breakdown.additive_base_damage == pytest.approx(3 * attack(request_, 0))
    # 间隔内不再触发；间隔结束后触发，四次后不再触发。
    r = apply_action_result(request_, result)
    r, again = step(r, hit_action('sucrose', SUCROSE), caster=1)
    assert not again.followups
    for count in range(2, 5):
        r = expire_nicole(r, 'projection_icd')
        r, more = step(r, hit_action('sucrose', SUCROSE), caster=1)
        assert len(more.followups) == 1 and r.character_states[ID].projections == count
    r = expire_nicole(r, 'projection_icd')
    _, done = step(r, hit_action('sucrose', SUCROSE), caster=1)
    assert not done.followups


def hit_action(key, identity):
    return n.cast_skill().model_copy(update={'character_key': key, 'character_id': identity, 'key': 'normal_attack_1'})


def test_projection_without_rite_and_c1_unity():
    r, burst = step(request(1), n.cast_burst())
    # 尼可自己的爆发命中已触发一命；间隔结束后由行秋的攻击触发。
    assert [f.reason for f in burst.followups] == ['奥迹造影·合一']
    r = expire_nicole(r, 'c1_icd')
    r, hit = step(r, hit_action('xingqiu', XQ), caster=1)
    by_reason = {f.reason: f for f in hit.followups}
    assert set(by_reason) == {'奥迹造影', '奥迹造影·合一'}
    unity = by_reason['奥迹造影·合一']
    assert unity.source_id == XQ and unity.skill.element == Element.HYDRO
    result = calculate_action(make_followup_request(r, by_reason['奥迹造影']))
    assert result.damages[0].breakdown.additive_base_damage == 0
    assert calculate_action(make_followup_request(r, unity)).damages[0].breakdown.skill_multiplier == pytest.approx(6)


# ---- 按帧战斗 -------------------------------------------------------------------------------

def battle(cons, steps, *, partner='xingqiu', third=None, seed=0):
    party = [PartyMember(character=load_character('nicole'), constellation=cons),
             PartyMember(character=load_character(partner))]
    if third is not None:
        party.append(PartyMember(character=load_character(third)))
    r = BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full', damage_mode='expected',
                      seed=seed, equipment_states={ID: {'energy': 60}})
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def damage_logs(out, prefix):
    return [e for e in out.logs if e.kind == 'damage' and e.details['skill'].startswith(prefix)]


def theosis_activations(out, target):
    return [e.frame for e in out.logs if e.kind == 'state' and e.details['key'] == 'nicole.theosis'
            and e.details['target_id'] == target]


def test_battle_skill_frames_particles_and_cooldown():
    out = battle(0, [act('skill'), Wait(frames=100)])
    assert out.completed, out.error
    assert [e.frame for e in damage_logs(out, '圣言默示·未现之光')] == [9]
    assert [e.details['count'] for e in out.logs if e.kind == 'particles_spawn'] == [5]
    ready = [e.details['ready_frame'] for e in out.logs if e.kind == 'cooldown' and e.details['action'] == 'skill']
    assert ready == [960]


def test_battle_a1_observes_three_seconds_or_hexerei_immediately_and_reverts_on_swap():
    out = battle(1, [act('skill'), Swap(actor='xingqiu'), Wait(frames=200), Swap(actor='sucrose'), Wait(frames=10)],
                 third='sucrose')
    assert out.completed, out.error
    swaps = [e.frame for e in out.logs if e.kind == 'swap']
    assert theosis_activations(out, XQ) == [swaps[0] + 180]
    assert theosis_activations(out, SUCROSE) == [swaps[1]]
    # 退场后行秋的圣祝之引还原；再次切人取消未完成的观测。
    early = battle(1, [act('skill'), Swap(actor='xingqiu'), Wait(frames=100), Swap(actor='nicole'), Wait(frames=200)])
    assert theosis_activations(early, XQ) == []


def test_battle_projection_delay_interval_count_and_no_aura():
    steps = [act('skill'), act('burst'), Swap(actor='xingqiu')]
    steps += [act('normal'), Wait(frames=40)] * 30
    out = battle(0, steps)
    assert out.completed, out.error
    projections = damage_logs(out, '奥迹造影')
    assert len(projections) == 4
    frames = [e.frame for e in projections]
    assert all(b - a >= 180 for a, b in zip(frames, frames[1:]))
    assert all(e.details['attribution'] == {str(XQ): pytest.approx(e.details['amount'])} for e in projections)
    triggers = [e.frame for e in out.logs if e.kind == 'followup' and e.details['skill'] == 'projection']
    assert [f + 30 for f in triggers] == frames
    # 行秋的普攻为物理伤害，因此这些帧上的元素附着只可能来自奥迹造影。
    assert not [e for e in out.logs if e.kind == 'aura' and e.frame in frames]


def test_battle_c2_shred_ticks_while_theosis_lasts():
    out = battle(2, [act('skill'), Wait(frames=700)])
    assert out.completed, out.error
    ticks = [e.frame for e in out.logs if e.kind == 'buff' and e.details['effect'] == 'nicole.c2_pyro'
             and e.details['operation'] == 'refresh']
    # 突破四在第 9 帧升变，之后每 18 帧刷新一次；一命合一在第 39 帧命中再次升变并重新计时，
    # 8 秒（480 帧）后尼可的圣祝之引结束，刷新随之停止。
    assert ticks[:3] == [9, 27, 39] and ticks[3] == 57
    assert ticks[-1] <= 39 + 480 and ticks[-1] > 39 + 480 - 18


def test_battle_normal_loop_windup():
    out = battle(0, [act('normal'), act('normal'), act('normal'), act('normal')])
    assert out.completed, out.error
    hits = [e.frame for e in damage_logs(out, '托喻')]
    # N1 10、N1→N2 18、N2 命中 8、N2→N3 22、N3 命中 38、N3→N1 52，循环回到第一段起手多 7 帧。
    assert hits == [10, 26, 78, 40 + 52 + 10 + 7]


def reaction_hit(r, reaction, element, source, *, origin='indirect'):
    """在 ``r`` 上结算一次剧变反应伤害并派发 on_reaction_damage，返回本次产生的效果。"""
    from gi_simulator.engine.reaction_runtime import (build_reaction_request, observe_reaction_damage,
                                                      prepare_reaction_damage)
    from gi_simulator.models.actions import ActionEffects
    damage = build_reaction_request(r, reaction, element, {source})
    prepared = prepare_reaction_damage(r, damage)
    effects = ActionEffects()
    prepared.commit(r, effects)
    # 直接反应伤害需要技能倍率才能构造；这里只改结果上的来源标记来检验过滤。
    result = prepared.result.model_copy(deep=True)
    result.breakdown.origin = origin
    observe_reaction_damage(r, source, result, effects)
    return effects


def contemplating(cons=1):
    r, _ = step(request(cons, partner='sucrose'), n.cast_skill())
    r, _ = step(r, n.cast_burst())
    # 尼可自己的爆发命中已用掉一命冷却，且战技命中使尼可升变；还原后由反应伤害重新触发。
    r = expire_nicole(expire_nicole(r, 'c1_icd'), 'self_theosis')
    return r.model_copy(deep=True, update={'active_index': 1})


def test_reaction_damage_by_active_member_triggers_projection_a4_and_c1():
    from gi_simulator.models.enums import Reaction
    r = contemplating()
    assert r.character_states[ID].theosis == []
    effects = reaction_hit(r, Reaction.SWIRL, Element.PYRO, SUCROSE)
    state = r.character_states[ID]
    assert [(f.reason, f.source_id, f.skill.element) for f in effects.followups] == [
        ('奥迹造影', SUCROSE, Element.ANEMO), ('奥迹造影·合一', SUCROSE, Element.ANEMO)]
    assert state.projections == 1 and not state.projection_ready and not state.c1_ready
    # 反应伤害已结算，升变直接生效（不经 theosis_pending）。
    assert state.theosis == [ID] and not state.theosis_pending
    # 冷却中再次触发反应不再召唤。
    assert not reaction_hit(r, Reaction.SWIRL, Element.PYRO, SUCROSE).followups


def test_reaction_damage_filters_source_direct_origin_and_physical():
    from gi_simulator.models.enums import Reaction
    # 非场上角色触发的反应伤害不触发。
    r = contemplating()
    assert not reaction_hit(r, Reaction.OVERLOADED, Element.PYRO, ID).followups
    assert r.character_states[ID].theosis == []
    # 直接反应伤害已在 before_hit 处理，这里不重复触发。
    assert not reaction_hit(r, Reaction.SWIRL, Element.PYRO, SUCROSE, origin='direct').followups
    # 碎冰为物理伤害：召唤奥迹造影，但不触发突破四。
    effects = reaction_hit(r, Reaction.SHATTER, Element.NONE, SUCROSE)
    assert [f.reason for f in effects.followups] == ['奥迹造影', '奥迹造影·合一']
    assert r.character_states[ID].theosis == []


def test_battle_bloom_damage_by_active_member_summons_projection():
    """与 gcsim 一致：夜兰的战技命中时奥迹造影仍在冷却，之后其草原核爆炸（绽放伤害）召唤奥迹造影与合一。"""
    YELAN = 10000060
    steps = [act('skill'), act('burst'), Wait(frames=600), Swap(actor='baizhu'), act('skill'),
             Swap(actor='yelan'), act('skill'), Wait(frames=700)]
    out = battle(1, steps, partner='baizhu', third='yelan')
    assert out.completed, out.error
    blooms = [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'] == 'bloom']
    triggers = [(e.frame, e.details['skill']) for e in out.logs
                if e.kind == 'followup' and e.details['skill'] in ('projection', 'c1_projection')]
    assert blooms and (blooms[0], 'projection') in triggers and (blooms[0], 'c1_projection') in triggers
    projections = [e for e in damage_logs(out, '奥迹造影') if e.frame == blooms[0] + 30]
    assert len(projections) == 2
    assert all(set(e.details['attribution']) == {str(YELAN)} for e in projections)
