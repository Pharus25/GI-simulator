"""赦罪：精炼参数、生命之契增加时叠加死之契（共用 6 秒、至多三层）、增伤与到期。"""
import pytest

from gi_simulator import ActionRequest, PartyMember, load_character, load_weapon
from gi_simulator.engine.health import initialize_health, settle_health
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.weapons.absolution.battle import expire_state
from gi_simulator.equipment.weapons.absolution.definition import STACKS_KEY
from gi_simulator.equipment.weapons.absolution.mechanics import expire_absolution
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.health import HealthChange
from gi_simulator.skills.furina import actions as furina

FURINA = 10000089
BENNETT = 10000032
SOURCE = 'weapon:absolution'


def request(refinement=1, *, active=0):
    r = ActionRequest(action=furina.cast_skill(), active_index=active, party=[
        PartyMember(character=load_character('furina'), weapon=load_weapon('absolution', refinement=refinement)),
        PartyMember(character=load_character('bennett'))])
    return initialize_health(r)


def settle(r, *changes):
    r = r.model_copy(deep=True)
    effects = ActionEffects()
    settle_health(r, list(changes), effects)
    return r, effects


def bond(amount, target=FURINA, source=FURINA):
    return HealthChange(target_id=target, source_id=source, amount=amount, reason='bond')


def stacks(r):
    return r.equipment_states[FURINA].effect(SOURCE).stacks


def bonus(r):
    return sum(b.damage_bonus for b in resolve_member_snapshot(r, 0).buffs if b.name.startswith('赦罪·'))


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 11515
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_tiers(refinement):
    r = request(refinement)
    crit = next(b for b in resolve_member_snapshot(r, 0).buffs if b.name == '赦罪')
    assert crit.crit_damage == pytest.approx((15 + 5 * refinement) / 100)
    assert bonus(r) == 0
    r, _ = settle(r, bond(100))
    assert stacks(r) == 1 and bonus(r) == pytest.approx((12 + 4 * refinement) / 100)


def test_bond_increase_stacks_and_refreshes():
    r, effects = settle(request(), bond(100))
    assert [(e.key, e.operation, e.duration) for e in effects.state_events] == [(STACKS_KEY, 'refresh', 6)]
    # 每次增加一层，无触发间隔；一批中的多次增加各计一层，至多三层。
    r, _ = settle(r, bond(50), bond(50))
    assert stacks(r) == 3
    r, _ = settle(r, bond(50))
    assert stacks(r) == 3 and bonus(r) == pytest.approx(.48)
    r = expire_absolution(r, 'furina')
    assert stacks(r) == 0


def test_non_triggers():
    # 生命之契减少（消耗或被治疗抵消）、他人的生命之契增加、普通生命值变化都不叠层；后台也能叠层（gcsim）。
    r, _ = settle(request(), bond(200))
    r = expire_absolution(r, 'furina')
    r, _ = settle(r, bond(-100))
    assert stacks(r) == 0
    r, _ = settle(r, HealthChange(target_id=FURINA, source_id=BENNETT, amount=50, reason='healing'))
    assert stacks(r) == 0
    r, _ = settle(r, bond(100, target=BENNETT, source=BENNETT))
    assert stacks(r) == 0
    off, _ = settle(request(active=1), bond(100))
    assert stacks(off) == 1


def test_battle_expiry_adapter():
    r, _ = settle(request(), bond(100))

    class Ctx:
        def equipment_state(self):
            return r.equipment_states[FURINA].effect(SOURCE)
    assert not expire_state(Ctx(), 'other.key', None)
    assert expire_state(Ctx(), STACKS_KEY, None) and stacks(r) == 0
