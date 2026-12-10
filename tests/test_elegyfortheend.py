"""终末嗟叹之诗：精炼精通、前后台战技/爆发叠符、0.2 秒限频、4 枚触发全队增益、20 秒冷却与互斥。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.catalog.references import resolve_character_id
from gi_simulator.engine.effects import apply_effects
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.elegy_for_the_end.mechanics import expire_elegy
from gi_simulator.equipment.weapons.freedom_sworn.mechanics import song_effects as freedom_song_effects
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.fischl import actions as fischl
from gi_simulator.skills.venti import actions as venti

VENTI = resolve_character_id('venti')
FISCHL = resolve_character_id('fischl')
SOURCE = 'weapon:elegyfortheend'


def request(refinement=1):
    return ActionRequest(action=venti.skill(10), party=[
        PartyMember(character=load_character('venti'), weapon=load_weapon('elegyfortheend', refinement=refinement)),
        PartyMember(character=load_character('fischl'), weapon=load_weapon('elegyfortheend', refinement=refinement)),
    ])


def step(r, action, *, caster=0, active=0, hit=True):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster, 'active_index': active, 'hit': hit})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r, char_id=VENTI):
    return r.equipment_states.get(char_id, EquipmentState()).effect(SOURCE)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 15503
    for refinement in range(1, 6):
        load_weapon('elegyfortheend', refinement=refinement)
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_tiers_sigil_flow_and_off_field(refinement):
    em = 45 + 15 * refinement
    song_em = 75 + 25 * refinement
    song_atk = (15 + 5 * refinement) / 100

    r = request(refinement)
    buffs = resolve_member_snapshot(r, 0).buffs
    assert sum(b.elemental_mastery for b in buffs if b.name == '终末嗟叹之诗') == pytest.approx(em)

    # 普攻与未命中不叠符
    r, _ = step(r, venti.DEFINITION.action('normal_attack_1', 10))
    assert state(r).sigils == 0
    r, _ = step(r, venti.skill(10), hit=False)
    assert state(r).sigils == 0

    # 后台战技命中也可叠符；0.2 秒限频内不重复叠符；另一持有者状态隔离
    for i in range(3):
        r, _ = step(r, venti.skill(10), active=1)
        assert state(r).sigils == i + 1 and not state(r).sigil_ready
        assert state(r, FISCHL).sigils == 0
        r, _ = step(r, venti.skill(10), active=1)
        assert state(r).sigils == i + 1
        r = expire_elegy(r, 'venti', 'sigil')

    # 第 4 枚消耗全部符并触发全队 12 秒别离之歌，进入 20 秒冷却
    r, _ = step(r, venti.DEFINITION.action('burst_dot', 10), active=1)
    assert state(r).sigils == 0 and state(r).cooling
    for idx in range(2):
        team_buffs = resolve_member_snapshot(r, idx).buffs
        assert any(b.name == '千年的大乐章·别离之歌·元素精通' and b.elemental_mastery == pytest.approx(song_em)
                   for b in team_buffs)
        assert any(b.name == '千年的大乐章·别离之歌·攻击力' and b.attack_percent == pytest.approx(song_atk)
                   for b in team_buffs)

    # 冷却中不叠符，冷却结束后可再次叠符
    r = expire_elegy(r, 'venti', 'sigil')
    r, _ = step(r, venti.skill(10))
    assert state(r).sigils == 0
    r = expire_elegy(r, 'venti', 'cooldown')
    assert not state(r).cooling
    r, _ = step(r, venti.skill(10))
    assert state(r).sigils == 1


def test_millennial_attack_buff_does_not_stack_with_freedom_sworn():
    r = ActionRequest(action=venti.skill(10), party=[
        PartyMember(character=load_character('venti'), weapon=load_weapon('elegyfortheend', refinement=1)),
        PartyMember(character=load_character('kaedeharakazuha'), weapon=load_weapon('freedomsworn', refinement=5)),
    ])
    for _ in range(4):
        r, _ = step(r, venti.skill(10))
        r = expire_elegy(r, 'venti', 'sigil')
    r = apply_effects(r, freedom_song_effects(
        type('Ctx', (), {'character': r.party[1].character, 'weapon': r.party[1].weapon})(), r,
    ))
    millennial_atk = [b for b in resolve_member_snapshot(r, 0).buffs if '千年的大乐章' in b.name and b.attack_percent]
    assert len(millennial_atk) == 1
    assert millennial_atk[0].attack_percent == pytest.approx(0.40)


def test_battle_off_field_trigger_and_cooldown():
    party = [
        PartyMember(character=load_character('venti'), weapon=load_weapon('elegyfortheend')),
        PartyMember(character=load_character('fischl')),
    ]
    steps = [
        ActionCommand(actor='venti', action='burst'),
        Swap(actor='fischl'),
        ActionCommand(actor='fischl', action='skill'),
        Wait(frames=300),
    ]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert out.completed, out.error
    cds = [e.frame for e in out.logs if e.kind == 'state' and e.details['key'] == 'elegyfortheend.cooldown']
    assert len(cds) == 1
