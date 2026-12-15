"""破魔之弓：普攻/重击伤害提升，满元素能量时翻倍（命中时实时读取）。"""
from gi_simulator.extensions.registry import character_registration
from gi_simulator.models import Buff
from ...common import current_energy
from ...explanation import collected, observe
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import PASSIVE_NAME, SOURCE


def _energy_is_full(context):
    identity = context.character.id
    try:
        registration = character_registration(identity)
    except ValueError:
        registration = None
    if registration is not None and registration.energy_resource == 'none':
        observe(SOURCE, 'damage_bonus', owner_id=identity, reason='energy_resource_none')
        return False
    maximum = registration.energy_max if registration is not None else None
    if not maximum:
        observe(SOURCE, 'damage_bonus', owner_id=identity, reason='energy_max_unknown')
        return False
    if context.state.energy is None:
        observe(SOURCE, 'damage_bonus', owner_id=identity, reason='energy_not_provided')
        return False
    return current_energy(context.character, context.state) >= maximum


def collect_passive_buffs(context):
    meta, _, _, (normal_bonus, charged_bonus) = resolve_weapon_properties(context.weapon)
    scale = 2 if _energy_is_full(context) else 1
    identity = context.character.id
    return [
        collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}',
                damage_bonus=normal_bonus * scale,
                damage_types=['normal'],
            ),
            SOURCE, 'damage_bonus', owner_id=identity,
        ),
        collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}',
                damage_bonus=charged_bonus * scale,
                damage_types=['charged'],
            ),
            SOURCE, 'damage_bonus', owner_id=identity,
        ),
    ]


class Hamayumi(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)
