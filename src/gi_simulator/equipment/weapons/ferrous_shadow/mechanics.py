"""铁影阔剑：生命值低于阈值时实时提高重击伤害（「不会轻易被打断」不模拟）。"""
from gi_simulator.models import Buff
from ...explanation import collected, observe
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import PASSIVE_NAME, SOURCE


def hit_charged_damage_bonus(context, request, skill, hit_context):
    if skill.damage_type != 'charged':
        return []
    identity = context.character.id
    meta, _, _, (hp_threshold_pct, charged_dmg_bonus) = resolve_weapon_properties(context.weapon)
    health = request.health_states.get(identity)
    ratio = 1.0 if health is None else health.current / health.maximum
    # 本地描述为「生命值低于 {0}」，按 < 判断；gcsim 为 ratio <= hpCheck。
    if ratio >= hp_threshold_pct / 100:
        observe(SOURCE, 'charged_damage_bonus', owner_id=identity, reason='hp_not_below_threshold', ratio=ratio)
        return []
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}',
            damage_bonus=charged_dmg_bonus,
            damage_types=['charged'],
        ),
        SOURCE,
        'charged_damage_bonus',
        owner_id=identity,
    )]


class FerrousShadow(EquipmentEffect):
    """命中时按当前生命值比例实时提供重击增伤。"""

    def hit_buffs(self, context, request, skill, hit_context):
        return hit_charged_damage_bonus(context, request, skill, hit_context)
