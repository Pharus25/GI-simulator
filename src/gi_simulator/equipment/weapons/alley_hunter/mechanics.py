"""暗巷猎手：按层数实时提升造成的所有伤害；只读查询。"""
from gi_simulator.models import Buff
from ...explanation import collected
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    stacks = context.state.effect(SOURCE).stacks
    if not stacks:
        return []
    meta, _, _, (per_stack, _, _) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}×{stacks}',
            damage_bonus=per_stack * stacks,
        ),
        SOURCE, 'damage', owner_id=context.character.id,
    )]


class AlleyHunter(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)
