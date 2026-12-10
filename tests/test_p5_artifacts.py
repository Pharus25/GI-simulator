"""深林的记忆、乐园遗落之花、饰金之梦、花海甘露之光：描述校验、二件套、四件套效果与按帧战斗。"""
import importlib
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character,
                          record_combat_events, simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import resolve_member_snapshot, resolve_member_stats
from gi_simulator.engine.reaction_runtime import build_reaction_request, prepare_reaction_damage
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.skills.nahida import actions as na

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
NAHIDA, XINGQIU = 10000073, 10000025
MAIN = dict(sands='attack_percent', goblet='attack_percent', circlet='crit_rate')
SETS = {'deepwoodmemories': 'deepwood_memories', 'flowerofparadiselost': 'flower_of_paradise_lost',
        'gildeddreams': 'gilded_dreams', 'vourukashasglow': 'vourukashas_glow'}


def build(key, pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={key: pieces} if pieces else {})


def request(key, pieces=4, *, party=('xingqiu',)):
    return ActionRequest(action=na.cast_skill(), party=[
        PartyMember(character=load_character('nahida'), artifacts=build(key, pieces)),
        *(PartyMember(character=load_character(k)) for k in party)])


def dispatch(r, *events):
    return apply_action_result(r, record_combat_events(r, list(events)))


def reaction(kind=Reaction.BLOOM, source='nahida'):
    elements = ['electro', 'dendro'] if kind in (Reaction.QUICKEN, Reaction.SPREAD) else ['hydro', 'dendro']
    return ReactionEvent(source_id=source, reaction=kind, elements=elements)


def bonus(r, kind=Reaction.BLOOM):
    damage = build_reaction_request(r, kind, 'dendro', {NAHIDA})
    return prepare_reaction_damage(r, damage).result.contributions[0].modifiers.get('damage_bonus', 0)


@pytest.mark.parametrize('key', SETS)
def test_registration_records_and_mechanisms(key):
    registration = equipment_registration(f'artifact:{key}')
    package = importlib.import_module(f'gi_simulator.equipment.artifacts.{SETS[key]}.validation')
    package.validate_record(read_json(f'ChineseSimplified/artifacts/{key}.json', FIXTURES))
    with pytest.raises(ValueError):
        package.validate_record({'effect2Pc': 'changed', 'effect4Pc': 'changed'})
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key,field,value', [('flowerofparadiselost', 'elemental_mastery', 80),
                                             ('gildeddreams', 'elemental_mastery', 80)])
def test_two_piece_static(key, field, value):
    assert resolve_member_stats(request(key, 2), 0)[field] - resolve_member_stats(request(key, 0), 0)[field] == \
        pytest.approx(value)


def test_two_piece_dendro_and_hp():
    dendro = resolve_member_snapshot(request('deepwoodmemories', 2), 0).totals['elemental_damage_bonus']
    assert dendro.get(Element.DENDRO, 0) - resolve_member_snapshot(request('deepwoodmemories', 0), 0).totals[
        'elemental_damage_bonus'].get(Element.DENDRO, 0) == pytest.approx(.15)
    hp = resolve_member_snapshot(request('vourukashasglow', 2), 0).totals['hp_percent']
    assert hp - resolve_member_snapshot(request('vourukashasglow', 0), 0).totals['hp_percent'] == pytest.approx(.2)


# ---- 深林的记忆 ------------------------------------------------------------------------------

def test_deepwood_skill_hit_shreds_dendro():
    r = request('deepwoodmemories').model_copy(update={'caster_index': 0, 'active_index': 0, 'hit': True})
    result = calculate_action(r)
    effect, = [e for e in result.applied_effects if e.effect_id == 'deepwoodmemories']
    assert effect.target == 'enemy' and effect.duration == 8
    assert effect.buff.elemental_resistance_shred == {Element.DENDRO: pytest.approx(.3)}
    normal = r.model_copy(update={'action': na.cast_normal(1)})
    assert not [e for e in calculate_action(normal).applied_effects if e.effect_id == 'deepwoodmemories']


# ---- 乐园遗落之花 ----------------------------------------------------------------------------

def test_flower_bloom_bonus_and_stacks():
    r = request('flowerofparadiselost')
    assert bonus(r) == pytest.approx(.4)
    flower = next(b for b in resolve_member_snapshot(r, 0).buffs if b.name == '乐园遗落之花')
    assert [m.damage_bonus for m in flower.reaction_modifiers] == pytest.approx([.4, .1])
    r = dispatch(r, reaction())
    assert bonus(r) == pytest.approx(.5)
    r = dispatch(r, reaction())  # 1 秒限频内不叠层
    assert bonus(r) == pytest.approx(.5)
    assert bonus(request('flowerofparadiselost', 2)) == 0
    assert bonus(dispatch(request('flowerofparadiselost'), reaction(source='xingqiu'))) == pytest.approx(.4)


def test_battle_flower_stacks_cap_and_expire():
    from gi_simulator.equipment.artifacts.flower_of_paradise_lost.mechanics import expire_in_place
    from gi_simulator.equipment.artifacts.flower_of_paradise_lost.models import FlowerOfParadiseLostState
    s = FlowerOfParadiseLostState(stacks=4, ready=False)
    expire_in_place(s, 'flowerofparadiselost.icd')
    assert s.ready and s.stacks == 4
    expire_in_place(s, 'flowerofparadiselost.stacks')
    assert s.stacks == 0


# ---- 饰金之梦 --------------------------------------------------------------------------------

def test_gilded_dreams_counts_party_elements():
    r = request('gildeddreams', party=('xingqiu', 'baizhu', 'raidenshogun'))
    r = r.model_copy(update={'elemental_resonance': False})  # 排除蔓生之草的反应后精通
    before = resolve_member_stats(r, 0)
    r = dispatch(r, reaction(Reaction.QUICKEN))
    after = resolve_member_stats(r, 0)
    # 白术同为草元素；行秋、雷电将军为异元素。
    assert after['elemental_mastery'] - before['elemental_mastery'] == pytest.approx(100)
    buff = next(b for b in resolve_member_snapshot(r, 0).buffs if b.name == '饰金之梦')
    assert buff.attack_percent == pytest.approx(.14) and after['attack'] > before['attack']
    assert resolve_member_stats(r, 1)['elemental_mastery'] == resolve_member_stats(request('gildeddreams', party=(
        'xingqiu', 'baizhu', 'raidenshogun')).model_copy(update={'elemental_resonance': False}), 1)['elemental_mastery']


def test_battle_gilded_dreams_window_is_eight_seconds():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('nahida'), artifacts=build('gildeddreams', 4)),
               PartyMember(character=load_character('raidenshogun'))],
        rotations=[Rotation(steps=[Swap(actor='raidenshogun'), ActionCommand(action='skill'), Swap(actor='nahida'),
                                   *[ActionCommand(action='normal') for _ in range(12)], Wait(frames=600)])],
        log_mode='full'))
    assert out.completed, out.error
    expiry = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'gildeddreams.window']
    assert expiry and all(b - a >= 480 for a, b in zip(expiry, expiry[1:]))


@pytest.mark.parametrize('ongoing', [False, True])
def test_gilded_dreams_ignores_ongoing_burning(ongoing):
    """gcsim 只在燃烧开始时发出 OnBurning：燃烧进行中的再次附着不开启饰金之梦。"""
    r = dispatch(request('gildeddreams'), ReactionEvent(source_id='nahida', reaction=Reaction.BURNING,
                                                        elements=['pyro', 'dendro'], ongoing=ongoing))
    assert any(b.name == '饰金之梦' for b in resolve_member_snapshot(r, 0).buffs) is not ongoing


# ---- 花海甘露之光 ----------------------------------------------------------------------------

def vourukasha_bonus(r):
    return next(b for b in resolve_member_snapshot(r, 0).buffs if b.name == '花海甘露之光')


def test_vourukasha_battle_stacks_on_damage():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('nahida'), artifacts=build('vourukashasglow', 4)),
               PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[ActionCommand(action='normal', incoming_damage=1000),
                                   ActionCommand(action='normal', incoming_damage=1000), Wait(frames=400)])],
        log_mode='full'))
    assert out.completed, out.error
    expiry = [e.frame for e in out.logs if e.kind == 'state_expire'
              and e.details['key'].startswith('vourukashasglow.stack')]
    assert len(expiry) == 2 and expiry[0] != expiry[1]


def test_vourukasha_bonus_scales_with_stacks():
    from gi_simulator.equipment.artifacts.vourukashas_glow import mechanics
    from gi_simulator.equipment.artifacts.vourukashas_glow.models import VourukashasGlowState

    class Context:
        class character:
            id = NAHIDA

        class state:
            @staticmethod
            def effect(_):
                return VourukashasGlowState(slots=[True, True, False, False, False])

    buff, = mechanics.collect_buffs(Context)
    assert buff.damage_types == ['skill', 'burst'] and buff.damage_bonus == pytest.approx(.1 * 2.6)

