"""落霞：按夕暮/流霞/朝晖状态提供全伤害加成，命中后每 7 秒轮换一次状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import CYCLE_COUNT, ICD_KEY, ICD_SECONDS, KEY, PASSIVE_NAME, SOURCE, STATE_NAMES


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    meta, _, _, bonuses = resolve_weapon_properties(context.weapon)
    bonus = bonuses[state.cycle]
    state_name = STATE_NAMES[state.cycle]
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}·{state_name}', damage_bonus=bonus),
        SOURCE, 'damage', owner_id=context.character.id,
    )]


def advance_cycle(context):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if not state.icd_ready:
        observe(SOURCE, 'cycle', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    next_cycle = (state.cycle + 1) % CYCLE_COUNT
    new_state = state.model_copy(update={'cycle': next_cycle, 'icd_ready': False})
    explain(SOURCE, 'cycle', owner_id=identity, cycle=next_cycle, state=STATE_NAMES[next_cycle], cooldown=ICD_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_SECONDS)],
    )


def expire_in_place(state, key):
    if key == ICD_KEY:
        state.icd_ready = True
    else:
        raise ValueError(f'Unknown Fading Twilight window: {key}')


def expire_fading_twilight(request, source_id, *, explanation=None):
    """显式接口：7 秒状态转换冷却结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, ICD_KEY),
        label='Fading Twilight', explanation=explanation,
    )


class FadingTwilight(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        if not hit_context.hit:
            observe(SOURCE, 'cycle', owner_id=context.character.id, reason='hit_missed')
            return EquipmentEffects()
        return advance_cycle(context)

    def on_reaction_damage(self, context, request, event):
        if event.source_id != context.character.id:
            return EquipmentEffects()
        return advance_cycle(context)
