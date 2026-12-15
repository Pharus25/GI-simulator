"""烈阳之嗣：阳炎矢物理伤害、灼心状态构造与重击增伤查询。"""
from enka.enums.gi import Element
from gi_simulator.models import AppliedEffect, Buff, Skill
from ...explanation import collected, effect_origin, observe
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import ARROW_NAME, DEBUFF_DURATION, DEBUFF_EFFECT_ID, DEBUFF_NAME, SOURCE


def sunfire_arrow_damage(weapon):
    """阳炎矢物理伤害：武器伤害（无元素附着，不吃重击等技能类型加成）。"""
    meta, _, _, (arrow_mult, _) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{ARROW_NAME}', multiplier=arrow_mult, element=Element.NONE)


def heartsearer_effect(weapon, identity):
    """阳炎矢命中敌人后施加的 10 秒灼心标记。"""
    meta, _, _, _ = resolve_weapon_properties(weapon)
    return AppliedEffect(
        effect_id=DEBUFF_EFFECT_ID,
        source_id=identity,
        target='enemy',
        duration=DEBUFF_DURATION,
        origin=effect_origin(SOURCE, 'heartsearer', identity),
        buff=Buff(name=f'{meta["name"]}·{DEBUFF_NAME}'),
    )


def hit_buffs(context, request, skill, hit_context):
    if skill.damage_type != 'charged':
        return []
    identity = context.character.id
    if not any(isinstance(e, AppliedEffect) and e.effect_id == DEBUFF_EFFECT_ID for e in request.enemy_buffs):
        observe(SOURCE, 'heartsearer', owner_id=identity, reason='target_not_heartsearer')
        return []
    meta, _, _, (_, charged_bonus) = resolve_weapon_properties(context.weapon)
    return [
        collected(
            Buff(
                name=f'{meta["name"]}·{DEBUFF_NAME}',
                damage_bonus=charged_bonus,
                damage_types=['charged'],
            ),
            SOURCE,
            'heartsearer',
            owner_id=identity,
        )
    ]


class ScionOfTheBlazingSun(EquipmentEffect):
    def hit_buffs(self, context, request, skill, hit_context):
        return hit_buffs(context, request, skill, hit_context)
