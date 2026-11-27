"""裁断：常驻攻击力、约印的获取与元素战技增伤；返回描述，不修改调用方状态。

约印的获取不区分队伍中的哪名角色拾取晶片（gcsim 监听任意结晶护盾）。持有约印时装备者的元素战技首次命中后 0.2 秒移除
全部约印，期间（含这 0.2 秒内新获得的约印）的元素战技伤害都按当前约印数增伤（gcsim 同）。
"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, ShieldEvent, StateEvent
from gi_simulator.engine.action_log import trace_scope
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, KEY, SEAL_NAME, SEAL_DURATION, SEAL_MAX, CLEAR_DELAY, LUNAR_INTERVAL

SEAL_KEY = 'verdict.seals'
CLEAR_KEY = 'verdict.clear'
LUNAR_KEY = 'verdict.lunar'


def collect_passive_buffs(context):
    meta, _, _, (attack, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], attack_percent=attack), SOURCE, 'attack', owner_id=context.character.id)]


def _event(identity, key, duration, operation='refresh'):
    return StateEvent(source_id=identity, key=key, operation=operation, duration=duration)


def gain_seal(context, request, event):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    events = []
    if isinstance(event, ShieldEvent) and event.shield_type == 'crystallize':
        reason = 'crystallize_shard'
    elif isinstance(event, ReactionEvent) and event.reaction == Reaction.LUNAR_CRYSTALLIZE:
        if not state.lunar_ready:
            explain(SOURCE, 'seal', owner_id=identity, triggered=False, reason='lunar_crystallize_interval')
            return EquipmentEffects()
        reason = 'lunar_crystallize'
        state = state.model_copy(update={'lunar_ready': False})
        events.append(_event(identity, LUNAR_KEY, LUNAR_INTERVAL))
    else:
        return EquipmentEffects()
    new = state.model_copy(update={'seals': min(SEAL_MAX, state.seals + 1)})
    events.append(_event(identity, SEAL_KEY, SEAL_DURATION))
    explain(SOURCE, 'seal', owner_id=identity, reason=reason, seals=new.seals, duration=SEAL_DURATION)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)], state_events=events)


def seal_bonus(context, request, skill, hit_context):
    seals = context.state.effect(SOURCE).seals
    if skill.damage_type != 'skill' or not seals:
        return []
    meta, _, _, (_, per_seal) = resolve_weapon_properties(context.weapon)
    buff = Buff(name=f'{meta["name"]}·{SEAL_NAME}×{seals}', damage_bonus=per_seal * seals, damage_types=['skill'])
    return [collected(buff, SOURCE, 'skill_bonus', owner_id=context.character.id)]


def open_clear_window(context, request, skill, result, hit_context):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if skill.damage_type != 'skill' or not hit_context.hit or not state.seals or state.clearing:
        return EquipmentEffects()
    new = state.model_copy(update={'clearing': True})
    explain(SOURCE, 'clear', owner_id=identity, seals=state.seals, delay=CLEAR_DELAY)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)],
                            state_events=[_event(identity, CLEAR_KEY, CLEAR_DELAY)])


def expire_in_place(state, key):
    if key in (SEAL_KEY, CLEAR_KEY):
        state.seals, state.clearing = 0, False
    elif key == LUNAR_KEY:
        state.lunar_ready = True
    else:
        raise ValueError(f'Unknown Verdict window: {key}')


def expire_verdict(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'seals'（约印到期）、'clear'（0.2 秒后移除）或 'lunar'（月结晶限频）；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError('Verdict expiry requires its equipped holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, f'verdict.{window}' if not window.startswith('verdict.') else window)
        explain(SOURCE, 'clear', owner_id=source_id, window=window, state_after=state.model_dump())
        return updated


class Verdict(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return gain_seal(context, request, event)

    def hit_buffs(self, context, request, skill, hit_context):
        return seal_bonus(context, request, skill, hit_context)

    def on_hit(self, context, request, skill, result, hit_context):
        return open_clear_window(context, request, skill, result, hit_context)
