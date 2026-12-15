"""筑云：元素能量减少后叠层提升元素精通，18 秒，至多 2 层。

gcsim（bow/cloudforged）只订阅 ``OnEnergyChange`` 的负值，即 ``AddEnergy`` 扣能量（即使能量已为 0 也触发），
施放元素爆发的能量消耗走 ``OnEnergyBurst``，不触发。本地描述为「元素能量减少后」，按本地：爆发消耗能量也触发，
能量为 0 时被扣除（实际没有减少）不触发。
"""
from gi_simulator.models import Buff
from ...explanation import collected, explain
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import KEY, MAX_STACKS, PASSIVE_NAME, SOURCE, STACKS_KEY


def collect_passive_buffs(context):
    stacks = context.state.effect(SOURCE).stacks
    if not stacks:
        return []
    meta, _, _, (per_stack,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}×{stacks}', elemental_mastery=per_stack * stacks),
        SOURCE, 'stacks', owner_id=context.character.id,
    )]


def gain_stack_in_place(state, *, owner_id=None, amount=None, reason=None):
    """能量减少：层数 +1（至多 2）；调用方负责刷新 18 秒窗口。层数已过期时为 0，等同 gcsim 的先清零。"""
    state.stacks = min(MAX_STACKS, state.stacks + 1)
    explain(SOURCE, 'stacks', owner_id=owner_id, stacks=state.stacks, energy_lost=amount, reason=reason)


def expire_in_place(state, key):
    if key == STACKS_KEY:
        state.stacks = 0
    else:
        raise ValueError(f'Unknown Cloudforged window: {key}')


def gain_cloudforged_stack(request, source_id, *, explanation=None):
    """显式接口：装备者的元素能量减少了一次；返回新请求（不安排到期，到期用 ``expire_cloudforged``）。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: gain_stack_in_place(s, owner_id=source_id),
        label='Cloudforged', explanation=explanation,
    )


def expire_cloudforged(request, source_id, *, explanation=None):
    """显式接口：18 秒窗口结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, STACKS_KEY),
        label='Cloudforged', explanation=explanation,
    )


class Cloudforged(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)
