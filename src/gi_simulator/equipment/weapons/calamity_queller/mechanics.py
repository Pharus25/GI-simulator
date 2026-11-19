"""息灾：常驻元素伤害加成、圆顿窗口与叠层；返回描述，不修改调用方状态。"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff, SkillAction
from gi_simulator.models.events import StateEvent
from gi_simulator.engine.action_log import trace_scope
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, observe
from ..builds import resolve_weapon_properties
from .definition import (SOURCE, KEY, CONSUMMATION_NAME, CONSUMMATION_DURATION, MAX_STACKS,
                         OFF_FIELD_MULTIPLIER)
from .models import CalamityQuellerState

WINDOW_KEY = 'calamity.consummation'


def collect_passive_buffs(context):
    meta, _, _, (elemental_bonus, attack_per_stack) = resolve_weapon_properties(context.weapon)
    owner = context.character.id
    buffs = [collected(Buff(name=meta['name'], all_elemental_damage_bonus=elemental_bonus),
                       SOURCE, 'elemental_bonus', owner_id=owner)]
    state = context.state.effect(SOURCE)
    if not state.active:
        observe(SOURCE, 'attack', owner_id=owner, reason='inactive')
        return buffs
    multiplier = OFF_FIELD_MULTIPLIER if context.off_field else 1
    buffs.append(collected(
        Buff(name=f'{meta["name"]}·{CONSUMMATION_NAME}', attack_percent=attack_per_stack * state.stacks * multiplier),
        SOURCE, 'attack', owner_id=owner))
    return buffs


def activate_consummation(context, request):
    cast = request.cast_type
    if isinstance(request.action, SkillAction):
        cast = 'skill' if request.action.key in ('skill', 'skill_hold') else None
    identity = context.character.id
    if cast != 'skill' or request.followup is not None:
        explain(SOURCE, 'consummation', owner_id=identity, triggered=False,
                reason='not_skill_cast' if cast != 'skill' else 'followup_action')
        return EquipmentEffects()
    # 刷新时保留已有层数（gcsim 同）。
    state = context.state.effect(SOURCE).model_copy(update={'active': True})
    explain(SOURCE, 'consummation', owner_id=identity, state_after=state.model_dump(),
            duration=CONSUMMATION_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state)],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh',
                                 duration=CONSUMMATION_DURATION)])


def add_stacks_in_place(state, count):
    """返回是否已达上限；圆顿不存在时不叠层。"""
    if state.active:
        state.stacks = min(MAX_STACKS, state.stacks + count)
    return state.stacks >= MAX_STACKS


def expire_in_place(state):
    state.stacks = 0  # 先清层数，再结束窗口（模型校验二者关系）
    state.active = False


def _holder_state(request, source_id):
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    source_id = resolve_character_id(source_id)
    updated = request.model_copy(deep=True)
    normalize_extensions(updated)
    member = next((m for m in updated.party if m.character.id == source_id), None)
    if member is None or member.weapon is None or member.weapon.key != KEY:
        raise ValueError('Calamity Queller requires its equipped holder')
    return updated, updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE), source_id


def advance_calamity(request, source_id, seconds: int, *, explanation=None):
    """显式接口：圆顿已存在的整秒数增加，按每秒一层叠加；返回新请求。"""
    if type(seconds) is not int or seconds < 0:
        raise ValueError('seconds must be a nonnegative integer')
    with trace_scope(explanation, phase='stacks'):
        updated, state, source_id = _holder_state(request, source_id)
        add_stacks_in_place(state, seconds)
        explain(SOURCE, 'stacks', owner_id=source_id, state_after=state.model_dump())
        return updated


def expire_calamity(request, source_id, *, explanation=None):
    """显式接口：圆顿到期，返回新请求。"""
    with trace_scope(explanation, phase='expiry'):
        updated, state, source_id = _holder_state(request, source_id)
        expire_in_place(state)
        explain(SOURCE, 'expiry', owner_id=source_id, state_after=state.model_dump())
        return updated


class CalamityQueller(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return activate_consummation(context, request)
