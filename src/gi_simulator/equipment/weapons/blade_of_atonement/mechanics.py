"""救赎之斩：触发任意反应提升元素精通，触发星烁反应提升攻击力。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from ...explanation import collected, explain
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import ATK_KEY, BUFF_DURATION, EM_KEY, KEY, PASSIVE_NAME, SOURCE

STELLAR_REACTIONS = frozenset({Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL})


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.em_active and not state.atk_active:
        return []
    meta, _, _, (em_bonus, atk_percent) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = []
    if state.em_active:
        buffs.append(collected(
            Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', elemental_mastery=em_bonus),
            SOURCE, 'reaction_em', owner_id=identity,
        ))
    if state.atk_active:
        buffs.append(collected(
            Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=atk_percent),
            SOURCE, 'stellar_atk', owner_id=identity,
        ))
    return buffs


def on_reaction(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.ongoing or event.source_id != identity:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    update = {'em_active': True}
    state_events = [StateEvent(source_id=identity, key=EM_KEY, operation='refresh', duration=BUFF_DURATION)]
    explain(SOURCE, 'reaction_em', owner_id=identity, reaction=event.reaction.value, duration=BUFF_DURATION)
    if event.reaction in STELLAR_REACTIONS:
        update['atk_active'] = True
        state_events.append(StateEvent(source_id=identity, key=ATK_KEY, operation='refresh', duration=BUFF_DURATION))
        explain(SOURCE, 'stellar_atk', owner_id=identity, reaction=event.reaction.value, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update=update))],
        state_events=state_events,
    )


def expire_in_place(state, key):
    if key == EM_KEY:
        state.em_active = False
    elif key == ATK_KEY:
        state.atk_active = False
    else:
        raise ValueError(f'Unknown Blade of Atonement window: {key}')


def expire_blade_of_atonement(request, source_id, window='em', *, explanation=None):
    """显式接口：12 秒元素精通或攻击力窗口结束；返回新请求。"""
    key = {'em': EM_KEY, 'atk': ATK_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Blade of Atonement', explanation=explanation, window=window,
    )


class BladeOfAtonement(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return on_reaction(context, request, event)
