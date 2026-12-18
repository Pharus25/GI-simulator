"""勇士之心：对生命值高于 50% 的敌人增伤；二件套由 ARTIFACT_RULES 收集。

没填敌人 ``hp`` 时由 ``BraveheartState.enemy_above_half_hp`` 显式声明（默认关闭）。填写 ``hp`` 后按剩余生命是否高于一半自动更新。
"""
from gi_simulator.models import Buff
from ...types import EquipmentEffect
from ...explanation import collected, observe
from .definition import SOURCE, DAMAGE_BONUS


def collect_passive_buffs(context):
    if not context.state.effect(SOURCE).enemy_above_half_hp:
        observe(SOURCE, 'enemy_above_half', owner_id=context.character.id, reason='enemy_hp_not_declared_above_half')
        return []
    return [collected(Buff(name='勇士之心·增伤', damage_bonus=DAMAGE_BONUS), SOURCE, 'enemy_above_half',
                      owner_id=context.character.id)]


class Braveheart(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)
