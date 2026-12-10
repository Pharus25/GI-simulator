"""试作金珀：施放元素爆发后的回能与全队治疗；返回描述，不修改调用方状态。"""
from gi_simulator.models.actions import ActionEffects, HealingEffect
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import EnergyEvent
from gi_simulator.models.healing import Healing
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import SOURCE


def tick_effects(request, source_id):
    """一次回能与治疗：返回以装备者为施放者结算的 ActionEffects（显式接口由调用方按每两秒结算）。"""
    member = next(m for m in request.party if m.character.id == source_id)
    meta, _, _, (energy, percent) = resolve_weapon_properties(member.weapon)
    return ActionEffects(
        energy_events=[EnergyEvent(kind='direct_energy', source_id=source_id, target_id=source_id, amount=energy,
                                   reason=meta['name'])],
        healings=[HealingEffect(scaling_owner='target', target='party',
                                healing=Healing(name=meta['name'], scaling_stat=ScalingStat.HP, multiplier=percent))])


class PrototypeAmber(EquipmentEffect):
    """规则由按帧适配器在施放爆发后安排；显式接口使用 ``tick_effects``。"""
