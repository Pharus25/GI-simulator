"""息燧之笛 / 虹的行迹：在场施放元素战技时提升防御力 15 秒，再次施放刷新。"""
from gi_simulator.models import AppliedEffect, Buff
from ...common import cast_kind
from ...explanation import collected, effect_origin, explain, observe
from ...types import EquipmentEffect, EquipmentEffects
from ..builds import resolve_weapon_properties
from .definition import BUFF_DURATION, PASSIVE_NAMES, SOURCE


def on_skill_cast(context, request):
    identity = context.character.id
    weapon_key = context.weapon.key
    source = f'weapon:{weapon_key}'
    passive_name = PASSIVE_NAMES[weapon_key]
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    index = next(i for i, m in enumerate(request.party) if m.character.id == identity)
    if request.active_index != index:
        observe(source, 'skill_def', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    meta, _, _, (def_percent,) = resolve_weapon_properties(context.weapon)
    explain(source, 'skill_def', owner_id=identity, defense_percent=def_percent, duration=BUFF_DURATION)
    return EquipmentEffects(
        applied_effects=[
            AppliedEffect(
                origin=effect_origin(source, 'skill_def', identity),
                effect_id=f'{weapon_key}.def_percent',
                source_id=identity,
                target='member',
                target_index=index,
                duration=BUFF_DURATION,
                buff=collected(
                    Buff(name=f'{meta["name"]}·{passive_name}', defense_percent=def_percent),
                    source,
                    'skill_def',
                    owner_id=identity,
                ),
            )
        ]
    )


class FluteOfEzpitzal(EquipmentEffect):
    def on_cast(self, context, request):
        return on_skill_cast(context, request)
