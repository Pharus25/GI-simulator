"""冰风迷途的勇士：命中时按敌人冰元素/冻结状态提高暴击率；常驻二件套由 ARTIFACT_RULES 收集。"""
from gi_simulator.models import Buff
from ...types import EquipmentEffect
from ...explanation import collected, observe
from .definition import SOURCE, CRYO_CRIT_RATE, FROZEN_EXTRA_CRIT_RATE


def hit_crit_bonus(context, request, skill, hit_context):
    owner = context.character.id
    auras = hit_context.enemy_auras
    if auras is None:
        observe(SOURCE, 'cryo_crit', owner_id=owner, reason='enemy_auras_not_provided')
        return []
    if 'frozen' in auras:
        rate, label = CRYO_CRIT_RATE + FROZEN_EXTRA_CRIT_RATE, '冻结'
    elif 'cryo' in auras:
        rate, label = CRYO_CRIT_RATE, '冰元素影响'
    else:
        observe(SOURCE, 'cryo_crit', owner_id=owner, reason='enemy_not_affected_by_cryo')
        return []
    return [collected(Buff(name=f'冰风迷途的勇士·{label}', crit_rate=rate), SOURCE, 'cryo_crit', owner_id=owner)]


class BlizzardStrayer(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现命中时的动态效果。"""

    def hit_buffs(self, context, request, skill, hit_context):
        return hit_crit_bonus(context, request, skill, hit_context)
