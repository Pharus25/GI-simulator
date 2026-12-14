"""织月者的曙色：常驻元素爆发增伤，按装备者元素能量上限额外提升。"""
from gi_simulator.models import Buff
from ...explanation import collected, observe
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import ENERGY_TIER_HIGH, ENERGY_TIER_LOW, PASSIVE_NAME, SOURCE


def holder_energy_max(character):
    """装备者的元素能量上限；``energy_resource='none'`` 按 0 处理，未注册角色返回 None。"""
    from gi_simulator.extensions.registry import character_registration
    try:
        registration = character_registration(character.id)
    except ValueError:
        return None
    if registration.energy_resource == 'none':
        return 0
    return registration.energy_max


def collect_passive_buffs(context):
    meta, _, _, (base_bonus, bonus_60, bonus_40) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    energy_max = holder_energy_max(context.character)
    if energy_max is None:
        observe(SOURCE, 'burst_damage', owner_id=identity, reason='energy_max_unknown')
        extra = 0.0
    elif energy_max <= ENERGY_TIER_LOW:
        extra = bonus_40
    elif energy_max <= ENERGY_TIER_HIGH:
        extra = bonus_60
    else:
        extra = 0.0
    return [
        collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}',
                damage_bonus=base_bonus + extra,
                damage_types=['burst'],
            ),
            SOURCE,
            'burst_damage',
            owner_id=identity,
        )
    ]


class MoonweaversDawn(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)
