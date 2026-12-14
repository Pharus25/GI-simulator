"""引火之源：触发反应提升攻击力，触发星烁反应提升星烁反应伤害。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import collected, effect_origin, explain
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import ATTACK_WINDOW_KEY, DURATION, KEY, PASSIVE_NAME, SOURCE, STELLAR_WINDOW_KEY

STELLAR_REACTIONS = frozenset({Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL})


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not (state.attack_active or state.stellar_active):
        return []
    meta, _, _, (attack_percent, stellar_damage_bonus) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = []
    if state.attack_active:
        buffs.append(collected(
            Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=attack_percent),
            SOURCE, 'attack', owner_id=identity,
        ))
    if state.stellar_active:
        name = f'{meta["name"]}·{PASSIVE_NAME}·星烁'
        origin = effect_origin(SOURCE, 'stellar', identity)
        buffs.append(collected(
            Buff(
                name=name,
                reaction_modifiers=[ReactionModifier(
                    name=name,
                    origin=origin,
                    reactions=set(STELLAR_REACTIONS),
                    damage_bonus=stellar_damage_bonus,
                )],
            ),
            SOURCE, 'stellar', owner_id=identity,
        ))
    return buffs


def on_reaction(context, request, event):
    identity = context.character.id
    # gcsim 订阅全部反应事件，燃烧只在开始时发出 OnBurning；星烁反应同时触发攻击力与星烁增伤。
    if not isinstance(event, ReactionEvent) or event.ongoing or event.source_id != identity:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    updates = {'attack_active': True}
    state_events = [StateEvent(source_id=identity, key=ATTACK_WINDOW_KEY, operation='refresh', duration=DURATION)]
    explain(SOURCE, 'attack', owner_id=identity, duration=DURATION, reaction=event.reaction.value)
    if event.reaction in STELLAR_REACTIONS:
        updates['stellar_active'] = True
        state_events.append(StateEvent(source_id=identity, key=STELLAR_WINDOW_KEY, operation='refresh', duration=DURATION))
        explain(SOURCE, 'stellar', owner_id=identity, duration=DURATION, reaction=event.reaction.value)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update=updates))],
        state_events=state_events,
    )


def expire_in_place(state, key):
    if key == ATTACK_WINDOW_KEY:
        state.attack_active = False
    elif key == STELLAR_WINDOW_KEY:
        state.stellar_active = False
    else:
        raise ValueError(f'Unknown Emberwell window: {key}')


def expire_emberwell(request, source_id, window='attack', *, explanation=None):
    """显式接口：``window`` 为 'attack' 或 'stellar'；返回新请求。"""
    key = window if window in (ATTACK_WINDOW_KEY, STELLAR_WINDOW_KEY) else f'{KEY}.{window}'
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Emberwell', explanation=explanation, window=key,
    )


class Emberwell(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return on_reaction(context, request, event)
