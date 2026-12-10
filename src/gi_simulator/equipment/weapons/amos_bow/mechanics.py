"""阿莫斯之弓：普攻与重击增伤，按箭矢飞行时间叠层；只读查询。

本模拟没有箭矢飞行距离；飞行时间取 definition 中的组件表（与 gcsim 的命中延迟一致）。
"""
from gi_simulator.models import Buff
from ..builds import resolve_weapon_properties
from ...types import EquipmentEffect
from ...explanation import collected
from .definition import SOURCE, MAX_STACKS, STACK_SECONDS, DEFAULT_TRAVEL_FRAMES, TRAVEL_FRAMES


def travel_frames(skill):
    source = skill.source
    if source is None:
        return DEFAULT_TRAVEL_FRAMES
    return TRAVEL_FRAMES.get((source.character_id, source.key), DEFAULT_TRAVEL_FRAMES)


def hit_buffs(context, request, skill, hit_context):
    if skill.damage_type not in ('normal', 'charged'):
        return []
    meta, _, _, (bonus, per_stack) = resolve_weapon_properties(context.weapon)
    stacks = min(MAX_STACKS, int(travel_frames(skill) / 60 / STACK_SECONDS + 1e-9))
    return [collected(Buff(name=f'{meta["name"]}·{stacks}层', damage_bonus=bonus + per_stack * stacks,
                           damage_types=[skill.damage_type]), SOURCE, 'bonus', owner_id=context.character.id)]


class AmosBow(EquipmentEffect):
    def hit_buffs(self, context, request, skill, hit_context):
        return hit_buffs(context, request, skill, hit_context)
