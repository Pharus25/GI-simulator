"""东花坊时雨：命中施加「纸伞作祟」状态与实时增伤。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, InputChange, StateChange
from ...explanation import collected, explain, observe
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import DEBUFF_DURATION, DEBUFF_KEY, ICD_KEY, INTERVAL, KEY, PASSIVE_NAME, SOURCE
from .models import ToukabouShigureInputs


def collect_passive_buffs(context):
    if not context.state.effect(SOURCE).active:
        return []
    meta, _, _, (dmg_bonus,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', damage_bonus=dmg_bonus),
        SOURCE, 'damage_bonus', owner_id=context.character.id,
    )]


def _apply_parasol(context):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'debuff', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    new_state = state.model_copy(update={'active': True, 'ready': False})
    explain(SOURCE, 'debuff', owner_id=identity, duration=DEBUFF_DURATION, cooldown=INTERVAL)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=DEBUFF_KEY, operation='refresh', duration=DEBUFF_DURATION),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL),
        ],
    )


def trigger_parasol(context, request, skill, result, hit_context):
    identity = context.character.id
    if not hit_context.hit:
        observe(SOURCE, 'debuff', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    inputs = request.equipment_inputs.get(identity, {}).get(SOURCE)
    if inputs and inputs.enemy_defeated:
        consumed = [InputChange(identity, SOURCE, ToukabouShigureInputs(enemy_defeated=False))]
        state = context.state.effect(SOURCE)
        if state.active:
            new_state = state.model_copy(update={'active': False, 'ready': True})
            explain(SOURCE, 'defeat_reset', owner_id=identity, cleared=True)
            return EquipmentEffects(
                state_changes=[StateChange(identity, SOURCE, new_state)],
                input_changes=consumed,
                state_events=[
                    StateEvent(source_id=identity, key=DEBUFF_KEY, operation='clear'),
                    StateEvent(source_id=identity, key=ICD_KEY, operation='clear'),
                ],
            )
        observe(SOURCE, 'defeat_reset', owner_id=identity, reason='debuff_inactive')
        return EquipmentEffects(input_changes=consumed)
    return _apply_parasol(context)


def trigger_parasol_reaction(context, request, event):
    if event.source_id != context.character.id:
        return EquipmentEffects()
    return _apply_parasol(context)


def expire_in_place(state, key):
    if key == DEBUFF_KEY:
        state.active = False
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Toukabou Shigure window: {key}')


def expire_toukabou_shigure(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'debuff'（10 秒状态结束）或 'icd'（15 秒限频结束）；返回新请求。"""
    key = f'{KEY}.{window}'
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Toukabou Shigure', explanation=explanation, window=window,
    )


class ToukabouShigure(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_parasol(context, request, skill, result, hit_context)

    def on_enemy_defeat(self, context, request):
        from types import SimpleNamespace
        request.equipment_inputs.setdefault(context.character.id, {})[SOURCE] = ToukabouShigureInputs(enemy_defeated=True)
        return trigger_parasol(context, request, None, None, SimpleNamespace(hit=True))

    def on_reaction_damage(self, context, request, event):
        return trigger_parasol_reaction(context, request, event)
