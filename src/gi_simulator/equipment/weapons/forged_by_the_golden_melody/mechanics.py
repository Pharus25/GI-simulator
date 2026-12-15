"""金律铸影：周期乐章轮换与星烁反应触发的复调乐章。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    CONTRA_BUFF_KEY,
    CONTRA_DURATION,
    CONTRA_ICD,
    CONTRA_ICD_KEY,
    KEY,
    PASSIVE_NAME,
    SOURCE,
)

STELLAR_REACTIONS = frozenset({Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL})


def _build_movement_buff(meta, movement, params, *, contrapuntal=False):
    atk_percent, em_bonus, stellar_bonus = params
    label = f'{meta["name"]}·{"谐律乐章·复调" if contrapuntal else "谐律乐章"}'
    if movement == 'attack':
        return Buff(name=label, attack_percent=atk_percent)
    if movement == 'em':
        return Buff(name=label, elemental_mastery=em_bonus)
    if movement == 'stellar':
        return Buff(
            name=label,
            reaction_modifiers=[ReactionModifier(
                name=label,
                reactions=set(STELLAR_REACTIONS),
                damage_bonus=stellar_bonus,
            )],
        )
    raise ValueError(f'Unknown Golden Melody movement: {movement}')


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if state.movement is None and state.contra_movement is None:
        return []
    meta, _, _, params = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = []
    if state.movement is not None:
        buffs.append(collected(
            _build_movement_buff(meta, state.movement, params, contrapuntal=False),
            SOURCE, 'movement', owner_id=identity,
        ))
    if state.contra_movement is not None:
        buffs.append(collected(
            _build_movement_buff(meta, state.contra_movement, params, contrapuntal=True),
            SOURCE, 'contrapuntal', owner_id=identity,
        ))
    return buffs


def on_reaction(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.reaction not in STELLAR_REACTIONS or event.source_id != identity:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.contra_ready:
        observe(SOURCE, 'contrapuntal', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    if state.movement is None:
        observe(SOURCE, 'contrapuntal', owner_id=identity, reason='no_active_movement')
        return EquipmentEffects()
    new_state = state.model_copy(update={'contra_movement': state.movement, 'contra_ready': False})
    explain(
        SOURCE, 'contrapuntal', owner_id=identity,
        reaction=event.reaction.value, movement=state.movement, duration=CONTRA_DURATION,
    )
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=CONTRA_ICD_KEY, operation='refresh', duration=CONTRA_ICD),
            StateEvent(source_id=identity, key=CONTRA_BUFF_KEY, operation='refresh', duration=CONTRA_DURATION),
        ],
    )


def expire_in_place(state, key):
    if key == CONTRA_BUFF_KEY:
        state.contra_movement = None
    elif key == CONTRA_ICD_KEY:
        state.contra_ready = True
    else:
        raise ValueError(f'Unknown Golden Melody window: {key}')


def expire_golden_melody(request, source_id, window='contra', *, explanation=None):
    """显式接口：12 秒复调持续时间或 12 秒冷却结束；返回新请求。"""
    key = {'contra': CONTRA_BUFF_KEY, 'icd': CONTRA_ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Forged by the Golden Melody', explanation=explanation, window=window,
    )


class ForgedByTheGoldenMelody(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return on_reaction(context, request, event)
