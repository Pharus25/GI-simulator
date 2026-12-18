"""染血的骑士道：四件套击败敌人后的重击增伤；二件套由 ARTIFACT_RULES 收集。

引擎不模拟敌人死亡（gcsim 默认同样不会触发），也不模拟体力；击败敌人由 ``BloodstainedChivalryState.enemy_defeated``
显式声明。gcsim 以伤害加成作用于重击（AttackTagExtra）。
"""
from gi_simulator.models import Buff
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import collected, observe
from .definition import SOURCE, CHARGED_BONUS


def collect_passive_buffs(context):
    if not context.state.effect(SOURCE).enemy_defeated:
        observe(SOURCE, 'charged_bonus', owner_id=context.character.id, reason='enemy_not_defeated')
        return []
    return [collected(Buff(name='染血的骑士道·重击', damage_bonus=CHARGED_BONUS, damage_types=['charged']), SOURCE,
                      'charged_bonus', owner_id=context.character.id)]


class Bloodstainedchivalry(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_enemy_defeat(self, context, request):
        if context.off_field:
            return EquipmentEffects()
        state = context.state.effect(SOURCE).model_copy(update={'enemy_defeated': True})
        return EquipmentEffects(state_changes=[StateChange(context.character.id, SOURCE, state)])
