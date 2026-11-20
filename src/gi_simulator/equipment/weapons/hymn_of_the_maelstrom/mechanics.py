"""漩流颂歌：治疗加成、告真的蜜酿与冻结/星扩散强化；返回描述，不修改调用方状态。"""
from contextvars import ContextVar

from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.engine.action_log import trace_scope
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import (SOURCE, KEY, VINTAGE_NAME, HP_THRESHOLD, HP_STEP, VINTAGE_DURATION, MAX_STACKS,
                         BOOST_DURATION, BOOST_MULTIPLIER, BOOST_REACTIONS, STACKS_KEY, BOOST_KEY)

# 计算装备者生命值上限时会再次收集队伍增益；攻击力提升不影响生命值，计算期间跳过它以免递归。
_RESOLVING = ContextVar('hymn_resolving', default=frozenset())


def boost_factor(state):
    return BOOST_MULTIPLIER if state.boosted else 1


def collect_passive_buffs(context):
    meta, _, _, (healing, hp, _, _) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = [collected(Buff(name=meta['name'], healing_bonus=healing), SOURCE, 'healing_bonus', owner_id=identity)]
    state = context.state.effect(SOURCE)
    if state.stacks:
        buffs.append(collected(Buff(name=f'{VINTAGE_NAME}·生命值上限',
                                    hp_percent=hp * state.stacks * boost_factor(state)),
                               SOURCE, 'hp', owner_id=identity))
    return buffs


def party_attack_buffs(context, request, index):
    """当前场上角色的攻击力提升：基于装备者此时的生命值上限（含本武器的生命值提升）。只读。"""
    from gi_simulator.engine.member_stats import resolve_member_stats
    state = context.state.effect(SOURCE)
    identity = context.character.id
    if not state.stacks or index != request.active_index or identity in _RESOLVING.get():
        return []
    holder = next(i for i, m in enumerate(request.party) if m.character.id == identity)
    token = _RESOLVING.set(_RESOLVING.get() | {identity})
    try:
        hp = resolve_member_stats(request, holder)['hp']
    finally:
        _RESOLVING.reset(token)
    _, _, _, (_, _, per_step, cap) = resolve_weapon_properties(context.weapon)
    per_stack = min(cap, max(0.0, hp - HP_THRESHOLD) / HP_STEP * per_step) * boost_factor(state)
    if not per_stack:
        return []
    return [collected(Buff(name=f'{VINTAGE_NAME}·攻击力', attack_percent=per_stack * state.stacks),
                      SOURCE, 'attack', owner_id=identity)]


def gain_vintage(context, request, healings):
    identity = context.character.id
    if not healings:  # 本次动作没有进行治疗
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    new = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + 1)})
    explain(SOURCE, 'vintage', owner_id=identity, stacks=new.stacks, duration=VINTAGE_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[StateEvent(source_id=identity, key=STACKS_KEY, operation='refresh', duration=VINTAGE_DURATION)])


def boost(context, request, event):
    identity = context.character.id
    party = {m.character.id for m in request.party}
    if not isinstance(event, ReactionEvent) or event.reaction.value not in BOOST_REACTIONS or event.source_id not in party:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'boost', owner_id=identity, reaction=event.reaction.value, duration=BOOST_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'boosted': True}))],
        state_events=[StateEvent(source_id=identity, key=BOOST_KEY, operation='refresh', duration=BOOST_DURATION)])


def expire_in_place(state, key):
    if key == STACKS_KEY:
        state.stacks = 0
    elif key == BOOST_KEY:
        state.boosted = False
    else:
        raise ValueError(f'Unknown Hymn of the Maelstrom window: {key}')


def expire_hymn(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'stacks'（告真的蜜酿结束）或 'boost'（强化结束）；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError('Hymn of the Maelstrom expiry requires its equipped holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, {'stacks': STACKS_KEY, 'boost': BOOST_KEY}.get(window, window))
        explain(SOURCE, 'expiry', owner_id=source_id, window=window, state_after=state.model_dump())
        return updated


class HymnOfTheMaelstrom(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def party_buffs(self, context, request, index):
        return party_attack_buffs(context, request, index)

    def after_healing(self, context, request, healings):
        return gain_vintage(context, request, healings)

    def on_event(self, context, request, event):
        return boost(context, request, event)
