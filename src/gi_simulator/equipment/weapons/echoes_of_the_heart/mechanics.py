"""寸心余响：触发元素反应提升元素精通，触发星烁反应提升星烁反应伤害（后台可触发）。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from ...explanation import collected, effect_origin, explain
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_SECONDS, EM_KEY, KEY, PASSIVE_NAME, SOURCE, STELLAR_KEY

STELLAR_REACTIONS = frozenset({Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL})


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.em_active and not state.stellar_active:
        return []
    meta, _, _, (em_bonus, stellar_bonus) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = []
    if state.em_active:
        buffs.append(collected(
            Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', elemental_mastery=em_bonus),
            SOURCE, 'reaction_em', owner_id=identity,
        ))
    if state.stellar_active:
        stellar_name = f'{meta["name"]}·{PASSIVE_NAME}·星烁'
        origin = effect_origin(SOURCE, 'stellar', identity)
        buffs.append(collected(
            Buff(
                name=stellar_name,
                reaction_modifiers=[ReactionModifier(
                    name=stellar_name,
                    origin=origin,
                    reactions=set(STELLAR_REACTIONS),
                    damage_bonus=stellar_bonus,
                )],
            ),
            SOURCE, 'stellar', owner_id=identity,
        ))
    return buffs


def on_reaction(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.ongoing or event.source_id != identity:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    update = {'em_active': True}
    state_events = [StateEvent(source_id=identity, key=EM_KEY, operation='refresh', duration=BUFF_SECONDS)]
    explain(SOURCE, 'reaction_em', owner_id=identity, reaction=event.reaction.value, duration=BUFF_SECONDS)
    if event.reaction in STELLAR_REACTIONS:
        update['stellar_active'] = True
        state_events.append(StateEvent(source_id=identity, key=STELLAR_KEY, operation='refresh', duration=BUFF_SECONDS))
        explain(SOURCE, 'stellar', owner_id=identity, reaction=event.reaction.value, duration=BUFF_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update=update))],
        state_events=state_events,
    )


def expire_in_place(state, key):
    if key == EM_KEY:
        state.em_active = False
    elif key == STELLAR_KEY:
        state.stellar_active = False
    else:
        raise ValueError(f'Unknown Echoes of the Heart window: {key}')


def expire_echoes_of_the_heart(request, source_id, window='em', *, explanation=None):
    """显式接口：``window`` 为 'em' 或 'stellar'；返回新请求。"""
    key = {'em': EM_KEY, 'stellar': STELLAR_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Echoes of the Heart', explanation=explanation, window=window,
    )


class EchoesOfTheHeart(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return on_reaction(context, request, event)
