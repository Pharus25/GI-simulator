"""白雨心弦：三种独立计时的「疗护」层数、生命值上限与满层爆发暴击（掉层保留 4 秒）。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BOND_DURATION,
    BOND_KEY,
    BUFF_NAME,
    BURST_CR_LINGER_KEY,
    HEALING_DURATION,
    HEALING_KEY,
    KEY,
    LINGER_DURATION,
    SKILL_DURATION,
    SKILL_KEY,
    SOURCE,
)


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    stacks = state.stacks
    if stacks <= 0 and not state.burst_cr_linger:
        return []
    meta, _, _, (hp1, hp2, hp3, burst_cr) = resolve_weapon_properties(context.weapon)
    owner = context.character.id
    buffs = []
    if stacks > 0:
        hp_bonus = (hp1, hp2, hp3)[stacks - 1]
        buffs.append(collected(
            Buff(name=f'{meta["name"]}·{BUFF_NAME}×{stacks}', hp_percent=hp_bonus),
            SOURCE,
            'hp',
            owner_id=owner,
        ))
    if stacks == 3 or state.burst_cr_linger:
        buffs.append(collected(
            Buff(name=f'{meta["name"]}·{BUFF_NAME}·爆发暴击', crit_rate=burst_cr, damage_types=['burst']),
            SOURCE,
            'burst_crit',
            owner_id=owner,
        ))
    return buffs


def _grant_stack(context, field, window_key, duration, reason_tag):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    new_state = state.model_copy(update={field: True})
    explain(SOURCE, reason_tag, owner_id=identity, stacks=new_state.stacks, duration=duration)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=window_key, operation='refresh', duration=duration)],
    )


def gain_skill_stack(context, request):
    if cast_kind(request) != 'skill' or request.followup is not None or context.off_field:
        return EquipmentEffects()
    return _grant_stack(context, 'skill_stack', SKILL_KEY, SKILL_DURATION, 'skill')


def gain_bond_stack(context, request, events):
    identity = context.character.id
    if not any(e.target_id == identity and e.bond_after > e.bond_before for e in events):
        return EquipmentEffects()
    return _grant_stack(context, 'bond_stack', BOND_KEY, BOND_DURATION, 'bond')


def gain_healing_stack(context, request, healings):
    if not healings:
        return EquipmentEffects()
    return _grant_stack(context, 'healing_stack', HEALING_KEY, HEALING_DURATION, 'healing')


def expire_in_place(state, window_key):
    """清除对应层或保留状态；若从满 3 层跌落则返回 True（启动 4 秒爆发暴击保留）。"""
    if window_key == BURST_CR_LINGER_KEY:
        state.burst_cr_linger = False
        return False
    was_full = state.stacks == 3
    if window_key == SKILL_KEY:
        state.skill_stack = False
    elif window_key == BOND_KEY:
        state.bond_stack = False
    elif window_key == HEALING_KEY:
        state.healing_stack = False
    else:
        raise ValueError(f'Unknown Silvershower Heartstrings window: {window_key}')
    if was_full and state.stacks < 3:
        state.burst_cr_linger = True
        return True
    return False


def expire_silvershower_heartstrings(request, source_id, window='skill', *, explanation=None):
    """显式接口：``window`` 为 'skill' / 'bond' / 'healing' / 'linger'；返回新请求。"""
    window_key = {
        'skill': SKILL_KEY,
        'bond': BOND_KEY,
        'healing': HEALING_KEY,
        'linger': BURST_CR_LINGER_KEY,
    }.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY,
        lambda s: expire_in_place(s, window_key),
        label='Silvershower Heartstrings',
        explanation=explanation,
        window=window,
    )


class SilvershowerHeartstrings(EquipmentEffect):
    """白雨心弦：施放战技、生命之契增加、治疗各自独立计时叠层。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return gain_skill_stack(context, request)

    def on_health_events(self, context, request, events):
        return gain_bond_stack(context, request, events)

    def after_healing(self, context, request, healings):
        return gain_healing_stack(context, request, healings)
