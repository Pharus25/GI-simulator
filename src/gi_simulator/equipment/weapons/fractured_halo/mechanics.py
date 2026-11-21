"""支离轮光：战技 / 爆发后攻击力窗口与流电圣敕；返回描述，不修改调用方状态。

单目标：视为队伍角色始终在附近。护盾不模拟承伤，只以护盾事件（``ShieldEvent``）作为创造护盾的依据。
"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ShieldEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.engine.action_log import trace_scope
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, KEY, EDICT_NAME, WINDOW_DURATION, EDICT_DURATION

WINDOW_KEY = 'fracturedhalo.attack'
EDICT_KEY = 'fracturedhalo.edict'
LC = Reaction.LUNAR_CHARGED


def collect_passive_buffs(context):
    if not context.state.effect(SOURCE).attack_active:
        return []
    meta, _, _, (attack, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], attack_percent=attack), SOURCE, 'attack', owner_id=context.character.id)]


def open_window(context, request):
    identity = context.character.id
    cast = cast_kind(request)
    if cast is None or request.followup is not None:
        explain(SOURCE, 'attack', owner_id=identity, triggered=False, reason='not_skill_or_burst_cast')
        return EquipmentEffects()
    new = context.state.effect(SOURCE).model_copy(update={'attack_active': True})
    explain(SOURCE, 'attack', owner_id=identity, cast=cast, duration=WINDOW_DURATION)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)],
                            state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh',
                                                     duration=WINDOW_DURATION)])


def grant_edict(context, request, event):
    identity = context.character.id
    if not isinstance(event, ShieldEvent) or event.source_id != identity:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.attack_active:
        explain(SOURCE, 'edict', owner_id=identity, triggered=False, reason='attack_window_inactive')
        return EquipmentEffects()
    new = state.model_copy(update={'edict_active': True})
    explain(SOURCE, 'edict', owner_id=identity, duration=EDICT_DURATION)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)],
                            state_events=[StateEvent(source_id=identity, key=EDICT_KEY, operation='refresh',
                                                     duration=EDICT_DURATION)])


def lunar_modifiers(context, request, damage):
    if damage.reaction != LC or not context.state.effect(SOURCE).edict_active:
        return {}
    meta, _, _, (_, bonus) = resolve_weapon_properties(context.weapon)
    modifier = ReactionModifier(name=f'{meta["name"]}·{EDICT_NAME}', reactions={LC}, damage_bonus=bonus)
    return {c.source_id: [modifier] for c in damage.contributors}


def expire_in_place(state, key):
    if key == WINDOW_KEY:
        state.attack_active = False
    elif key == EDICT_KEY:
        state.edict_active = False
    else:
        raise ValueError(f'Unknown Fractured Halo window: {key}')


def expire_fractured_halo(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'attack' 或 'edict'；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError('Fractured Halo expiry requires its equipped holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, {'attack': WINDOW_KEY, 'edict': EDICT_KEY}.get(window, window))
        explain(SOURCE, 'expiry', owner_id=source_id, window=window, state_after=state.model_dump())
        return updated


class FracturedHalo(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return open_window(context, request)

    def on_event(self, context, request, event):
        return grant_edict(context, request, event)

    def prepare_reaction_damage(self, context, request, damage):
        return lunar_modifiers(context, request, damage)
