"""金流监督：常驻攻击力与生命值变化叠加的黄金的血潮；返回描述，不修改调用方状态。"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.engine.action_log import trace_scope
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, KEY, TIDE_NAME, STACK_DURATION, MAX_STACKS, STACK_INTERVAL, STACKS_KEY, ICD_KEY


def collect_passive_buffs(context):
    meta, _, _, (attack, normal, charged, _, _) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = [collected(Buff(name=meta['name'], attack_percent=attack), SOURCE, 'attack', owner_id=identity)]
    stacks = context.state.effect(SOURCE).stacks
    if stacks:
        name = f'{meta["name"]}·{TIDE_NAME}×{stacks}'
        buffs.append(collected(Buff(name=name, damage_bonus=normal * stacks, damage_types=['normal']),
                               SOURCE, 'bonus', owner_id=identity))
        buffs.append(collected(Buff(name=name, damage_bonus=charged * stacks, damage_types=['charged']),
                               SOURCE, 'bonus', owner_id=identity))
    return buffs


def stellar_modifiers(context, request, damage):
    stacks = context.state.effect(SOURCE).stacks
    if damage.reaction != Reaction.STELLAR_CONDUCT or not stacks:
        return {}
    meta, _, _, (_, _, _, stellar, _) = resolve_weapon_properties(context.weapon)
    return {context.character.id: [ReactionModifier(name=f'{meta["name"]}·{TIDE_NAME}',
                                                    reactions={Reaction.STELLAR_CONDUCT},
                                                    damage_bonus=stellar * stacks)]}


def _changes_hp(event, identity):
    """装备者的当前生命值提升（任意来源的有效治疗），或因装备者自己造成的扣血降低（gcsim）。"""
    if event.target_id != identity:
        return False
    return event.after > event.before or (event.after < event.before and event.source_id == identity)


def gain_stack(context, request, events):
    identity = context.character.id
    if not any(_changes_hp(e, identity) for e in events):
        return EquipmentEffects()
    if request.party[request.active_index].character.id != identity:
        explain(SOURCE, 'stack', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        explain(SOURCE, 'stack', owner_id=identity, triggered=False, reason='stack_interval')
        return EquipmentEffects()
    new = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + 1), 'ready': False})
    explain(SOURCE, 'stack', owner_id=identity, stacks=new.stacks, duration=STACK_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[StateEvent(source_id=identity, key=STACKS_KEY, operation='refresh', duration=STACK_DURATION),
                      StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=STACK_INTERVAL)])


def expire_in_place(state, key):
    if key == STACKS_KEY:
        state.stacks = 0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Cashflow Supervision window: {key}')


def expire_cashflow(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'stacks'（黄金的血潮结束）或 'icd'（触发间隔结束）；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError('Cashflow Supervision expiry requires its equipped holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, {'stacks': STACKS_KEY, 'icd': ICD_KEY}.get(window, window))
        explain(SOURCE, 'expiry', owner_id=source_id, window=window, state_after=state.model_dump())
        return updated


class CashflowSupervision(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def prepare_reaction_damage(self, context, request, damage):
        return stellar_modifiers(context, request, damage)

    def on_health_events(self, context, request, events):
        return gain_stack(context, request, events)
