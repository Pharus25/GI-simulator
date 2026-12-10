"""猎人之径：常驻全元素伤害加成、无休止的狩猎与重击精通加伤。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from gi_simulator.models.trace import BuffUsage
from ...types import EquipmentEffect, EquipmentEffects, HitModifier, StateChange
from ...explanation import explain, collected, effect_origin
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    HUNT_CHARGES,
    HUNT_COOLDOWN,
    HUNT_DURATION,
    HUNT_KEY,
    HUNT_NAME,
    ICD_KEY,
    KEY,
    SOURCE,
)


def collect_passive_buffs(context):
    meta, _, _, (elemental_bonus, _) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=meta['name'], all_elemental_damage_bonus=elemental_bonus),
        SOURCE, 'elemental_bonus', owner_id=context.character.id,
    )]


def charged_attack_hit(context, request, skill, hit_context):
    """持有无休止的狩猎时重击命中：按命中时精通追加基础伤害并消耗 1 次（gcsim 同）。"""
    from gi_simulator.engine.member_stats import resolve_member_stats
    index = next(i for i, m in enumerate(request.party) if m.character.id == context.character.id)
    if request.caster_index != index or skill.damage_type != 'charged' or not hit_context.hit:
        return None
    state = context.state.effect(SOURCE)
    if not state.active or state.charges <= 0:
        return None
    _, _, _, (_, ratio) = resolve_weapon_properties(context.weapon)
    addition = ratio / 100 * resolve_member_stats(request, index)['elemental_mastery']
    identity = context.character.id
    remaining = state.charges - 1
    new_state = state.model_copy(update={'charges': remaining, 'active': remaining > 0})
    explain(SOURCE, 'charged_damage', owner_id=identity, addition=addition, remaining_charges=remaining)
    usage = BuffUsage(
        name=f'猎人之径·{HUNT_NAME}',
        origin=effect_origin(SOURCE, 'charged_damage', identity),
        recipient_id=identity,
        values={'additive_base_damage': addition},
        category='modifier',
    )
    return HitModifier(
        additive_base_damage=addition,
        usages=[usage],
        effects=EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new_state)]),
    )


def trigger_hunt(context, request, skill, result, hit_context):
    """重击命中后触发无休止的狩猎（本次不享受加成，冷却 12 秒，gcsim 同）。"""
    if not hit_context.hit or skill.damage_type != 'charged':
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if not state.ready:
        return EquipmentEffects()
    new_state = state.model_copy(update={'active': True, 'charges': HUNT_CHARGES, 'ready': False})
    explain(SOURCE, 'hunt', owner_id=identity, charges=HUNT_CHARGES, duration=HUNT_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=HUNT_KEY, operation='refresh', duration=HUNT_DURATION),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=HUNT_COOLDOWN),
        ],
    )


def expire_in_place(state, window_key):
    if window_key == HUNT_KEY:
        state.active = False
        state.charges = 0
    elif window_key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f"Unknown Hunter's Path window: {window_key}")


def expire_hunters_path(request, source_id, window='hunt', *, explanation=None):
    """显式接口：``window`` 为 'hunt'（10 秒到期）或 'icd'（12 秒冷却结束）；返回新请求。"""
    window_key = {'hunt': HUNT_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY,
        lambda s: expire_in_place(s, window_key),
        label="Hunter's Path",
        explanation=explanation,
        window=window,
    )


class HuntersPath(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def party_hit(self, context, request, skill, hit_context):
        return charged_attack_hit(context, request, skill, hit_context)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_hunt(context, request, skill, result, hit_context)
