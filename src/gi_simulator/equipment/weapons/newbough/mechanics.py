"""新枝：在场施放元素战技后 12 秒内命中叠层「蓊郁」，并随「辉映·星烁」切换增益。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.reactions import ReactionModifier
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import collected, effect_origin, explain
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BUFF_DURATION,
    BUFF_NAME,
    BUFF_WINDOW_KEY,
    ICD_DURATION,
    ICD_KEY,
    KEY,
    MAX_STACKS,
    SKILL_DURATION,
    SKILL_WINDOW_KEY,
    SOURCE,
)

STELLAR_REACTIONS = frozenset({Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL})


def collect_buffs(context, request):
    state = context.state.effect(SOURCE)
    if not state.stacks:
        return []
    identity = context.character.id
    meta, _, _, (normal_atk, normal_em, radiance_atk, stellar_bonus) = resolve_weapon_properties(context.weapon)
    stacks = state.stacks
    if request.radiance.get(identity) is not None:
        stellar_name = f'{meta["name"]}·{BUFF_NAME}·星烁×{stacks}'
        origin = effect_origin(SOURCE, 'stellar', identity)
        return [
            collected(
                Buff(name=f'{meta["name"]}·{BUFF_NAME}×{stacks}', attack_percent=radiance_atk * stacks),
                SOURCE, 'verdant', owner_id=identity,
            ),
            collected(
                Buff(
                    name=stellar_name,
                    reaction_modifiers=[ReactionModifier(
                        name=stellar_name,
                        origin=origin,
                        reactions=set(STELLAR_REACTIONS),
                        damage_bonus=stellar_bonus * stacks,
                    )],
                ),
                SOURCE, 'stellar', owner_id=identity,
            ),
        ]
    return [collected(
        Buff(
            name=f'{meta["name"]}·{BUFF_NAME}×{stacks}',
            attack_percent=normal_atk * stacks,
            elemental_mastery=normal_em * stacks,
        ),
        SOURCE, 'verdant', owner_id=identity,
    )]


def on_skill_cast(context, request):
    if context.off_field or cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'cast', owner_id=identity, duration=SKILL_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'skill_active': True}))],
        state_events=[StateEvent(source_id=identity, key=SKILL_WINDOW_KEY, operation='refresh', duration=SKILL_DURATION)],
    )


def on_enemy_hit(context, request, skill, result, hit_context):
    """装备者攻击命中敌人时叠层「蓊郁」。

    写在 ``on_hit`` 而非 ``party_hit``：gcsim 的 ``OnEnemyHit`` 在锁定面板之后触发，本段的攻击力不吃刚叠出的新层。
    已知差异：gcsim 的激化加成（实时元素精通）与直接星烁伤害的增伤在本段就读到新层，本项目从下一段起生效。
    """
    if not hit_context.hit:
        return EquipmentEffects()
    return gain_stack(context)


def gain_stack(context):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if not state.skill_active:
        explain(SOURCE, 'verdant', owner_id=identity, triggered=False, reason='skill_window_inactive')
        return EquipmentEffects()
    if not state.icd_ready:
        explain(SOURCE, 'verdant', owner_id=identity, triggered=False, reason='cooldown_not_ready')
        return EquipmentEffects()
    stacks = min(MAX_STACKS, state.stacks + 1)
    new_state = state.model_copy(update={'stacks': stacks, 'icd_ready': False})
    explain(SOURCE, 'verdant', owner_id=identity, stacks=stacks, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=BUFF_WINDOW_KEY, operation='refresh', duration=BUFF_DURATION),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_DURATION),
        ],
    )


def expire_in_place(state, key):
    if key == SKILL_WINDOW_KEY:
        state.skill_active = False
    elif key == BUFF_WINDOW_KEY:
        state.stacks = 0
    elif key == ICD_KEY:
        state.icd_ready = True
    else:
        raise ValueError(f'Unknown Newbough window: {key}')


def expire_newbough(request, source_id, window='verdant', *, explanation=None):
    """显式接口：``window`` 为 'skill'、'verdant' 或 'icd'；返回新请求。"""
    key = window if window in (SKILL_WINDOW_KEY, BUFF_WINDOW_KEY, ICD_KEY) else f'{KEY}.{window}'
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Newbough', explanation=explanation, window=key,
    )


class Newbough(EquipmentEffect):
    def party_buffs(self, context, request, index):
        if request.party[index].character.id != context.character.id:
            return []
        return collect_buffs(context, request)

    def on_cast(self, context, request):
        return on_skill_cast(context, request)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_enemy_hit(context, request, skill, result, hit_context)

    def on_reaction_damage(self, context, request, event):
        # gcsim 的 OnEnemyHit 也包括反应伤害与直接星烁伤害（均为装备者的攻击）。
        return gain_stack(context) if event.source_id == context.character.id else EquipmentEffects()
