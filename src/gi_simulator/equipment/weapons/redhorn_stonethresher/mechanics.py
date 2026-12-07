"""赤角石溃杵：防御力常驻提升，普通攻击与重击按防御力追加基础伤害。"""
from gi_simulator.models import Buff
from gi_simulator.models.trace import BuffUsage
from ...types import EquipmentEffect, HitModifier
from ...explanation import explain, collected, effect_origin
from ..builds import resolve_weapon_properties
from .definition import SOURCE, PASSIVE_NAME, DAMAGE_TYPES


def holder_index(context, request):
    return next(i for i, m in enumerate(request.party) if m.character.id == context.character.id)


def collect_passive_buffs(context):
    meta, _, _, (defense_percent, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], defense_percent=defense_percent), SOURCE, 'defense',
                      owner_id=context.character.id)]


def normal_charged_hit(context, request, skill, hit_context):
    """装备者的普通攻击与重击命中：按命中时防御力追加基础伤害（gcsim 同）。"""
    from gi_simulator.engine.member_stats import resolve_member_stats
    index = holder_index(context, request)
    if request.caster_index != index or skill.damage_type not in DAMAGE_TYPES or not hit_context.hit:
        return None
    _, _, _, (_, ratio) = resolve_weapon_properties(context.weapon)
    addition = ratio / 100 * resolve_member_stats(request, index)['defense']
    identity = context.character.id
    explain(SOURCE, 'normal_charged_damage', owner_id=identity, addition=addition)
    usage = BuffUsage(
        name=f'赤角石溃杵·{PASSIVE_NAME}',
        origin=effect_origin(SOURCE, 'normal_charged_damage', identity),
        recipient_id=identity,
        values={'additive_base_damage': addition},
        category='modifier',
    )
    return HitModifier(additive_base_damage=addition, usages=[usage])


class RedhornStonethresher(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def party_hit(self, context, request, skill, hit_context):
        return normal_charged_hit(context, request, skill, hit_context)
