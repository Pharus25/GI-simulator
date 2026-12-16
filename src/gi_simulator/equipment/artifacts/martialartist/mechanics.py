"""武人：施放元素战技后 8 秒内普攻与重击增伤；二件套由 ARTIFACT_RULES 收集。"""
from gi_simulator.models import AppliedEffect, Buff
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects
from ...explanation import explain, collected, effect_origin
from .definition import SOURCE, KEY, SKILL_WINDOW_BONUS, DURATION


def grant_skill_window(context, request):
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None:
        explain(SOURCE, 'skill_window', owner_id=identity, triggered=False,
                reason='followup_action' if request.followup is not None else 'not_skill_cast')
        return EquipmentEffects()
    # gcsim 只在装备者是当前场上角色时触发。
    if request.active_index != request.caster_index:
        explain(SOURCE, 'skill_window', owner_id=identity, triggered=False, reason='holder_off_field')
        return EquipmentEffects()
    explain(SOURCE, 'skill_window', owner_id=identity, duration=DURATION)
    return EquipmentEffects(applied_effects=[AppliedEffect(
        effect_id=KEY, source_id=identity, target='member', target_index=request.caster_index, duration=DURATION,
        buff=collected(Buff(name='武人·普攻与重击', damage_bonus=SKILL_WINDOW_BONUS, damage_types=['normal', 'charged']),
                       SOURCE, 'skill_window', owner_id=identity),
        origin=effect_origin(SOURCE, 'skill_window', identity))])


class MartialArtist(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def on_cast(self, context, request):
        return grant_skill_window(context, request)
