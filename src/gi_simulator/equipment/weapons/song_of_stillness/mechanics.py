"""静谧之曲：受治疗后造成的伤害提升 8 秒（满血与后台均触发）。"""
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.events import HealingResolvedEvent
from ...explanation import collected, effect_origin, explain
from ...types import EquipmentEffect, EquipmentEffects
from ..builds import resolve_weapon_properties
from .definition import BUFF_DURATION, EFFECT_ID, PASSIVE_NAME, SOURCE


def on_healing(context, request, event):
    if not isinstance(event, HealingResolvedEvent):
        return EquipmentEffects()
    identity = context.character.id
    if not any(h.target_id == identity for h in event.healings):
        return EquipmentEffects()
    index = next(i for i, m in enumerate(request.party) if m.character.id == identity)
    meta, _, _, (dmg_bonus,) = resolve_weapon_properties(context.weapon)
    explain(SOURCE, 'dmg_bonus', owner_id=identity, damage_bonus=dmg_bonus, duration=BUFF_DURATION)
    return EquipmentEffects(
        applied_effects=[
            AppliedEffect(
                origin=effect_origin(SOURCE, 'dmg_bonus', identity),
                effect_id=EFFECT_ID,
                source_id=identity,
                target='member',
                target_index=index,
                duration=BUFF_DURATION,
                buff=collected(
                    Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', damage_bonus=dmg_bonus),
                    SOURCE,
                    'dmg_bonus',
                    owner_id=identity,
                ),
            )
        ]
    )


class SongOfStillness(EquipmentEffect):
    def on_party_healing(self, context, request, event):
        return on_healing(context, request, event)
