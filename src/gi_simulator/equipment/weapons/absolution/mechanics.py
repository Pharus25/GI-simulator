"""赦罪：常驻暴击伤害与生命之契增加时叠加的死之契；返回描述，不修改调用方状态。"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from gi_simulator.engine.action_log import trace_scope
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, KEY, DEATH_PACT_NAME, STACK_DURATION, MAX_STACKS, STACKS_KEY


def collect_passive_buffs(context):
    meta, _, _, (crit_damage, per_stack) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = [collected(Buff(name=meta['name'], crit_damage=crit_damage), SOURCE, 'crit_damage', owner_id=identity)]
    stacks = context.state.effect(SOURCE).stacks
    if stacks:
        buffs.append(collected(Buff(name=f'{meta["name"]}·{DEATH_PACT_NAME}×{stacks}', damage_bonus=per_stack * stacks),
                               SOURCE, 'damage', owner_id=identity))
    return buffs


def gain_stack(context, request, events):
    """装备者的生命之契每增加一次叠一层（gcsim 的 OnHPDebt），刷新共用的 6 秒持续时间。"""
    identity = context.character.id
    gains = sum(1 for e in events if e.target_id == identity and e.bond_after > e.bond_before)
    if not gains:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    new = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + gains)})
    explain(SOURCE, 'stack', owner_id=identity, stacks=new.stacks, duration=STACK_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[StateEvent(source_id=identity, key=STACKS_KEY, operation='refresh', duration=STACK_DURATION)])


def expire_in_place(state, key):
    if key != STACKS_KEY:
        raise ValueError(f'Unknown Absolution window: {key}')
    state.stacks = 0


def expire_absolution(request, source_id, *, explanation=None):
    """显式接口：死之契持续时间结束，清除层数；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError('Absolution expiry requires its equipped holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, STACKS_KEY)
        explain(SOURCE, 'expiry', owner_id=source_id, state_after=state.model_dump())
        return updated


class Absolution(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_health_events(self, context, request, events):
        return gain_stack(context, request, events)
