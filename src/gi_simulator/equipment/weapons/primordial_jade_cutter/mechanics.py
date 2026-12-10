"""磐岩结绿：生命值提升与按生命值上限的攻击力；只读查询。

攻击力按不含换算结果的生命值上限计算（``StatConversion``，对应 gcsim 读取 ``MaxHP()`` 的攻击力修正）。
"""
from gi_simulator.models import Buff
from gi_simulator.models.buffs import StatConversion
from ..builds import resolve_weapon_properties
from ...types import EquipmentEffect
from ...explanation import collected
from .definition import SOURCE


def collect_passive_buffs(context):
    meta, _, _, (hp, attack) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], hp_percent=hp, conversions=[
        StatConversion(source='hp', target='flat_attack', ratio=attack / 100)]), SOURCE, 'hp',
        owner_id=context.character.id)]


class PrimordialJadeCutter(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)
