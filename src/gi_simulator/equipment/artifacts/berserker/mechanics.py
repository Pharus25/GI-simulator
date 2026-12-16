"""战狂：生命值低于 70% 时暴击率额外提升；二件套由 ARTIFACT_RULES 收集。"""
from gi_simulator.models import Buff
from ...explanation import collected, observe
from ...types import EquipmentEffect
from .definition import SOURCE, LOW_HP_CRIT_RATE, HP_RATIO_THRESHOLD


def collect_low_hp_buffs(context, request):
    identity = context.character.id
    health = request.health_states.get(identity)
    ratio = 1.0 if health is None else health.current / health.maximum
    if ratio >= HP_RATIO_THRESHOLD:
        observe(SOURCE, 'low_hp_crit_rate', owner_id=identity, reason='hp_ratio_not_below_70')
        return []
    return [collected(Buff(name='战狂·暴击率', crit_rate=LOW_HP_CRIT_RATE), SOURCE, 'low_hp_crit_rate',
                      owner_id=identity)]


class Berserker(EquipmentEffect):
    """读取当前生命值需要队伍请求，因此在 party_buffs 中只给装备者自己。"""

    def party_buffs(self, context, request, index):
        if request.party[index].character.id != context.character.id:
            return []
        return collect_low_hp_buffs(context, request)
