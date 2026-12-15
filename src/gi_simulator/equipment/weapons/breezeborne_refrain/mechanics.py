"""柔风游弦：常驻充能、战技/爆发命中前叠层与全队星烁反应增伤。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.reactions import ReactionModifier
from ...explanation import collected, effect_origin, explain
from ...types import EquipmentEffect, EquipmentEffects, HitModifier, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    ICD_KEY,
    ICD_SECONDS,
    KEY,
    MAX_STACKS,
    PASSIVE_NAME,
    SOURCE,
    VIPER_KEY,
    VIPER_NAME,
    VIPER_SECONDS,
)

STELLAR_REACTIONS = frozenset({Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL})


def collect_er_buff(context):
    meta, _, _, (er_bonus, _) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', energy_recharge=er_bonus),
        SOURCE, 'er', owner_id=context.character.id,
    )]


def party_stellar_buffs(context, request, index):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if not state.viper_active:
        return []
    # 多名装备者不叠加：仅由星烁增伤最高（同数值时索引最小）的持有者提供。
    active_holders = []
    for member_index, member in enumerate(request.party):
        if member.weapon is None or member.weapon.key != KEY:
            continue
        member_id = member.character.id
        member_state = request.equipment_states.get(member_id)
        if member_state is None or not member_state.effect(SOURCE).viper_active:
            continue
        _, _, _, (_, bonus) = resolve_weapon_properties(member.weapon)
        active_holders.append((-bonus, member_index, member_id))
    if not active_holders or min(active_holders)[2] != identity:
        return []
    meta, _, _, (_, stellar_bonus) = resolve_weapon_properties(context.weapon)
    name = f'{meta["name"]}·{VIPER_NAME}'
    origin = effect_origin(SOURCE, 'viper', identity)
    return [collected(
        Buff(
            name=name,
            reaction_modifiers=[ReactionModifier(
                name=name,
                origin=origin,
                reactions=set(STELLAR_REACTIONS),
                damage_bonus=stellar_bonus,
            )],
        ),
        SOURCE, 'viper', owner_id=identity,
    )]


def on_skill_or_burst_hit(context, request, skill, hit_context):
    if not hit_context.hit:
        return None
    identity = context.character.id
    caster = request.party[request.caster_index]
    if caster.character.id != identity:
        return None
    if skill.damage_type not in ('skill', 'burst'):
        return None
    state = context.state.effect(SOURCE)
    if state.viper_active:
        explain(SOURCE, 'hymn', owner_id=identity, triggered=False, reason='viper_active')
        return None
    if not state.icd_ready:
        explain(SOURCE, 'hymn', owner_id=identity, triggered=False, reason='cooldown_not_ready')
        return None
    next_stacks = state.stacks + 1
    state_events = [StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_SECONDS)]
    if next_stacks < MAX_STACKS:
        new_state = state.model_copy(update={'stacks': next_stacks, 'icd_ready': False})
        explain(SOURCE, 'hymn', owner_id=identity, stacks=next_stacks)
    else:
        new_state = state.model_copy(update={'stacks': 0, 'icd_ready': False, 'viper_active': True})
        state_events.append(StateEvent(source_id=identity, key=VIPER_KEY, operation='refresh', duration=VIPER_SECONDS))
        explain(SOURCE, 'viper', owner_id=identity, duration=VIPER_SECONDS)
    return HitModifier(effects=EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=state_events,
    ))


def expire_in_place(state, key):
    if key == ICD_KEY:
        state.icd_ready = True
    elif key == VIPER_KEY:
        state.viper_active = False
    else:
        raise ValueError(f'Unknown Breezeborne Refrain window: {key}')


def expire_breezeborne_refrain(request, source_id, window='viper', *, explanation=None):
    """显式接口：``window`` 为 'viper' 或 'icd'；返回新请求。"""
    key = {'viper': VIPER_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Breezeborne Refrain', explanation=explanation, window=window,
    )


class BreezeborneRefrain(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_er_buff(context)

    def party_buffs(self, context, request, index):
        return party_stellar_buffs(context, request, index)

    def party_hit(self, context, request, skill, hit_context):
        return on_skill_or_burst_hit(context, request, skill, hit_context)
