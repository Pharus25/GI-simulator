"""天空之脊：常驻暴击率与真空刃伤害构造（按帧触发与攻速见 battle.py）。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff, Skill
from ...types import EquipmentEffect
from ...explanation import collected
from ..builds import resolve_weapon_properties
from .definition import BLADE_NAME, SOURCE


def collect_passive_buffs(context):
    meta, _, _, (crit, _, _, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], crit_rate=crit), SOURCE, 'crit', owner_id=context.character.id)]


def vacuum_blade_damage(weapon):
    """一次真空刃伤害：攻击力比例的物理伤害，不属于普攻或重击。"""
    meta, _, _, (_, _, _, ratio) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{BLADE_NAME}', multiplier=ratio, element=Element.NONE)


class SkywardSpine(EquipmentEffect):
    """只实现需要的阶段：collect_buffs 返回常驻暴击率。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)
