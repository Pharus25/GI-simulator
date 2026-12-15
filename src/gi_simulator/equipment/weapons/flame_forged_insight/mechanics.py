"""拾慧铸熔：触发感电/绽放/结晶及对应月反应后回能并提升元素精通。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_DURATION, BUFF_KEY, ICD_DURATION, ICD_KEY, KEY, PASSIVE_NAME, SOURCE

TRIGGER_REACTIONS = frozenset({
    Reaction.ELECTRO_CHARGED,
    Reaction.LUNAR_CHARGED,
    Reaction.BLOOM,
    Reaction.LUNAR_BLOOM,
    Reaction.CRYSTALLIZE,
    Reaction.LUNAR_CRYSTALLIZE,
})


def collect_passive_buffs(context):
    if not context.state.effect(SOURCE).active:
        return []
    meta, _, _, (_, elemental_mastery) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', elemental_mastery=elemental_mastery),
        SOURCE, 'reaction', owner_id=context.character.id,
    )]


def on_reaction(context, request, event):
    identity = context.character.id
    if (not isinstance(event, ReactionEvent) or event.ongoing
            or event.source_id != identity or event.reaction not in TRIGGER_REACTIONS):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'reaction', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    meta, _, _, (energy_restore, _) = resolve_weapon_properties(context.weapon)
    new_state = state.model_copy(update={'active': True, 'ready': False})
    explain(SOURCE, 'reaction', owner_id=identity, reaction=event.reaction.value, energy=energy_restore)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_DURATION),
            StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_DURATION),
        ],
        energy_events=[EnergyEvent(
            kind='direct_energy',
            source_id=identity,
            target_id=identity,
            amount=energy_restore,
            reason=meta['name'],
        )],
    )


def expire_in_place(state, key):
    if key == BUFF_KEY:
        state.active = False
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Flame-Forged Insight window: {key}')


def expire_flame_forged_insight(request, source_id, window='buff', *, explanation=None):
    """显式接口：15 秒精通加成或 15 秒冷却结束；返回新请求。"""
    key = {'buff': BUFF_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Flame-Forged Insight', explanation=explanation, window=window,
    )


class FlameForgedInsight(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return on_reaction(context, request, event)
