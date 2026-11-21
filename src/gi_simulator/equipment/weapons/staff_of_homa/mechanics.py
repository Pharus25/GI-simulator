"""护摩之杖：生命值提升与按生命值上限的攻击力；只读查询。

攻击力按不含换算结果的生命值上限计算（gcsim 的 Extra 属性）。未提供生命状态时按满血处理；
描述为“低于 50%”，gcsim 按不高于 50% 判定，这里沿用 gcsim。
"""
from gi_simulator.models import Buff
from gi_simulator.models.buffs import StatConversion
from ..builds import resolve_weapon_properties
from ...types import EquipmentEffect
from ...explanation import collected
from .definition import SOURCE, LOW_HP


def homa_buffs(context, request):
    meta, _, _, (hp, attack, low) = resolve_weapon_properties(context.weapon)
    health = request.health_states.get(context.character.id)
    ratio = attack + (low if health is not None and health.current <= health.maximum * LOW_HP / 100 else 0)
    return [collected(Buff(name=meta['name'], hp_percent=hp, conversions=[
        StatConversion(source='hp', target='flat_attack', ratio=ratio / 100)]), SOURCE, 'hp',
        owner_id=context.character.id)]


class StaffOfHoma(EquipmentEffect):
    def party_buffs(self, context, request, index):
        if request.party[index].character.id != context.character.id:
            return []
        return homa_buffs(context, request)
