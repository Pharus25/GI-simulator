"""狼的武功歌：四风诗系叠层（全伤加成与魔导·秘仪暴伤加成）；攻速加成见 battle.py。"""
from gi_simulator.catalog.affiliations import secret_rite
from gi_simulator.models import Buff, SkillAction
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, observe
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    SOURCE, KEY, BUFF_NAME, MAX_STACKS, STACK_DURATION, TRIGGER_INTERVAL,
    NORMAL_STACKS, SKILL_STACKS, CHARGED_STACKS, STACKS_KEY, ICD_KEY,
)

CHARGED_CAST_KEYS = ('charged_attack', 'azure_devour')


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.stacks:
        return []
    meta, _, _, (dmg_per_stack, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=f'{meta["name"]}·{BUFF_NAME}×{state.stacks}',
                           damage_bonus=dmg_per_stack * state.stacks),
                      SOURCE, 'stacks', owner_id=context.character.id)]


def rite_crit_damage_buffs(context, request, index):
    identity = context.character.id
    if request.party[index].character.id != identity:
        return []
    state = context.state.effect(SOURCE)
    if not state.stacks:
        return []
    if not secret_rite(request.party):
        observe(SOURCE, 'rite_crit_damage', owner_id=identity, reason='no_secret_rite')
        return []
    meta, _, _, (_, cd_per_stack) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=f'{meta["name"]}·{BUFF_NAME}·魔导·秘仪×{state.stacks}',
                           crit_damage=cd_per_stack * state.stacks),
                      SOURCE, 'rite_crit_damage', owner_id=identity)]


def _add_stacks(context, request, amount, trigger):
    identity = context.character.id
    if context.off_field or request.party[request.active_index].character.id != identity:
        explain(SOURCE, 'stacks', owner_id=identity, triggered=False, reason='off_field', trigger=trigger)
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        explain(SOURCE, 'stacks', owner_id=identity, triggered=False, reason='interval', trigger=trigger)
        return EquipmentEffects()
    new = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + amount), 'ready': False})
    explain(SOURCE, 'stacks', owner_id=identity, stacks=new.stacks, duration=STACK_DURATION, trigger=trigger)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[
            StateEvent(source_id=identity, key=STACKS_KEY, operation='refresh', duration=STACK_DURATION),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=TRIGGER_INTERVAL),
        ],
    )


def on_action_cast(context, request):
    if request.followup is not None:
        return EquipmentEffects()
    if cast_kind(request) == 'skill':
        return _add_stacks(context, request, SKILL_STACKS, 'skill')
    if isinstance(request.action, SkillAction) and request.action.key in CHARGED_CAST_KEYS:
        return _add_stacks(context, request, CHARGED_STACKS, 'charged')
    return EquipmentEffects()


def on_normal_hit(context, request, skill, result, hit_context):
    if not hit_context.hit or skill.damage_type != 'normal':
        return EquipmentEffects()
    return _add_stacks(context, request, NORMAL_STACKS, 'normal')


def expire_in_place(state, key):
    if key == STACKS_KEY:
        state.stacks = 0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Gest of the Mighty Wolf window: {key}')


def expire_gest(request, source_id, window='stacks', *, explanation=None):
    """显式接口：``window`` 为 'stacks'（4 秒持续结束）或 'icd'（0.01 秒间隔结束）；返回新请求。"""
    key = {'stacks': STACKS_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
                               label='Gest of the Mighty Wolf', explanation=explanation, window=window)


class GestOfTheMightyWolf(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def party_buffs(self, context, request, index):
        return rite_crit_damage_buffs(context, request, index)

    def on_cast(self, context, request):
        return on_action_cast(context, request)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_normal_hit(context, request, skill, result, hit_context)
