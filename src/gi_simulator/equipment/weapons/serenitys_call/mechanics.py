"""谧音吹哨：触发元素反应后 12 秒内提升生命值上限，满辉时额外提升。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.skills.lunar import moonsign_level
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import DURATION, KEY, MOONSIGN_THRESHOLD, PASSIVE_NAME, SOURCE, WINDOW_KEY


def collect_buffs(context, request):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (hp_percent, ascendant_hp_percent) = resolve_weapon_properties(context.weapon)
    bonus = hp_percent + (ascendant_hp_percent if moonsign_level(request) >= MOONSIGN_THRESHOLD else 0)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', hp_percent=bonus),
        SOURCE, 'reaction', owner_id=context.character.id,
    )]


def on_reaction(context, request, event):
    identity = context.character.id
    # gcsim 订阅全部反应事件，燃烧只在开始时发出 OnBurning；再次触发刷新 12 秒窗口。
    if not isinstance(event, ReactionEvent) or event.ongoing or event.source_id != identity:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'reaction', owner_id=identity, duration=DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'active': True}))],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=DURATION)],
    )


def expire_in_place(state, key):
    if key != WINDOW_KEY:
        raise ValueError(f'Unknown Serenitys Call window: {key}')
    state.active = False


def expire_serenitys_call(request, source_id, *, explanation=None):
    """显式接口：12 秒生命值提升窗口结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, WINDOW_KEY),
        label="Serenity's Call", explanation=explanation, window=WINDOW_KEY,
    )


class SerenitysCall(EquipmentEffect):
    def party_buffs(self, context, request, index):
        if request.party[index].character.id != context.character.id:
            return []
        return collect_buffs(context, request)

    def on_event(self, context, request, event):
        return on_reaction(context, request, event)
