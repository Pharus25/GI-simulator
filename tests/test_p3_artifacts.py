"""角斗士的终幕礼、炽烈的炎之魔女、海染砗磲：描述校验、件数门槛、动态效果与按帧战斗；以及固定伤害能力。"""
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character, simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models import Skill
from gi_simulator.models.enums import Reaction
from gi_simulator.skills.bennett import actions as bennett
from gi_simulator.skills.kokomi import actions as kokomi
from gi_simulator.skills.xiangling import actions as xiangling

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
BENNETT, KOKOMI, XIANGLING = 10000032, 10000054, 10000023
MAIN = dict(sands='attack_percent', goblet='attack_percent', circlet='crit_rate')


def build(key, pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={key: pieces} if pieces else {})


def request(char, key, pieces, action, partner='xingqiu'):
    return ActionRequest(action=action, party=[
        PartyMember(character=load_character(char), artifacts=build(key, pieces)),
        PartyMember(character=load_character(partner))])


def step(r, action, **update):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **update})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def buffs(r, prefix, damage_type=None, index=0):
    return [b for b in resolve_member_snapshot(r, index, damage_type=damage_type).buffs if b.name.startswith(prefix) and not (prefix and b.name.endswith('件套'))]


@pytest.mark.parametrize('key,identity,module', [('gladiatorsfinale', 15001, 'gladiators_finale'),
                                                 ('crimsonwitchofflames', 15006, 'crimson_witch'),
                                                 ('oceanhuedclam', 15022, 'ocean_hued_clam')])
def test_registration_record_and_mechanisms(key, identity, module):
    from importlib import import_module
    registration = equipment_registration(f'artifact:{key}')
    assert registration.identity == identity
    validate = import_module(f'gi_simulator.equipment.artifacts.{module}.validation').validate_record
    validate(read_json(f'ChineseSimplified/artifacts/{key}.json', FIXTURES))
    with pytest.raises(ValueError):
        validate({'effect2Pc': 'changed', 'effect4Pc': 'changed'})
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


# ---- 固定伤害（通用能力） ---------------------------------------------------------------------

def test_fixed_damage_only_uses_resistance():
    r = request('bennett', 'gladiatorsfinale', 4, Skill(name='fixed', multiplier=0, element='none', fixed_damage=1000))
    result = calculate_action(r)
    damage = result.damages[0]
    # 敌人默认抗性 10%：1000 × 0.9；不计防御、增伤与暴击。
    assert damage.expected == damage.critical == damage.non_critical == pytest.approx(900)
    assert damage.effective_crit_rate == 0
    with pytest.raises(ValueError):
        Skill(name='bad', multiplier=50, element='none', fixed_damage=1000)


# ---- 角斗士的终幕礼 -------------------------------------------------------------------------

@pytest.mark.parametrize('pieces,attack,normal', [(0, 0, 0), (2, .18, 0), (4, .18, .35)])
def test_gladiator_pieces(pieces, attack, normal):
    r = request('bennett', 'gladiatorsfinale', pieces, bennett.cast_skill())
    found = buffs(r, '', 'normal')
    assert sum(b.attack_percent for b in found if '角斗士' in b.name) == pytest.approx(attack)
    assert sum(b.damage_bonus for b in found if b.name == '角斗士的终幕礼·普攻增伤') == pytest.approx(normal)
    assert not [b for b in buffs(r, '角斗士的终幕礼·普攻增伤', 'skill')]


def test_gladiator_requires_melee_weapon():
    r = request('sangonomiyakokomi', 'gladiatorsfinale', 4, kokomi.cast_skill())
    assert not buffs(r, '角斗士的终幕礼·普攻增伤', 'normal')


# ---- 炽烈的炎之魔女 -------------------------------------------------------------------------

def test_crimson_witch_reactions_and_stacks():
    from gi_simulator.equipment.artifacts.crimson_witch.mechanics import expire_crimson_witch
    source = 'artifact:crimsonwitchofflames'
    r = request('xiangling', 'crimsonwitchofflames', 4, xiangling.cast_skill())
    reaction = buffs(r, '炽烈的炎之魔女·反应')[0]
    assert reaction.reaction_bonus == pytest.approx(0.15)
    modifier = reaction.reaction_modifiers[0]
    assert modifier.reactions == {Reaction.OVERLOADED, Reaction.BURNING, Reaction.BURGEON}
    assert modifier.damage_bonus == pytest.approx(0.4)
    for expected in (1, 2, 3, 3):
        r, cast = step(r, xiangling.cast_skill())
        assert r.equipment_states[XIANGLING].effect(source).stacks == expected
        assert ('crimsonwitchofflames.stacks', 10) in {(e.key, e.duration) for e in cast.state_events}
    stack = buffs(r, '炽烈的炎之魔女·3层')[0]
    assert stack.elemental_damage_bonus[Element.PYRO] == pytest.approx(0.225)
    # 爆发不叠层；后台施放（不在场）也不叠层。
    _, burst = step(request('xiangling', 'crimsonwitchofflames', 4, xiangling.cast_skill()), xiangling.cast_burst())
    assert not burst.state_events or all(e.key != 'crimsonwitchofflames.stacks' for e in burst.state_events)
    _, off = step(request('xiangling', 'crimsonwitchofflames', 4, xiangling.cast_skill()), xiangling.cast_skill(),
                  active_index=1)
    assert all(e.key != 'crimsonwitchofflames.stacks' for e in off.state_events)
    cleared = expire_crimson_witch(r, 'xiangling')
    assert cleared.equipment_states[XIANGLING].effect(source).stacks == 0
    two = request('xiangling', 'crimsonwitchofflames', 2, xiangling.cast_skill())
    assert not buffs(two, '炽烈的炎之魔女')


# ---- 海染砗磲 ---------------------------------------------------------------------------------

def test_ocean_hued_clam_records_healing_and_pops():
    from gi_simulator.equipment.artifacts.ocean_hued_clam.mechanics import expire_icd, pop_bubble
    source = 'artifact:oceanhuedclam'
    r = request('sangonomiyakokomi', 'oceanhuedclam', 4, kokomi.cast_skill())
    assert sum(b.healing_bonus for b in buffs(r, '')) == pytest.approx(0.25 + 0.15)
    r, skill = step(r, kokomi.cast_skill())
    healed = sum(h.healing.amount for h in skill.healings)
    state = r.equipment_states[KOKOMI].effect(source)
    assert state.bubble and not state.ready and state.recorded == pytest.approx(healed)
    assert {(e.key, e.duration) for e in skill.state_events} >= {('oceanhuedclam.bubble', 3), ('oceanhuedclam.icd', 3.5)}
    r, tick = step(r, kokomi.cast_jellyfish_tick())
    assert r.equipment_states[KOKOMI].effect(source).recorded == pytest.approx(healed * 2)
    assert all(e.key not in ('oceanhuedclam.bubble',) for e in tick.state_events)
    r, foam = pop_bubble(r, 'sangonomiyakokomi')
    assert foam.fixed_damage == pytest.approx(healed * 2 * 0.9) and foam.element == Element.NONE
    assert r.equipment_states[KOKOMI].effect(source).recorded == 0
    assert expire_icd(r, 'sangonomiyakokomi').equipment_states[KOKOMI].effect(source).ready


def test_ocean_hued_clam_battle_bubble_pops_after_three_seconds():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('sangonomiyakokomi'),
                           artifacts=build('oceanhuedclam', 4)),
               PartyMember(character=load_character('xingqiu'))],
        equipment_states={'sangonomiyakokomi': {'energy': 0}}, damage_mode='expected', log_mode='full',
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Swap(actor='xingqiu'), Wait(frames=600)])]))
    assert out.completed, out.error
    heals = [e.frame for e in out.logs if e.kind == 'healing']
    foams = [(e.frame, e.details['amount']) for e in out.logs if e.kind == 'damage' and '海染泡沫' in e.details['skill']]
    # 第 24 帧治疗产生泡沫，第 204 帧结束、205 帧爆炸（计入 150 帧的治疗）；之后每次治疗在冷却结束后再产生。
    assert heals[:2] == [24, 150]
    assert foams[0][0] == 24 + 180 + 1
    later = [f for f, _ in foams[1:]]
    assert later and later[0] == 270 + 181
