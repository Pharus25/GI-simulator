"""浪影阔剑：装备者受到治疗后提升攻击力 8 秒（后台也可触发）。"""
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.events import HealingResolvedEvent
from ...explanation import collected, effect_origin, explain
from ...types import EquipmentEffect, EquipmentEffects
from ..builds import resolve_weapon_properties
from .definition import DURATION_SECONDS, PASSIVE_NAME, SOURCE


def on_healed(context, request, event):
    """响应队伍治疗结算事件；装备者作为受治疗目标时施加 8 秒攻击力加成。"""
    if not isinstance(event, HealingResolvedEvent):
        return EquipmentEffects()
    identity = context.character.id
    # gcsim 的 Heal 在满血溢出与治疗量为 0 时仍发出 OnHeal，且 tidalshadow 不检查 amount <= 0。
    if event.health_events is not None:
        healed = any(e.reason == 'healing' and e.target_id == identity for e in event.health_events)
    else:
        healed = any(h.target_id == identity for h in event.healings)
    if not healed:
        return EquipmentEffects()
    index = next(i for i, m in enumerate(request.party) if m.character.id == identity)
    meta, _, _, (atk_percent,) = resolve_weapon_properties(context.weapon)
    explain(SOURCE, 'atk_boost', owner_id=identity, attack_percent=atk_percent, duration=DURATION_SECONDS)
    return EquipmentEffects(
        applied_effects=[
            AppliedEffect(
                origin=effect_origin(SOURCE, 'atk_boost', identity),
                effect_id='tidalshadow.atk_boost',
                source_id=identity,
                target='member',
                target_index=index,
                duration=DURATION_SECONDS,
                buff=collected(
                    Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=atk_percent),
                    SOURCE,
                    'atk_boost',
                    owner_id=identity,
                ),
            )
        ]
    )


class TidalShadow(EquipmentEffect):
    """受到治疗后触发 8 秒攻击力提升（StatMod，不写 live）。"""

    def on_party_healing(self, context, request, event):
        return on_healed(context, request, event)
