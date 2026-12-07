"""松籁响起之时：精炼参数、攻击力提升、低语之符（0.3 秒限频、4 枚触发全队攻速与攻击力、20 秒冷却）与互斥。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.song_of_broken_pines.mechanics import expire_pines
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.eula import actions as eula

EULA = 10000051
SOURCE = 'weapon:songofbrokenpines'


def request(refinement=1):
    return ActionRequest(action=eula.cast_normal_attack(1), party=[
        PartyMember(character=load_character('eula'), weapon=load_weapon('songofbrokenpines', refinement=refinement)),
        PartyMember(character=load_character('bennett'))])


def step(r, action, active=0):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': active})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.equipment_states.get(EULA, EquipmentState()).effect(SOURCE)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 12503
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_tiers_and_sigil_flow(refinement):
    atk_pct = (12 + 4 * refinement) / 100
    song_atk = (15 + 5 * refinement) / 100
    r = request(refinement)
    buffs = resolve_member_snapshot(r, 0).buffs
    assert sum(b.attack_percent for b in buffs if b.name == '松籁响起之时') == pytest.approx(atk_pct)

    # 连续普攻 4 次（每次跳过 0.3s 限频），第 4 次触发揭旗之歌。
    for i in range(3):
        r, _ = step(r, eula.cast_normal_attack(1))
        assert state(r).sigils == i + 1 and not state(r).sigil_ready
        # 限频内再次普攻不叠符。
        r, _ = step(r, eula.cast_normal_attack(2))
        assert state(r).sigils == i + 1
        r = expire_pines(r, 'eula', 'sigil')

    r, _ = step(r, eula.cast_normal_attack(1))
    assert state(r).sigils == 0 and state(r).cooling and state(r).song_active
    for idx in range(2):
        team_buffs = resolve_member_snapshot(r, idx).buffs
        assert any(b.name == '千年的大乐章·揭旗之歌·攻击力' and b.attack_percent == pytest.approx(song_atk)
                   for b in team_buffs)

    r = expire_pines(r, 'eula', 'song')
    assert not state(r).song_active
    r = expire_pines(r, 'eula', 'cooldown')
    assert not state(r).cooling


def test_millennial_attack_buff_does_not_stack_with_freedom_sworn():
    # R1 松籁 (+20%) 与 R5 苍古 (+40%) 同队时互斥，取较强者。
    r = ActionRequest(action=eula.cast_normal_attack(1), party=[
        PartyMember(character=load_character('eula'), weapon=load_weapon('songofbrokenpines', refinement=1)),
        PartyMember(character=load_character('kaedeharakazuha'), weapon=load_weapon('freedomsworn', refinement=5)),
    ])
    for _ in range(4):
        r, _ = step(r, eula.cast_normal_attack(1))
        r = expire_pines(r, 'eula', 'sigil')
    from gi_simulator.equipment.weapons.freedom_sworn.mechanics import song_effects
    from gi_simulator.engine.effects import apply_effects
    # 模拟苍古 R5 施加抗争之歌（+40% 攻击力）。
    r = apply_effects(r, song_effects(
        type('Ctx', (), {'character': r.party[1].character, 'weapon': r.party[1].weapon})(), r
    ))
    millennial_atk = [b for b in resolve_member_snapshot(r, 0).buffs if '千年的大乐章' in b.name and b.attack_percent]
    assert len(millennial_atk) == 1
    assert millennial_atk[0].attack_percent == pytest.approx(0.40)


def test_battle_attack_speed_and_expiry():
    party = [PartyMember(character=load_character('eula'), weapon=load_weapon('songofbrokenpines')),
             PartyMember(character=load_character('bennett'))]
    steps = [ActionCommand(action='normal')] * 6 + [Wait(frames=1260)]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert out.completed, out.error
    songs = [e.frame for e in out.logs if e.kind == 'state' and e.details['key'] == 'songofbrokenpines.song']
    expiries = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'songofbrokenpines.song']
    assert len(songs) == 1 and expiries == [songs[0] + 720]


def test_battle_attack_speed_only_during_normal_attack_state():
    # 揭旗之歌期间，gcsim 只在普通攻击状态中计入攻速：冲刺后的首段普攻不加速，在首段动画内开始的第二段起加速。
    def normal_starts(weapon):
        party = [PartyMember(character=load_character('eula'), weapon=load_weapon(weapon)),
                 PartyMember(character=load_character('bennett'))]
        steps = [ActionCommand(action='normal')] * 6 + [ActionCommand(action='dash')] + \
            [ActionCommand(action='normal')] * 3 + [Wait(frames=60)]
        out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
        assert out.completed, out.error
        dash = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'dash')
        return [e.frame for e in out.logs if e.kind == 'action_start' and e.frame > dash
                and e.details['action'].startswith('normal_attack_')]
    pines, plain = normal_starts('songofbrokenpines'), normal_starts('wolfsgravestone')
    assert pines[1] - pines[0] == plain[1] - plain[0]
    assert pines[2] - pines[1] < plain[2] - plain[1]
