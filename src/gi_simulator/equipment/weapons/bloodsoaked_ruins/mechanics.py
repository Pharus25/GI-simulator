"""血染荒城：爆发后月感电增伤、荒落的挽歌与回能；返回描述，不修改调用方状态。"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.engine.action_log import trace_scope
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, KEY, REQUIEM_NAME, BURST_WINDOW, REQUIEM_DURATION, ENERGY_INTERVAL

BURST_KEY = 'bloodsoaked.burst'
REQUIEM_KEY = 'bloodsoaked.requiem'
ICD_KEY = 'bloodsoaked.icd'
LC = Reaction.LUNAR_CHARGED


def collect_passive_buffs(context):
    if not context.state.effect(SOURCE).requiem_active:
        return []
    meta, _, _, (_, crit_damage, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=f'{meta["name"]}·{REQUIEM_NAME}', crit_damage=crit_damage), SOURCE, 'requiem',
                      owner_id=context.character.id)]


def open_burst_window(context, request):
    identity = context.character.id
    if cast_kind(request) != 'burst' or request.followup is not None:
        return EquipmentEffects()
    new = context.state.effect(SOURCE).model_copy(update={'burst_active': True})
    explain(SOURCE, 'burst', owner_id=identity, duration=BURST_WINDOW)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)],
                            state_events=[StateEvent(source_id=identity, key=BURST_KEY, operation='refresh',
                                                     duration=BURST_WINDOW)])


def lunar_modifiers(context, request, damage):
    """爆发窗口内，装备者作为贡献者的月感电伤害（含直接月感电）提升。"""
    identity = context.character.id
    if damage.reaction != LC or not context.state.effect(SOURCE).burst_active:
        return {}
    if identity not in {c.source_id for c in damage.contributors}:
        return {}
    meta, _, _, (bonus, _, _) = resolve_weapon_properties(context.weapon)
    return {identity: [ReactionModifier(name=f'{meta["name"]}·月感电增伤', reactions={LC}, damage_bonus=bonus)]}


def on_lunar_charged(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.reaction != LC or event.source_id != identity:
        return EquipmentEffects()
    _, _, _, (_, _, energy) = resolve_weapon_properties(context.weapon)
    state = context.state.effect(SOURCE)
    new = state.model_copy(update={'requiem_active': True, 'ready': False})
    events = [StateEvent(source_id=identity, key=REQUIEM_KEY, operation='refresh', duration=REQUIEM_DURATION)]
    energy_events = []
    if state.ready:
        events.append(StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ENERGY_INTERVAL))
        energy_events.append(EnergyEvent(kind='direct_energy', source_id=identity, target_id=identity, amount=energy,
                                         reason=REQUIEM_NAME))
    else:
        explain(SOURCE, 'energy', owner_id=identity, triggered=False, reason='cooldown_not_ready')
    explain(SOURCE, 'requiem', owner_id=identity, duration=REQUIEM_DURATION)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)], state_events=events,
                            energy_events=energy_events)


def expire_in_place(state, key):
    if key == BURST_KEY:
        state.burst_active = False
    elif key == REQUIEM_KEY:
        state.requiem_active = False
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Bloodsoaked Ruins window: {key}')


def expire_bloodsoaked(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'burst'、'requiem' 或 'icd'；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError('Bloodsoaked Ruins expiry requires its equipped holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, {'burst': BURST_KEY, 'requiem': REQUIEM_KEY, 'icd': ICD_KEY}.get(window, window))
        explain(SOURCE, 'expiry', owner_id=source_id, window=window, state_after=state.model_dump())
        return updated


class BloodsoakedRuins(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return open_burst_window(context, request)

    def on_event(self, context, request, event):
        return on_lunar_charged(context, request, event)

    def prepare_reaction_damage(self, context, request, damage):
        return lunar_modifiers(context, request, damage)
