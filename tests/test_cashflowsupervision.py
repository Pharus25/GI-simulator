"""金流监督：精炼参数、生命值变化叠层（任意扣血 / 有效治疗、在场、0.3 秒间隔）、普攻 / 重击 / 星超导增伤、到期与攻击速度。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot, resolve_member_stats
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.cashflow_supervision.battle import attack_speed
from gi_simulator.equipment.weapons.cashflow_supervision.mechanics import (CashflowSupervision, expire_cashflow,
                                                                           gain_stack, stellar_modifiers)
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.health import HealthEvent, HealthState
from gi_simulator.skills.neuvillette import actions as nv
from gi_simulator.skills.neuvillette.models import NeuvilletteState

NEUVILLETTE = 10000087
XINGQIU = 10000025
SOURCE = 'weapon:cashflowsupervision'


def request(refinement=1, *, active=0):
    r = ActionRequest(action=nv.cast_drain(), active_index=active, party=[
        PartyMember(character=load_character('neuvillette'), weapon=load_weapon('cashflowsupervision', refinement=refinement)),
        PartyMember(character=load_character('xingqiu'))])
    for i, m in enumerate(r.party):
        hp = resolve_member_stats(r, i)['hp']
        r.health_states[m.character.id] = HealthState(current=hp, maximum=hp)
    r.character_states[NEUVILLETTE] = NeuvilletteState()
    r.equipment_states[NEUVILLETTE] = EquipmentState(energy=60)
    return r


def step(r, action):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def tide(r, damage_type):
    snapshot = resolve_member_snapshot(r, 0, damage_type=damage_type)
    return sum(b.damage_bonus for b in snapshot.buffs if b.name.startswith('金流监督·'))


def state(r):
    return r.equipment_states[NEUVILLETTE].effect(SOURCE)


def with_stacks(r, stacks):
    r = r.model_copy(deep=True)
    state(r).stacks = stacks
    return r


class Context:
    def __init__(self, r):
        self.character = r.party[0].character
        self.weapon = r.party[0].weapon
        self.state = r.equipment_states[NEUVILLETTE]


def event(source, before, after, target=NEUVILLETTE):
    return HealthEvent(target_id=target, source_id=source, reason='test', before=before, after=after, maximum=1000,
                       theoretical=0, effective=0)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 14513
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_tiers(refinement):
    r = request(refinement)
    atk = next(b for b in resolve_member_snapshot(r, 0).buffs if b.name == '金流监督')
    assert atk.attack_percent == pytest.approx((12 + 4 * refinement) / 100)
    assert tide(r, 'normal') == 0
    r = with_stacks(r, 2)
    assert tide(r, 'normal') == pytest.approx(2 * (12 + 4 * refinement) / 100)
    assert tide(r, 'charged') == pytest.approx(2 * (10.5 + 3.5 * refinement) / 100)
    assert tide(r, 'skill') == 0


def test_self_drain_stacks_and_interval():
    r, _ = step(request(), nv.cast_drain())
    assert state(r).stacks == 1 and not state(r).ready
    # 0.3 秒间隔中再次扣血不叠层。
    r, _ = step(r, nv.cast_drain())
    assert state(r).stacks == 1
    r = expire_cashflow(r, 'neuvillette', 'icd')
    r, _ = step(r, nv.cast_drain())
    assert state(r).stacks == 2
    for _ in range(3):
        r = expire_cashflow(r, 'neuvillette', 'icd')
        r, _ = step(r, nv.cast_drain())
    assert state(r).stacks == 3
    r = expire_cashflow(r, 'neuvillette', 'stacks')
    assert state(r).stacks == 0 and not state(r).ready


def test_trigger_conditions():
    r = request()
    ctx = Context(r)
    assert gain_stack(ctx, r, [event(NEUVILLETTE, 1000, 900)]).state_changes  # 自身扣血
    assert gain_stack(ctx, r, [event(XINGQIU, 800, 900)]).state_changes       # 任意来源的有效治疗
    assert gain_stack(ctx, r, [event(XINGQIU, 1000, 900)]).state_changes      # 他人造成的扣血（如芙宁娜，gcsim）
    assert not gain_stack(ctx, r, [event(XINGQIU, 1000, 1000)]).state_changes  # 溢出治疗
    assert not gain_stack(ctx, r, [event(NEUVILLETTE, 1000, 900, target=XINGQIU)]).state_changes
    off = request(active=1)
    assert not gain_stack(Context(off), off, [event(NEUVILLETTE, 1000, 900)]).state_changes


def test_stellar_conduct_modifier():
    r = with_stacks(request(), 3)

    class Damage:
        reaction = Reaction.STELLAR_CONDUCT
    modifiers = stellar_modifiers(Context(r), r, Damage())[NEUVILLETTE]
    assert modifiers[0].damage_bonus == pytest.approx(3 * 14 / 100)
    Damage.reaction = Reaction.STELLAR_SWIRL
    assert stellar_modifiers(Context(r), r, Damage()) == {}
    assert isinstance(resolve(equipment_registration(SOURCE).effect_loader)(), CashflowSupervision)


def test_battle_stacks_expire_and_attack_speed():
    party = [PartyMember(character=load_character('neuvillette'), weapon=load_weapon('cashflowsupervision')),
             PartyMember(character=load_character('xingqiu'))]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=[
        ActionCommand(action='charged_attack'), Wait(frames=400)])], log_mode='full'))
    assert out.completed, out.error
    stacks = [e for e in out.logs if e.kind == 'state' and e.details['key'] == 'cashflow.stacks']
    expiries = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'cashflow.stacks']
    # 衡平推裁持续扣血：每 0.3 秒一层，共用 4 秒持续时间，最后一次刷新后 240 帧清零。
    assert len(stacks) >= 3 and expiries == [stacks[-1].frame + 240]
    assert out.final_state['equipment'][str(NEUVILLETTE)]['effects'][SOURCE]['stacks'] == 0


def test_attack_speed_needs_three_stacks_and_ongoing_normal():
    class Foreground:
        actor, key, start, end = NEUVILLETTE, 'normal_attack_1', 0, 30

    class Ctx:
        owner = active_id = NEUVILLETTE
        frame = 10
        foreground = Foreground

        def __init__(self, stacks):
            self.member = request().party[0]
            self._state = with_stacks(request(), stacks).equipment_states[NEUVILLETTE].effect(SOURCE)

        def equipment_state(self):
            return self._state
    assert attack_speed(Ctx(3)) == pytest.approx(.08)
    assert attack_speed(Ctx(2)) == 0
    # gcsim 的动画在 TimePassed > AnimationLength 时才结束：动画结束帧当帧仍处于普通攻击状态，下一帧起为空闲。
    last = Ctx(3)
    last.frame = 30
    assert attack_speed(last) == pytest.approx(.08)
    idle = Ctx(3)
    idle.frame = 31
    assert attack_speed(idle) == 0


def test_battle_three_stacks_shorten_chained_normal_attacks():
    def starts(stacks):
        party = [PartyMember(character=load_character('neuvillette'), weapon=load_weapon('cashflowsupervision')),
                 PartyMember(character=load_character('xingqiu'))]
        out = simulate_battle(BattleRequest(party=party, equipment_states={'neuvillette': {
            'energy': 60, 'effects': {SOURCE: {'stacks': stacks}}}}, log_mode='full',
            rotations=[Rotation(steps=[ActionCommand(action=f'normal_attack_{i}') for i in (1, 2, 3)])]))
        assert out.completed, out.error
        return [e.frame for e in out.logs if e.kind == 'action_start' and not e.details['background']]
    plain, fast = starts(0), starts(3)
    # 第一段不在普攻状态中开始，不受影响；第二段在第一段动画中开始，衔接帧按 8% 攻速缩短（gcsim 取整方式）。
    assert fast[1] == plain[1] and fast[2] < plain[2]
    assert plain[2] - plain[1] - (fast[2] - fast[1]) == int((plain[2] - plain[1]) * .08)
