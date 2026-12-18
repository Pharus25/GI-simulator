"""甲级宝珏：在场命中击败敌人后提升攻击力 15 秒（移动速度不模拟）。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain
from ...types import EquipmentEffect, EquipmentEffects, InputChange, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_DURATION, BUFF_KEY, KEY, PASSIVE_NAME, SOURCE
from .models import TwinNephriteInputs


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (atk_percent,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=atk_percent),
        SOURCE, 'atk', owner_id=context.character.id,
    )]


def trigger_defeat_atk(context, request, skill, result, hit_context):
    identity = context.character.id
    if not hit_context.hit:
        return EquipmentEffects()
    inputs = request.equipment_inputs.get(identity, {}).get(SOURCE)
    if not (inputs and inputs.enemy_defeated):
        return EquipmentEffects()
    consumed = [InputChange(identity, SOURCE, TwinNephriteInputs(enemy_defeated=False))]
    if context.off_field:
        explain(SOURCE, 'atk', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects(input_changes=consumed)
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'atk', owner_id=identity, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'active': True}))],
        input_changes=consumed,
        state_events=[StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_DURATION)],
    )


def expire_in_place(state, key):
    if key == BUFF_KEY:
        state.active = False
    else:
        raise ValueError(f'Unknown Twin Nephrite window: {key}')


def expire_twin_nephrite(request, source_id, *, explanation=None):
    """显式接口：15 秒攻击力加成窗口结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BUFF_KEY),
        label='Twin Nephrite', explanation=explanation, window='atk',
    )


class TwinNephrite(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_defeat_atk(context, request, skill, result, hit_context)

    def on_enemy_defeat(self, context, request):
        from types import SimpleNamespace
        from .models import TwinNephriteInputs
        source = f'weapon:{context.weapon.key}'
        request.equipment_inputs.setdefault(context.character.id, {})[source] = TwinNephriteInputs(enemy_defeated=True)
        return trigger_defeat_atk(context, request, None, None, SimpleNamespace(hit=True))
