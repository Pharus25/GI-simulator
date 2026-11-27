"""苍古自由之誓：精炼参数、奋起之符、抗争之歌、限频与冷却、同类不叠加与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, ReactionEvent, Rotation, Swap,
                          Wait, apply_action_result, load_character, load_weapon, record_combat_events,
                          simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.freedom_sworn.definition import MECHANISMS
from gi_simulator.equipment.weapons.freedom_sworn.mechanics import expire_freedom
from gi_simulator.equipment.weapons.freedom_sworn.models import FreedomSwornState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.kazuha import actions as kazuha

KAZUHA = 10000047
SOURCE = 'weapon:freedomsworn'
SWIRL = dict(reaction='swirl', elements=['anemo', 'hydro'])


def request(refinement=1):
    return ActionRequest(action=kazuha.cast_skill(), party=[
        PartyMember(character=load_character('kaedeharakazuha'),
                    weapon=load_weapon('freedomsworn', refinement=refinement)),
        PartyMember(character=load_character('xingqiu'))])


def react(r, source='kaedeharakazuha'):
    result = record_combat_events(r, [ReactionEvent(source_id=source, **SWIRL)])
    return apply_action_result(r, result), result


def own(result):
    return [e for e in result.applied_effects if e.effect_id.startswith('freedomsworn.')]


def state(r):
    return r.equipment_states.get(KAZUHA, EquipmentState()).effect(SOURCE)


def song(r, index):
    from gi_simulator.engine.effects import active_buffs
    return {b.name: b for b in active_buffs(r.party[index].buffs) if b.name.startswith('千年的大乐章')}


def test_registration_and_mechanisms():
    assert equipment_registration('weapon:freedomsworn').identity == 11503
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_parameters(refinement):
    r = request(refinement)
    static = next(b for b in collect_member_buffs(r, 0) if b.name == '苍古自由之誓')
    assert static.damage_bonus == pytest.approx((7.5 + 2.5 * refinement) / 100)
    r, _ = react(r)
    r, _ = react(expire_freedom(r, 'kaedeharakazuha', 'sigil'))
    buffs = song(r, 1)
    assert buffs['千年的大乐章·抗争之歌·攻击力'].attack_percent == pytest.approx((15 + 5 * refinement) / 100)
    damage = buffs['千年的大乐章·抗争之歌·增伤']
    assert damage.damage_bonus == pytest.approx((12 + 4 * refinement) / 100)
    assert damage.damage_types == ['normal', 'charged', 'plunge']


def test_two_sigils_trigger_song_then_cooldown():
    r, first = react(request())
    assert state(r).sigils == 1 and not state(r).sigil_ready and not own(first)
    r, blocked = react(r)
    assert state(r).sigils == 1 and not own(blocked)
    r, second = react(expire_freedom(r, 'kaedeharakazuha', 'sigil'))
    assert state(r).sigils == 0 and state(r).cooling
    assert {e.duration for e in own(second)} == {12} and len(own(second)) == 4
    assert ('freedom.cooldown', 20) in {(e.key, e.duration) for e in second.state_events}
    r, during = react(expire_freedom(r, 'kaedeharakazuha', 'sigil'))
    assert state(r).sigils == 0 and not own(during)
    r, _ = react(expire_freedom(expire_freedom(r, 'kaedeharakazuha', 'sigil'), 'kaedeharakazuha', 'cooldown'))
    assert state(r).sigils == 1


def test_only_holder_reactions_count():
    r, result = react(request(), source='xingqiu')
    assert state(r).sigils == 0 and not result.state_events


@pytest.mark.parametrize('ongoing,sigils', [(False, 1), (True, 0)])
def test_ongoing_burning_gives_no_sigil(ongoing, sigils):
    """gcsim 只在燃烧开始时发出 OnBurning：燃烧进行中的再次附着不给奋起之符。"""
    r = request()
    event = ReactionEvent(source_id='kaedeharakazuha', reaction='burning', elements=['pyro', 'dendro'], ongoing=ongoing)
    r = apply_action_result(r, record_combat_events(r, [event]))
    assert state(r).sigils == sigils


def test_same_type_millennial_effects_do_not_stack():
    party = ActionRequest(action=kazuha.cast_skill(), party=[
        PartyMember(character=load_character('kaedeharakazuha'), weapon=load_weapon('freedomsworn', refinement=1)),
        PartyMember(character=load_character('xingqiu'), weapon=load_weapon('freedomsworn', refinement=5))])
    for source in ('kaedeharakazuha', 'xingqiu'):
        party, _ = react(party, source)
        party = expire_freedom(party, source, 'sigil')
        party, _ = react(party, source)
    attack = [b for b in collect_member_buffs(party, 0) if b.name.endswith('攻击力') and b.name.startswith('千年')]
    assert len(attack) == 1 and attack[0].attack_percent == pytest.approx(.4)
    assert len([b for b in song(party, 0).values()]) == 2


def test_state_validation():
    with pytest.raises(ValueError):
        FreedomSwornState(sigils=2)
    with pytest.raises(ValueError):
        expire_freedom(request(), 'xingqiu', 'sigil')


def test_battle_song_from_swirls():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('kaedeharakazuha'), weapon=load_weapon('freedomsworn')),
               PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[Swap(actor='xingqiu'), ActionCommand(action='skill'),
                                   Swap(actor='kaedeharakazuha'), ActionCommand(action='skill'),
                                   ActionCommand(action='high_plunge'), Wait(frames=60)])], log_mode='full'))
    assert out.completed, out.error
    songs = [e for e in out.logs if e.kind == 'buff' and e.details['effect'] == 'freedomsworn.song_attack'
             and e.details['operation'] == 'refresh']
    assert len(songs) == 2  # 两名队员各一次
    final = out.final_state['equipment'][str(KAZUHA)]['effects'][SOURCE]
    assert final['cooling'] and final['sigils'] == 0
