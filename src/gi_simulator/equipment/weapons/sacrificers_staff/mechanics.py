"""圣祭者的辉杖：元素战技命中敌人后叠层提升攻击力与元素充能效率，持续 6 秒并刷新整体时间。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_DURATION, BUFF_KEY, KEY, MAX_STACKS, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    stacks = context.state.effect(SOURCE).stacks
    if not stacks:
        return []
    meta, _, _, (atk_per_stack, er_per_stack) = resolve_weapon_properties(context.weapon)
    return [
        collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}×{stacks}',
                attack_percent=atk_per_stack * stacks,
                energy_recharge=er_per_stack * stacks,
            ),
            SOURCE,
            'skill_hit',
            owner_id=context.character.id,
        )
    ]


def on_skill_hit(context, request, skill, result, hit_context):
    identity = context.character.id
    if not hit_context.hit:
        return EquipmentEffects()
    if skill.damage_type != 'skill':
        observe(SOURCE, 'skill_hit', owner_id=identity, reason='not_skill_damage')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    new_stacks = min(MAX_STACKS, state.stacks + 1)
    new_state = state.model_copy(update={'stacks': new_stacks})
    explain(SOURCE, 'skill_hit', owner_id=identity, stacks=new_stacks, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_DURATION)],
    )


def expire_in_place(state, key):
    if key != BUFF_KEY:
        raise ValueError(f'Unknown Sacrificers Staff window: {key}')
    state.stacks = 0


def expire_sacrificers_staff(request, source_id, *, explanation=None):
    """显式接口：6 秒叠层状态结束并清零；返回新请求。"""
    return update_holder_state(
        request,
        source_id,
        SOURCE,
        KEY,
        lambda s: expire_in_place(s, BUFF_KEY),
        label='Sacrificers Staff',
        explanation=explanation,
        window='buff',
    )


class SacrificersStaff(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_skill_hit(context, request, skill, result, hit_context)
