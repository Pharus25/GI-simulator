"""装备的受击接口：受到伤害的倍率、装备产生的护盾，以及按所属地区计数。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, ShieldEvent, SkillAction,
                          calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.catalog.affiliations import association, is_liyue
from gi_simulator.equipment.types import EquipmentEffects
from gi_simulator.equipment.weapons.the_alley_flash.mechanics import TheAlleyFlash
from gi_simulator.extensions.registry import characters


def _member(key, weapon=None):
    return PartyMember(character=load_character(key), weapon=load_weapon(weapon) if weapon else None)


def _battle(**command):
    return simulate_battle(BattleRequest(party=[_member('keqing', 'thealleyflash')], log_mode='full', rotations=[
        Rotation(steps=[ActionCommand(action='normal', **command), ActionCommand(action='normal', **command)])]))


def test_incoming_damage_multiplier_scales_damage_taken_before_shields(monkeypatch):
    monkeypatch.setattr(TheAlleyFlash, 'incoming_damage_multiplier', lambda self, context, request: 1.5)
    request = ActionRequest(party=[_member('keqing', 'thealleyflash')], incoming_damage=1000,
                            action=SkillAction(character_id=10000042, character_key='keqing', key='normal_attack_1',
                                               level=1))
    result = calculate_action(request)
    assert result.incoming_damage_multiplier == pytest.approx(1.5)
    assert result.incoming_damage_after_reduction == pytest.approx(1500)
    # 不受击的动作不读取倍率。
    assert calculate_action(request.model_copy(update={'incoming_damage': None})).incoming_damage_multiplier == 1

    out = _battle(incoming_damage=1000)
    assert out.completed, out.error
    lost = [e.details['before'] - e.details['after'] for e in out.logs
            if e.kind == 'health' and e.details['reason'] == 'damage']
    assert lost == pytest.approx([1500, 1500])


def test_equipment_shield_is_registered_and_absorbs_the_next_hit(monkeypatch):
    def shield(self, context, request, events):
        if not any(e.reason == 'damage' for e in events):
            return EquipmentEffects()
        identity = context.character.id
        return EquipmentEffects(emitted_events=[ShieldEvent(
            source_id=identity, target_id=identity, protects='target', key='weapon:test', absorption=5000, duration=10)])

    monkeypatch.setattr(TheAlleyFlash, 'on_health_events', shield)
    out = _battle(incoming_damage=1000)
    assert out.completed, out.error
    assert [e.details['absorption'] for e in out.logs if e.kind == 'shield'] == [5000]
    assert [e.details['current_hp'] for e in out.logs if e.kind == 'shield_damage'] == pytest.approx([4000])
    assert sum(e.kind == 'health' and e.details['reason'] == 'damage' for e in out.logs) == 1


def test_association_and_liyue():
    ids = {key: registration.character_id for key, registration in characters().items()}
    assert [is_liyue(ids[key]) for key in ('keqing', 'zhongli', 'zibai', 'fischl', 'mavuika', 'travelergeo')] == [
        True, True, True, False, False, False]
    assert association(ids['mavuika']) == 'ASSOC_NATLAN'
    assert association(load_character('charlotte')) == 'ASSOC_FONTAINE'
    assert association(1) is None
