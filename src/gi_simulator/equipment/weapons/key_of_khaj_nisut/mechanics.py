"""圣显之钥：生命值、宏大诗篇与队伍精通；返回描述，不修改调用方状态。

精通在叠加 / 施加时按装备者生命值上限计算（gcsim 同）。
"""
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, STACK_NAME, DURATION, INTERVAL, MAX_STACKS

STACK_KEY = 'khaj.stacks'
PARTY_KEY = 'khaj.party'
ICD_KEY = 'khaj.icd'


def collect_passive_buffs(context):
    meta, _, _, (hp, _, _) = resolve_weapon_properties(context.weapon)
    owner = context.character.id
    buffs = [collected(Buff(name=meta['name'], hp_percent=hp), SOURCE, 'hp', owner_id=owner)]
    state = context.state.effect(SOURCE)
    if state.stacks:
        buffs.append(collected(Buff(name=f'{meta["name"]}·{STACK_NAME}', elemental_mastery=state.stack_mastery, extra=True),
                               SOURCE, 'stacks', owner_id=owner))
    return buffs


def party_mastery_buffs(context, request, index):
    state = context.state.effect(SOURCE)
    if not state.party_mastery:
        return []
    meta, _, _, _ = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=f'{meta["name"]}·{STACK_NAME}·队伍', elemental_mastery=state.party_mastery, extra=True), SOURCE,
                      'party', owner_id=context.character.id)]


def gain_stack(context, request, skill, result, hit_context):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if not hit_context.hit or skill.damage_type != 'skill' or not state.ready:
        return EquipmentEffects()
    _, _, _, (_, stack_ratio, party_ratio) = resolve_weapon_properties(context.weapon)
    index = next(i for i, m in enumerate(request.party) if m.character.id == identity)
    hp = resolve_member_stats(request, index)['hp']
    refresh = state.stacks == MAX_STACKS
    stacks = min(MAX_STACKS, state.stacks + 1)
    update = {'stacks': stacks, 'stack_mastery': hp * stack_ratio / 100 * stacks, 'ready': False}
    events = [StateEvent(source_id=identity, key=STACK_KEY, operation='refresh', duration=DURATION),
              StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL)]
    if stacks == MAX_STACKS or refresh:
        update['party_mastery'] = hp * party_ratio / 100
        events.append(StateEvent(source_id=identity, key=PARTY_KEY, operation='refresh', duration=DURATION))
    explain(SOURCE, 'stacks', owner_id=identity, stacks=stacks)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, state.model_copy(update=update))],
                            state_events=events)


def expire_in_place(state, key):
    if key == STACK_KEY:
        state.stacks, state.stack_mastery = 0, 0
    elif key == PARTY_KEY:
        state.party_mastery = 0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Key of Khaj-Nisut window: {key}')


class KeyOfKhajNisut(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def party_buffs(self, context, request, index):
        return party_mastery_buffs(context, request, index)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_stack(context, request, skill, result, hit_context)
