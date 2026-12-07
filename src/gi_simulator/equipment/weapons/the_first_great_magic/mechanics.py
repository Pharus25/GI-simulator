"""最初的大魔术：常驻重击增伤与按队伍同元素人数计层的攻击力加成（只读查询，无状态）。"""
from gi_simulator.models import Buff
from ...types import EquipmentEffect
from ...explanation import collected
from ..builds import resolve_weapon_properties
from .definition import GIMMICK_NAME, MAX_STACKS, SOURCE


def collect_passive_buffs(context):
    meta, _, _, (charged_bonus, *_rest) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=meta['name'], damage_bonus=charged_bonus, damage_types=['charged']),
        SOURCE,
        'charged',
        owner_id=context.character.id,
    )]


def party_gimmick_buffs(context, request, index):
    holder = context.character
    owner = holder.id
    if request.party[index].character.id != owner:
        return []
    same = min(MAX_STACKS, sum(m.character.element == holder.element for m in request.party))
    if same <= 0:
        return []
    meta, _, _, (_, atk1, atk2, atk3, *_spd) = resolve_weapon_properties(context.weapon)
    atk_bonus = (atk1, atk2, atk3)[same - 1]
    return [collected(
        Buff(name=f'{meta["name"]}·{GIMMICK_NAME}×{same}', attack_percent=atk_bonus),
        SOURCE,
        'gimmick',
        owner_id=owner,
    )]


class TheFirstGreatMagic(EquipmentEffect):
    """常驻重击增伤与按队伍同元素人数计层的攻击力加成。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def party_buffs(self, context, request, index):
        return party_gimmick_buffs(context, request, index)
