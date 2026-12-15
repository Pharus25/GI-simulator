"""戍望谣歌：触发元素反应恢复能量（9 秒限频），触发星烁反应提升攻击力（12 秒，后台也可触发）。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import ATK_KEY, BUFF_DURATION, ICD_KEY, ICD_SECONDS, KEY, PASSIVE_NAME, SOURCE

STELLAR_REACTIONS = frozenset({Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL})


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.atk_active:
        return []
    meta, _, _, (_, atk_percent) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=atk_percent),
        SOURCE, 'stellar_atk', owner_id=context.character.id,
    )]


def on_reaction(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.ongoing or event.source_id != identity:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    meta, _, _, (energy_restore, _) = resolve_weapon_properties(context.weapon)
    update = {}
    state_events = []
    energy_events = []

    if state.ready:
        update['ready'] = False
        state_events.append(StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_SECONDS))
        energy_events.append(EnergyEvent(
            kind='direct_energy',
            source_id=identity,
            target_id=identity,
            amount=energy_restore,
            reason=f'{meta["name"]}·{PASSIVE_NAME}',
        ))
        explain(SOURCE, 'reaction_energy', owner_id=identity, reaction=event.reaction.value, energy=energy_restore)
    else:
        observe(SOURCE, 'reaction_energy', owner_id=identity, reason='icd_not_ready', reaction=event.reaction.value)

    if event.reaction in STELLAR_REACTIONS:
        update['atk_active'] = True
        state_events.append(StateEvent(source_id=identity, key=ATK_KEY, operation='refresh', duration=BUFF_DURATION))
        explain(SOURCE, 'stellar_atk', owner_id=identity, reaction=event.reaction.value, duration=BUFF_DURATION)

    if not update:
        return EquipmentEffects()
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update=update))],
        state_events=state_events,
        energy_events=energy_events,
    )


def expire_in_place(state, key):
    if key == ICD_KEY:
        state.ready = True
    elif key == ATK_KEY:
        state.atk_active = False
    else:
        raise ValueError(f'Unknown Song of the Vigil window: {key}')


def expire_song_of_the_vigil(request, source_id, window='atk', *, explanation=None):
    """显式接口：9 秒限频或 12 秒攻击力窗口结束；返回新请求。"""
    key = {'icd': ICD_KEY, 'atk': ATK_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Song of the Vigil', explanation=explanation, window=window,
    )


class SongOfTheVigil(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return on_reaction(context, request, event)
