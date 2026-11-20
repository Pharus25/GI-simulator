"""灰河渡手：元素战技暴击率与施放战技后的充能；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import SOURCE, KEY, RECHARGE_DURATION, RECHARGE_KEY


def collect_passive_buffs(context):
    if not context.state.effect(SOURCE).recharge:
        return []
    meta, _, _, (_, recharge) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=f'{meta["name"]}·充能', energy_recharge=recharge), SOURCE, 'recharge',
                      owner_id=context.character.id)]


def skill_crit(context, request, skill, hit_context):
    if skill.damage_type != 'skill':
        return []
    meta, _, _, (crit, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=f'{meta["name"]}·元素战技暴击率', crit_rate=crit), SOURCE, 'skill_crit',
                      owner_id=context.character.id)]


def activate_recharge(context, request):
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None or context.off_field:
        return EquipmentEffects()
    explain(SOURCE, 'recharge', owner_id=identity, duration=RECHARGE_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, context.state.effect(SOURCE).model_copy(update={'recharge': True}))],
        state_events=[StateEvent(source_id=identity, key=RECHARGE_KEY, operation='refresh', duration=RECHARGE_DURATION)])


def expire_in_place(state, key):
    if key != RECHARGE_KEY:
        raise ValueError(f'Unknown Fleuve Cendre Ferryman window: {key}')
    state.recharge = False


def expire_fleuve_cendre(request, source_id, *, explanation=None):
    """显式接口：施放战技后的五秒结束；返回新请求。"""
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, RECHARGE_KEY),
                         label='Fleuve Cendre Ferryman', explanation=explanation)


class FleuveCendreFerryman(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def hit_buffs(self, context, request, skill, hit_context):
        return skill_crit(context, request, skill, hit_context)

    def on_cast(self, context, request):
        return activate_recharge(context, request)
