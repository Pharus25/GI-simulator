"""且住亭御咄：在场施放元素战技时提升攻击力 10 秒，再次施放刷新。"""
from gi_simulator.models import AppliedEffect, Buff
from ...common import cast_kind
from ...explanation import collected, effect_origin, explain, observe
from ...types import EquipmentEffect, EquipmentEffects
from ..builds import resolve_weapon_properties
from .definition import BUFF_DURATION, PASSIVE_NAME, SOURCE


def on_skill_cast(context, request):
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    index = next(i for i, m in enumerate(request.party) if m.character.id == identity)
    if request.active_index != index:
        observe(SOURCE, 'skill_atk', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    meta, _, _, (atk_percent,) = resolve_weapon_properties(context.weapon)
    explain(SOURCE, 'skill_atk', owner_id=identity, attack_percent=atk_percent, duration=BUFF_DURATION)
    return EquipmentEffects(
        applied_effects=[
            AppliedEffect(
                origin=effect_origin(SOURCE, 'skill_atk', identity),
                effect_id='tamayurateinoohanashi.attack_percent',
                source_id=identity,
                target='member',
                target_index=index,
                duration=BUFF_DURATION,
                buff=collected(
                    Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=atk_percent),
                    SOURCE,
                    'skill_atk',
                    owner_id=identity,
                ),
            )
        ]
    )


class TamayurateiNoOhanashi(EquipmentEffect):
    def on_cast(self, context, request):
        return on_skill_cast(context, request)
